# LatexOCR-Classic 代码审查报告

> 审查日期: 2026-06-23
> 审查范围: `E:\Python work\图片转公式\` 全部源文件
> 目标读者: 执行修改的 Agent（请逐条修复，修复后由审查方二次验证）

---

## 修复优先级说明

- **P0**: 必须修 — 数据损坏/崩溃/安全风险
- **P1**: 应该修 — 功能 bug / 用户体验严重受损
- **P2**: 建议修 — 代码质量 / 可维护性
- **P3**: 锦上添花 — 干净代码 / 最佳实践

---

## P0 — 必须修（4 项）

### P0-1: `history.json` 写入非原子，崩溃即损坏

- **文件**: `main.py` 第 55-62 行
- **当前代码**:
  ```python
  def save_history_file(history: list):
      try:
          HISTORY_FILE.write_text(
              json.dumps(history, ensure_ascii=False, indent=2),
              encoding='utf-8'
          )
      except Exception as e:
          log.error(f"Save history failed: {e}")
  ```
- **问题**: 直接覆写文件。如果在 `write_text` 过程中进程崩溃或断电，`history.json` 只剩半截 JSON。
- **修复方案**: 先写临时文件，再原子 rename：
  ```python
  def save_history_file(history: list):
      try:
          tmp = HISTORY_FILE.with_suffix('.json.tmp')
          tmp.write_text(
              json.dumps(history, ensure_ascii=False, indent=2),
              encoding='utf-8'
          )
          os.replace(tmp, HISTORY_FILE)
      except Exception as e:
          log.error(f"Save history failed: {e}")
  ```
- **验证方式**: 确认 `history.json` 所在目录会出现 `.json.tmp` 临时文件，写入成功后消失。

---

### P0-2: `os._exit(0)` 暴力退出，可能损坏数据

- **文件**: `main.py` 第 138、164、238 行
- **当前代码**:
  ```python
  os._exit(0)
  ```
- **问题**: `os._exit()` 不触发 `atexit` 处理、不调用 `__del__`、不刷新文件缓冲区。如果在 `save_history_file()` 写盘的同时调用 `os._exit()`，文件会被截断损坏。
- **修复方案**:
  - 第 138 行 (`quit_app`): 改为 `sys.exit(0)`
  - 第 164 行 (`on_quit`): 改为先 `window.destroy()` 再 `icon.stop()`，让事件循环正常结束
  - 第 238 行 (main cleanup): 同上，删除 `os._exit(0)`
- **验证方式**: 在 `save_history_file` 中加 `time.sleep(2)` 模拟慢写，然后关窗口，确认 `history.json` 完整无损。

---

### P0-3: `model` / `model_ready` 存在 TOCTOU 竞态条件

- **文件**: `server.py` 第 43-44 行（变量定义）、第 47-57 行（后台加载）、第 88 行（检查点）、第 164 行（检查点）
- **当前代码**:
  ```python
  model = None
  model_ready = False

  # 后台线程:
  model = LatexOCR()
  model_ready = True

  # API handler:
  if not model_ready or model is None:
      raise HTTPException(...)
  ```
- **问题**: 两个独立变量，在 CPU 缓存模型下读取端可能看到 `model_ready=True` 但 `model` 还是旧值（内存重排序）。
- **修复方案**: 合并为一个变量，用 `threading.Lock()` 保护：
  ```python
  _model_lock = threading.Lock()
  model: LatexOCR | None = None

  def _load_model_background():
      global model
      try:
          m = LatexOCR()
          with _model_lock:
              model = m
          log.info("模型加载完成")
      except Exception as e:
          log.error(f"模型加载失败: {e}")

  # 读取处:
  with _model_lock:
      m = model
  if m is None:
      raise HTTPException(status_code=503, ...)
  ```
- **验证方式**: 理论上需要压力测试。实际上合并单变量后，Python GIL 提供了足够保证。

---

### P0-4: 图片上传无大小限制，无解压炸弹防护

- **文件**: `server.py` 第 86 行（路由定义）、第 104 行（Image.open）
- **当前代码**:
  ```python
  @app.post("/api/recognize")
  async def recognize(file: UploadFile = File(...)):
      ...
      img = Image.open(io.BytesIO(contents))
  ```
- **问题**: 无上传大小限制，无像素上限。可被恶意利用耗尽内存。
- **修复方案**:
  ```python
  from fastapi import File as FastAPIFile  # 或者调整 import

  MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10MB
  MAX_IMAGE_PIXELS = 50_000_000         # 5000万像素

  @app.post("/api/recognize")
  async def recognize(file: UploadFile = File(...)):  # max_size 可通过中间件设置
      ...
      # 在 Image.open 之前:
      Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
      img = Image.open(io.BytesIO(contents))
      # 打开后立即验证:
      if img.width * img.height > MAX_IMAGE_PIXELS:
          raise HTTPException(status_code=400, detail="图片分辨率过大")
  ```
  uvicorn 端加 `--limit-concurrency` 和 body 大小限制（或在 FastAPI 中通过中间件限制）。
- **验证方式**: 尝试上传一个 50MB 的随机文件，应返回 413 或 400。

---

## P1 — 应该修（6 项）

### P1-1: 前端 KaTeX 从 CDN 加载，离线完全不可用

- **文件**: `index.html` 第 8-9 行
- **当前代码**:
  ```html
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
  ```
- **问题**: 桌面应用的核心功能（公式渲染）依赖外部 CDN。用户断网时，公式预览区域白屏，只能看到 LaTeX 纯文本。jsdelivr 在国内也经常被墙/限速。
- **修复方案**: 将 `katex.min.css` 和 `katex.min.js` 下载到项目目录（如 `static/`），改为本地引用，并在 `LatexOCR.spec` 的 `datas` 中添加：
  ```python
  datas=[..., ('static/katex.min.css', 'static/'), ('static/katex.min.js', 'static/')]
  ```
  前端改为 `<link rel="stylesheet" href="/static/katex.min.css">`，JS 改为同步加载 `<script src="/static/katex.min.js"></script>`（去掉 `defer` 或在 `checkHealth` 前等待加载）。
- **验证方式**: 断网后启动应用，确认公式渲染正常显示。

---

### P1-2: 端口被占用时静默失败，用户看到永远 Loading

- **文件**: `main.py` 第 74-77 行（start_api_server）、第 198-206 行（健康检查循环）
- **当前代码**:
  ```python
  def start_api_server():
      import uvicorn
      from server import app
      uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT, log_level="warning")

  # 主线程:
  for i in range(60):
      try:
          urllib.request.urlopen(...)
          break
      except Exception:
          time.sleep(0.5)
  else:
      log.warning("API server may not be ready yet")
  ```
- **问题**: 服务器线程是 daemon，端口绑定失败时异常被吞掉。主线程 30 秒后带 warning 继续，用户看到窗口打开但永远转圈。
- **修复方案**: 服务器线程改为非 daemon，或使用 `threading.Event` 通知启动状态：
  ```python
  server_ready = threading.Event()
  server_error = threading.Event()

  def start_api_server():
      try:
          uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT, log_level="warning")
      except Exception as e:
          log.error(f"Server failed: {e}")
          server_error.set()
          return

  # 主线程中同时等待 ready 和 error:
  ```
  或者更简单：主线程捕获 `ConnectionRefusedError`（可重试）vs 其他错误（快速失败），给出明确提示。

- **验证方式**: 先手动占 8501 端口（`python -m http.server 8501`），再启动应用，确认弹出明确错误提示而非永远转圈。

---

### P1-3: 历史记录双重数据源（localStorage + history.json）

- **文件**: `index.html` 第 572、766-779、598-607 行；`main.py` 第 106-116 行
- **当前代码**:
  ```javascript
  // JS 端:
  state.history = JSON.parse(localStorage.getItem('latex_history') || '[]');

  function addHistory(imageDataUrl, latex) {
      // ...同时写 localStorage 和 pywebview.api.save_history()
      localStorage.setItem('latex_history', JSON.stringify(state.history));
      if (isDesktop()) {
          window.pywebview.api.save_history(latex, imageDataUrl);
      }
  }
  ```
  ```python
  # Python 端:
  def save_history(self, latex, image_b64):
      entry = {'latex': latex, 'image': image_b64[:200] + '...', ...}
  ```
- **问题**:
  1. Python 端存的是截断到 200 字符的 base64，JS 端存的是完整 data URL（可能 100KB+）
  2. 桌面模式下两处同时写，数据源不一致
  3. 如果 `pywebviewready` 事件丢失，JS 回退到 localStorage 旧数据
- **修复方案**: 桌面模式下以 Python 端 `history.json` 为唯一数据源：
  - `addHistory` 在桌面模式下只调 `pywebview.api.save_history()`，不写 localStorage
  - Python 端存完整 base64（不截断），或只存文件路径而非图片数据
  - 浏览器模式（开发调试）才使用 localStorage 回退
- **验证方式**: 桌面模式下识别一张图片，检查 `history.json` 中有完整数据。修改 `history.json` 后重启，确认前端显示最新数据。

---

### P1-4: `pywebviewready` 事件注册太晚，存在竞态

- **文件**: `index.html` 第 831 行
- **当前代码**:
  ```javascript
  // 脚本末尾:
  window.addEventListener('pywebviewready', initDesktopMode);
  ```
- **问题**: 如果脚本加载慢，pywebview 在监听注册前就触发了事件，`initDesktopMode` 永远不会执行。
- **修复方案**: 把事件监听移到脚本最前面，并检查已就绪的情况：
  ```javascript
  // 脚本最前面:
  if (window.pywebview && window.pywebview.api) {
      initDesktopMode();
  } else {
      window.addEventListener('pywebviewready', initDesktopMode);
  }
  ```
- **验证方式**: 桌面模式下启动应用，确认历史记录正常显示（说明 `initDesktopMode` 被执行了）。

---

### P1-5: `history` 模块级全局变量无线程同步

- **文件**: `main.py` 第 69 行（定义）、第 106-116 行（save_history）、第 120 行（clear_history）
- **当前代码**:
  ```python
  history = load_history()  # 模块级全局

  class Api:
      def save_history(self, latex, image_b64):
          global history
          ...
          history.insert(0, entry)
          history = history[:MAX_HISTORY]
  ```
- **问题**: `history` 被 pywebview JS bridge 线程（API 调用）和主线程同时访问。`insert` + 切片赋值不是原子操作。
- **修复方案**: 引入 `HistoryStore` 类，内部使用 `threading.Lock`：
  ```python
  class HistoryStore:
      def __init__(self, path, max_entries=3):
          self._path = Path(path)
          self._max = max_entries
          self._lock = threading.Lock()
          self.entries = self._load()

      def add(self, latex, image_b64):
          with self._lock:
              self.entries.insert(0, {...})
              del self.entries[self._max:]
              self._save()
  ```
- **验证方式**: 代码审查确认所有对 `entries` 的修改都在 lock 上下文中。

---

### P1-6: 模型加载失败后前端永远显示 Loading

- **文件**: `index.html` 第 610-629 行（checkHealth）、`server.py` 第 47-57 行
- **当前代码**:
  ```javascript
  async function checkHealth() {
      try {
          const res = await fetch('/api/health');
          const data = await res.json();
          if (data.model_ready) { /* 显示就绪 */ }
          else { setTimeout(checkHealth, 2000); }  // 永远重试
      } catch { setTimeout(checkHealth, 3000); }
  }
  ```
- **问题**: 模型加载失败后 `model_ready` 永远是 `False`，前端每 2 秒轮询，用户永远看到 "Loading model..."，没有超时提示。
- **修复方案**: 前端增加超时计数（如 120 秒 = 60 次重试），超时后显示 "Model failed to load. Please restart and check logs." 并提供重试按钮。后端 health API 增加 `error` 字段返回失败原因：
  ```python
  @app.get("/api/health")
  async def health():
      return {"status": "ok", "model_ready": model is not None,
              "error": _model_error if _model_error else None}
  ```
- **验证方式**: 删除模型权重文件后启动，确认 2 分钟内前端显示明确错误信息。

---

## P2 — 建议修（10 项）

### P2-1: `resource_path()` 在两个文件中完全重复

- **文件**: `main.py` 第 16-19 行、`server.py` 第 17-21 行
- **问题**: 完全相同的函数在两个文件中各定义一次。
- **修复方案**: 新建 `shared.py`（或 `utils.py`），把 `resource_path()` 移到里面，两处 import。同时把日志配置也移到 `shared.py` 中（一次性初始化）。
- **验证方式**: `grep -c "def resource_path" *.py` 返回 1。

---

### P2-2: 日志系统双重初始化，写同一文件

- **文件**: `main.py` 第 24-33 行、`server.py` 第 31-41 行
- **问题**: 两个模块各自调用 `logging.basicConfig()` 创建 FileHandler 指向同一个文件。第二次 `basicConfig()` 被忽略（只有第一次生效），且两个 handler 同时写同一文件没锁。
- **修复方案**: 在 `shared.py` 中只配置一次日志。其他模块只 `log = logging.getLogger("latex-ocr")`，不调用 `basicConfig()`。
- **验证方式**: 确认 `latex-ocr.log` 中日志行不会交错截断。

---

### P2-3: `recognize_image_base64()` 是死代码

- **文件**: `server.py` 第 157-170 行
- **问题**: 注释写"供 pywebview 的 js_api 使用"，但全项目没有任何地方调用它。JS 前端始终走 `POST /api/recognize`。
- **修复方案**: 删除该函数。
- **验证方式**: `grep -r "recognize_image_base64"` 只在定义处出现。

---

### P2-4: 剪贴板链路多此一举 — JS→Python→剪贴板 vs 直接 JS 剪贴板

- **文件**: `index.html` 第 748-752 行、`main.py` 第 84-101 行
- **问题**: 桌面模式下 JS→Python IPC→`pyperclip`/Tkinter。但 Edge WebView2 原生支持 `navigator.clipboard.writeText()`。多一层 IPC 往返，还依赖未在 `requirements.txt` 中声明的 `pyperclip`。
- **修复方案**: 统一使用 `navigator.clipboard.writeText()`。删除 `Api.copy_to_clipboard()` 方法。JS 中不再区分 desktop/browser 模式：
  ```javascript
  await navigator.clipboard.writeText(text);
  ```
- **验证方式**: 桌面模式下点击"复制 LaTeX"，确认剪贴板中有正确内容。

---

### P2-5: `pyperclip` 不在 requirements.txt 中，打包后可能缺失

- **文件**: `main.py` 第 87 行
- **问题**: 代码中 import pyperclip 但不依赖它（不在 requirements.txt，build.bat 也不装）。打包后 import 抛异常，每次复制都走 Tkinter 回退。意味着 pyperclip 路径是永远不执行的死代码分支。
- **修复方案**: 如 P2-4 所述直接走前端剪贴板；如果保留 Python 端，要么删掉 pyperclip 分支，要么把 pyperclip 加入依赖列表。
- **验证方式**: 确认复制功能正常工作。

---

### P2-6: `pynput` 和 `mss` 是全项目零引用的死依赖

- **文件**: `build.bat` 第 82 行
- **当前代码**: `pip install ... pynput mss ...`
- **问题**: `pynput`（键盘/鼠标监听）和 `mss`（屏幕截图）在整个项目中完全找不到 import 引用。似乎是截图区域选择功能移除后遗留的。
- **修复方案**: 从 `build.bat` 中删除 `pynput mss`。
- **验证方式**: 删除后打包运行，确认功能正常。

---

### P2-7: `from fastapi.staticfiles import StaticFiles` 未使用

- **文件**: `server.py` 第 28 行
- **问题**: 导入后从未使用。
- **修复方案**: 删除该行。

---

### P2-8: `innerHTML` 渲染历史列表存在潜在 XSS 入口

- **文件**: `index.html` 第 785-794 行
- **问题**: `item.time` 和 `item.image` 未经转义直接拼入 HTML 字符串。虽然当前来源安全（`Date.toLocaleTimeString` 和 data URL），但 `history.json` 可被外部修改。
- **修复方案**: 对 `item.time` 和 `item.image` 也调用 `escapeHtml()`，或改用 DOM API 构建列表项。
- **验证方式**: 手动在 `history.json` 中写入 `<img src=x onerror=alert(1)>` 作为 latex 字段值，确认渲染后不执行脚本。

---

### P2-9: `requirements.txt` 与 `build.bat` 依赖列表不一致

- **文件**: `requirements.txt` vs `build.bat` 第 72、82 行
- **问题**:
  - `requirements.txt` 有但 `build.bat` 没显式装: `fastapi`, `uvicorn`, `python-multipart`
  - `build.bat` 装了但 `requirements.txt` 没有: `pynput`, `mss`, `pyinstaller`, `torch`, `torchvision`
- **修复方案**: `build.bat` 改为从 `requirements.txt` 安装应用依赖，额外只装 `pyinstaller` 和 `torch torchvision`（PyTorch 不在 requirements.txt 中是因为它从自定义 index 安装）。
- **验证方式**: 用 build.bat 构建成功后，确认所有 import 都正常。

---

### P2-10: 四个 bare `except Exception` 静默吞错

- **文件**: `main.py` 第 50 行（load_history）、第 100 行（copy_to_clipboard）、第 135 行（quit_app）、第 203 行（健康检查重试）
- **问题**: 异常被静默忽略，不出现在日志中。
- **修复方案**:
  - `load_history`: `except Exception as e: log.warning(f"Failed to load history: {e}")`
  - `copy_to_clipboard`: 记录具体原因
  - `quit_app`: 改为 `log.exception("Error destroying window")`
  - 健康检查: 区分 `ConnectionRefusedError`（可重试）和其他异常（记录并退出）
- **验证方式**: 故意损坏 `history.json` 后启动，确认日志中有 warning。

---

## P3 — 锦上添花（8 项）

### P3-1: `Api` 类只是无状态的函数桶

- **文件**: `main.py` 第 82-138 行
- **问题**: 类中的方法全部通过 `global` 访问状态，类无实例属性、无继承、无多态。
- **修复方案**: 与 P1-5 的 `HistoryStore` 重构一起做。`Api` 的 history 方法委托给 `HistoryStore` 实例。或者直接改为模块函数（pass method 给 pywebview 时用 `types.SimpleNamespace` 包装）。
- **验证方式**: 功能不变即可。

---

### P3-2: `preprocess_image` 中引入 numpy 只为算一次平均值

- **文件**: `server.py` 第 137 行
- **当前代码**:
  ```python
  arr = np.array(gray)
  mean_brightness = arr.mean()
  ```
- **修复方案**: 用 PIL 内置方法：
  ```python
  from PIL import ImageStat
  mean_brightness = ImageStat.Stat(gray).mean[0]
  ```
  然后删除 `server.py` 中的 `import numpy as np`。
- **验证方式**: 同一张图分别用新旧方法预处理后，mean_brightness 值一致。

---

### P3-3: 健康检查轮询阻塞主线程 30 秒

- **文件**: `main.py` 第 198-206 行
- **问题**: 30 秒 × 0.5 秒的同步轮询在主线程执行，期间无法响应其他事件。
- **修复方案**: 10 秒后快速失败；或改为在 pywebview 窗口加载完成后用 JS `checkHealth()` 轮询（已经做了），Python 端不需要等待。
- **验证方式**: 启动时端口被占用，确认应用在 10 秒内报错退出。

---

### P3-4: `requirements.txt` 版本约束全为 `>=`，没有上限

- **文件**: `requirements.txt`
- **问题**: 桌面应用打包即冻结，不需要持续升级。松约束意味着两年后用这个文件装的依赖完全不同。
- **修复方案**: 使用 `~=` 或记录已验证的版本组合：
  ```
  pix2tex[api]~=0.1.0
  fastapi~=0.115.0
  uvicorn~=0.34.0
  Pillow~=11.0
  ```
- **验证方式**: 不适用（这是一次性改配置）。

---

### P3-5: PyInstaller spec 中隐藏导入含死依赖

- **文件**: `LatexOCR.spec` 第 36-37 行
- **问题**: `cv2`, `imagesize`, `yaml` 在代码中无引用（`yaml` 是 transformers 内部依赖，collect_all 已处理）。
- **修复方案**: 删掉无引用链的隐式导入。只保留确实因为动态 import 需要手动指定的（如 `scipy.spatial.distance`）。
- **验证方式**: 删除后打包，确认应用正常启动和识别。

---

### P3-6: `.claude/launch.json` 配置的是无意义的静态文件服务器

- **文件**: `.claude/launch.json`
- **当前代码**: `python -m http.server 8502`
- **修复方案**: 改为启动应用本身：
  ```json
  {
    "version": "0.0.1",
    "configurations": [
      {
        "name": "latex-ocr",
        "runtimeExecutable": "python",
        "runtimeArgs": ["main.py"],
        "port": 8501
      }
    ]
  }
  ```
- **验证方式**: 不适用。

---

### P3-7: `build.bat` 重用旧 venv 不检查 Python 版本

- **文件**: `build.bat` 第 44-48 行
- **问题**: 上次用 3.12 建的 venv 本次用 3.13 启动，C 扩展 ABI 不兼容导致神秘 import 错误。
- **修复方案**: 读取 venv 中的 `pyvenv.cfg` 检查版本，不匹配则删除重建：
  ```batch
  if exist "build_venv" (
      for /f "tokens=2 delims= " %%v in ('type build_venv\pyvenv.cfg ^| findstr "version"') do (
          if not "%%v"=="3.12" ( rmdir /s /q build_venv & goto create_venv )
      )
      goto venv_done
  )
  :create_venv
  ```
- **验证方式**: 先建一个 3.12 venv，再用 3.13 的 `PYTHON_CMD` 运行 build.bat，确认 venv 被重建。

---

### P3-8: 前端 tab 切换用 `querySelectorAll` 遍历两个元素

- **文件**: `index.html` 第 733-740 行
- **当前代码**:
  ```javascript
  document.querySelectorAll('.result-tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  ```
- **修复方案**:
  ```javascript
  document.querySelector('.result-tab.active')?.classList.remove('active');
  document.querySelector('.tab-panel.active')?.classList.remove('active');
  ```
- **验证方式**: Tab 切换功能正常。

---

## 附带建议（不逐条修复，知道即可）

1. **考虑迁移到 RapidLatexOCR + ONNX**: README 提到打包体积约 1GB 因 PyTorch。`rapid_latex_ocr` 已经在 build_venv 中被安装（间接依赖），基于 ONNX Runtime，体积可缩到 ~200MB，识别速度更快。
2. **为截图功能提供替代方案**: 如果用户确实需要截图功能，可以考虑让用户用系统截图工具 → 粘贴 `Ctrl+V`（已支持）。
3. **日志轮转**: `latex-ocr.log` 无限增长。建议使用 `RotatingFileHandler`，限制 10MB / 保留 3 个备份。

---

## 修复统计

| 优先级 | 数量 | 涉及文件 |
|--------|------|----------|
| P0 | 4 | main.py, server.py |
| P1 | 6 | main.py, server.py, index.html |
| P2 | 10 | main.py, server.py, index.html, build.bat, requirements.txt |
| P3 | 8 | main.py, server.py, index.html, build.bat, LatexOCR.spec, .claude/launch.json, requirements.txt |
| **合计** | **28** | |

## 修复顺序建议

1. **先修 P0** (4项) — 消除数据损坏和崩溃风险
2. **再修 P1** (6项) — 消除用户可见的功能缺陷
3. **修 P2-1, P2-2** (共享模块抽取) — 为后续修改铺路
4. **修其余 P2** — 清理死代码和不一致
5. **修 P3** — 代码质量提升
