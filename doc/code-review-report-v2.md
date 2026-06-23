# LatexOCR V2-UI 对抗代码审查报告

> 审查日期: 2026-06-23
> 审查范围: `E:\Python work\图片转公式-V2-UI\` 全部源文件（backend + frontend）
> 目标读者: 执行修改的 Agent（请逐条修复，修复后由审查方二次验证）
> 审查员角色: 资深架构师，不客气模式

---

## 优先级说明

- **P0**: 必须修 — 数据损坏/崩溃/安全风险
- **P1**: 应该修 — 功能 bug / 用户体验严重受损
- **P2**: 建议修 — 代码质量 / 可维护性
- **P3**: 锦上添花 — 干净代码 / 最佳实践

---

# 一、架构层面

## P0-A1: 前后端双重数据源 — 历史记录在 localStorage 和 history.json 各自维护

- **文件**: `frontend/src/stores/app.js:11,53-60,68-77` + `backend/api.py:91-108`
- **当前做法**: Pinia store 从 localStorage 初始化历史记录（第 11 行），同时 `persistHistory()` 把数据同时写入 localStorage 和 Python `history.json`（第 53-60 行）。启动时又从 Python 端 `loadHistoryFromBackend()` 拉数据覆盖（第 68-77 行）。
- **问题**:
  1. 三处写入（localStorage ×2 + history.json），启动时两处数据源互相覆盖
  2. Python 端 `save_history` 把 image base64 截断到 200 字符（`api.py:97`），存的是垃圾数据——无法用于预览
  3. JS 端 localStorage 存的是完整 data URL，但如果 Python 数据覆盖了它，用户点历史记录看到的缩略图就是破损的
  4. 对于桌面应用，localStorage 完全多余——pywebview 窗口关闭后 WebView2 数据目录可能被清理
- **修复方案**: 桌面模式下以 Python 端 `history.json` 为**唯一**数据源。删除 localStorage 读写。Python 端存储完整 base64（不截断）。浏览器开发模式才用 localStorage。
- **改了更好**: 消除数据不一致的根因。用户不再看到"重启后历史记录变样"的谜之 bug。

---

## P0-A2: `model_manager` 模块级全局变量无线程同步（TOCTOU 竞态）

- **文件**: `backend/model_manager.py:14-16,27-57,61-73`
- **当前做法**: `_model`, `_model_ready`, `_model_loading` 是模块级裸变量。后台线程写它们，pywebview JS bridge 线程通过 `recognize()` 读它们。
- **问题**:
  1. `recognize()` 检查 `_model_ready and _model is not None`——两个独立变量，无锁保护。Python GIL 保证单字节码原子但不保证跨语句可见性。理论上后台线程 `_model = LatexOCR()` 的赋值可能尚未对 reader 线程可见，而此时 `_model_ready = True` 已经可见。
  2. `is_loading()` / `is_ready()` 同样无锁读取。
- **修复方案**: 只用**一个**变量，用 `threading.Lock` 保护：
  ```python
  _model_lock = threading.Lock()
  _model = None   # None = 未加载, 特殊 sentinel 可表示 loading 中

  def is_ready():
      with _model_lock:
          return _model is not None and _model is not _LOADING

  def recognize(image_b64):
      with _model_lock:
          if _model is None or _model is _LOADING:
              raise RuntimeError("Model not ready")
          m = _model
      return str(m(img)).strip()
  ```
- **改了更好**: 消除生产环境中偶发的 `'NoneType' object has no attribute '__call__'`。

---

## P1-A3: `window.onModelReady` / `window.onModelError` 全局回调侵入 Pinia

- **文件**: `backend/main.py:63-71` + `frontend/src/App.vue:20-21`
- **当前做法**: Python 端 `model_manager.load_model(callback=on_model_loaded)` 在模型加载完成后通过 `window.evaluate_js("window.onModelReady()")` 通知前端。前端在 `App.vue` 中定义 `window.onModelReady = () => { store.status = 'ready' }`。
- **问题**:
  1. 全局 `window` 回调——任何代码都能覆盖它
  2. Python 注入 JS 字符串 `"window.onModelReady()"`——如果未来函数名改了，Python 端没人记得改
  3. 前端已经在轮询 `api.get_model_status()`（见 `usePywebview` 初始化），回调机制完全多余
- **修复方案**: 删除整个回调机制。前端在 `usePywebview` 初始化完成后调用 `api.get_model_status()` 轮询即可。Python 端 `main.py:63-71` 删除，`model_manager.load_model` 去掉 callback 参数。
- **改了更好**: 去掉 Python→JS 的隐式耦合，减少一条脆弱通信路径。

---

## P1-A4: `usePywebview` 和 `getApi` 重复实现同样的逻辑

- **文件**: `frontend/src/composables/usePywebview.js`
- **当前做法**: `usePywebview()`（Vue composable，给组件用）和 `getApi()`（导出的独立函数，给 store 用）各自实现 pywebview 等待逻辑。
- **问题**:
  1. 两套代码处理同一件事——如果 `waitForPywebview` 的 3 秒 timeout 需要改，只改了一处
  2. `getApi` 直接修改 composable 的模块级 ref（`api.value`, `ready.value`）——跨抽象层级的副作用
  3. 在非桌面环境，`getApi()` 被调用后 `ready` ref 变成 true，但 `usePywebview` 的 `onMounted` 可能尚未执行——状态分裂
- **修复方案**: 只保留 `usePywebview` composable。store 通过依赖注入或 `app.provide` 获取 api 引用，而不是直接调用 `getApi()`。
- **改了更好**: 单一职责，消除重复代码和状态分裂风险。

---

## P2-A5: `resource_path()` 在三个文件中完全重复定义

- **文件**: `backend/main.py:29-32`, `backend/api.py:18-21`, `backend/tray.py:16-19`
- **当前做法**: 同一个函数在三个 .py 文件中各自定义一次，代码一字不差。
- **修复方案**: 新建 `backend/shared.py`，放入 `resource_path()` 和日志配置。三个文件统一 `from shared import resource_path, log`。
- **改了更好**: DRY。修改时只改一处。

---

## P2-A6: `AppHeader.vue` 组件定义但从未使用

- **文件**: `frontend/src/components/AppHeader.vue` (30 行代码) + `frontend/src/App.vue:4`
- **当前做法**: `App.vue` 第 4 行 `import AppHeader from './components/AppHeader.vue'`，但模板中没有任何 `<AppHeader />` 标签。titlebar 直接在 `App.vue` 模板里硬编码的。
- **修复方案**: 二选一：(a) 把 titlebar 移到 `AppHeader.vue` 中，在 `App.vue` 模板里用 `<AppHeader />`；(b) 删除 `AppHeader.vue` 和 `App.vue` 中的 import。
- **改了更好**: 消除死代码。现在留着一个 70 行的 .vue 文件误导维护者。

---

## P2-A7: logging 配置可能被多次初始化

- **文件**: `backend/main.py:14-26`, `backend/api.py:10`, `backend/model_manager.py:7`, `backend/tray.py:7`
- **当前做法**: `main.py` 配置 logging（`logging.basicConfig`），其他模块各自 `log = logging.getLogger("latex-ocr")`。但如果 `api.py` 或 `model_manager.py` 在 `main.py` 之前被 import，它们 getLogger 时 root logger 无 handler。
- **修复方案**: 日志配置移到 `shared.py` 并在此模块 import 时执行一次。其他模块只 `from shared import log`。
- **改了更好**: 确保无论 import 顺序如何，日志都能写文件。

---

# 二、代码实现

## P0-C1: `os._exit(0)` 硬杀进程——可能截断正在写入的文件

- **文件**: `backend/api.py:121`, `backend/main.py:115,134`
- **当前做法**: `Api.quit_app()` 和 `main.py` cleanup 都调用 `os._exit(0)`。
- **问题**: `os._exit()` 不触发 `atexit`、不调用 `__del__`、不刷新文件缓冲区。如果 `history.json` 正在写入，文件会被截断为半截 JSON。
- **修复方案**: 用 `sys.exit(0)` 替代所有 `os._exit(0)`。`sys.exit` 抛出 `SystemExit` 异常，触发正常的清理流程。
- **改了更好**: 消除数据损坏的最后一道防线。

---

## P0-C2: `history.json` 写入非原子——崩溃即全丢

- **文件**: `backend/api.py:37-41`
- **当前做法**: `_save_json` 直接 `path.write_text(json.dumps(...))` 覆写文件。
- **问题**: 如果写入过程中进程崩溃/断电，`history.json` 只剩半截 JSON，下次启动 `json.loads` 抛异常，整个历史记录丢失。
- **修复方案**:
  ```python
  def _save_json(path, data):
      tmp = path.with_suffix('.json.tmp')
      tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
      os.replace(tmp, path)
  ```
  `os.replace` 在 POSIX 上是原子的，在 Windows 上也是近原子的（通过 `MoveFileEx` + `MOVEFILE_REPLACE_EXISTING`）。
- **改了更好**: 保证 `history.json` 要么完整要么旧版本，永不会出现半截。

---

## P0-C3: 无图片上传大小限制——解压炸弹敞开门

- **文件**: `backend/model_manager.py:61-73`
- **当前做法**: `recognize(image_b64)` 直接 `base64.b64decode` → `Image.open(io.BytesIO(...))`，没有任何大小限制。
- **问题**: 无文件大小限制，无像素上限。恶意/意外的巨型文件可能耗尽内存。
- **修复方案**:
  ```python
  MAX_UPLOAD_BYTES = 10 * 1024 * 1024   # 10 MB
  MAX_IMAGE_PIXELS = 50_000_000         # 5000 万像素

  def recognize(image_b64):
      if len(image_b64) > MAX_UPLOAD_BYTES * 4 / 3:  # base64 overhead
          raise ValueError("Image too large")
      Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
      img = Image.open(...)
      if img.width * img.height > MAX_IMAGE_PIXELS:
          raise ValueError("Image resolution too high")
  ```
- **改了更好**: 防止内存耗尽攻击。

---

## P1-C4: `copy_to_clipboard` 中 pyperclip 分支是死代码

- **文件**: `backend/api.py:70-87`
- **当前做法**: 先试 `pyperclip.copy()`，失败后回退到 tkinter。
- **问题**: `pyperclip` 不在 `requirements.txt` 中，也不在 `build.bat` 安装步骤中。这个 import 永远抛 `ImportError`，每次都走 tkinter 回退。即该分支是纯死代码。
- **修复方案**: 更好的方案是**彻底删除 Python 端剪贴板**。WebView2（EdgeChromium）原生支持 `navigator.clipboard.writeText()`。前端直接调，省掉一次 JS→Python IPC 往返。
- **改了更好**: 少一次 IPC，去掉了未声明的依赖，去掉了 tkinter 在主线程的副作用（创建 Tk 实例有副作用）。

---

## P1-C5: Tkinter 剪贴板回退创建窗口但不保证销毁

- **文件**: `backend/api.py:78-85`
- **当前做法**: 创建 `tk.Tk()` 实例 → withdraw → clipboard_append → update → `after(100, r.destroy)`。
- **问题**: `after(100, r.destroy)` 依赖事件循环跑 100ms。如果这个函数在非主线程被调用（pywebview JS bridge 可能在任意线程），tkinter 直接崩。而且每次复制都创建+销毁 Tk 实例，开销极大。
- **修复方案**: 如上条，直接删除 Python 端剪贴板，前端用 `navigator.clipboard.writeText()`。
- **改了更好**: 消除线程安全隐患和资源浪费。

---

## P2-C6: `model_manager._preprocess` 引入 numpy 只为了算一次平均值

- **文件**: `backend/model_manager.py:76-87`
- **当前做法**: `img.convert("L")` → `np.array(gray)` → `arr.mean()`。
- **修复方案**:
  ```python
  from PIL import ImageStat
  mean_brightness = ImageStat.Stat(gray).mean[0]
  ```
  删掉 `numpy` import。
- **改了更好**: PIL 标准库就能做的事不需要拉 numpy。虽然后续 pix2tex 内部依赖 numpy，但 `model_manager` 自身不应该额外依赖它。

---

## P2-C7: Pinia store 中 `emptyOutDir` 路径硬编码

- **文件**: `frontend/vite.config.js:10`
- **当前做法**: `outDir: '../backend/web/dist'`——相对路径硬编码。
- **问题**: 如果 CI 或其他人从不同目录构建，路径可能错位。
- **修复方案**: 使用 `path.resolve(__dirname, '../backend/web/dist')`。
- **改了更好**: 路径解析确定性。

---

## P2-C8: Pinia store `loadHistoryFromBackend` 有 bare catch

- **文件**: `frontend/src/stores/app.js:68-77`
- **当前做法**: `try { ... } catch {}`——空 catch 块，异常静默丢弃。
- **修复方案**: 至少 `console.error("Failed to load history from backend:", e)`。
- **改了更好**: 调试时能知道为什么历史记录没加载。

---

## P2-C9: `store.loading` 和 `CaptureZone` 内部状态职责交叉

- **文件**: `frontend/src/stores/app.js:8` + `frontend/src/components/CaptureZone.vue:15-26`
- **当前做法**: `CaptureZone` 设置 `store.loading = true/false`，同时自己管理 `dragover` 本地状态。
- **问题**: `store.loading` 只在 `CaptureZone` 中被修改——这是一个全局 store 变量但只有一个组件用它。如果未来有其他组件触发识别，`loading` 状态的归属就不明确。
- **修复方案**: `loading` 改为 `CaptureZone` 的本地 ref，或留在 store 但由 `setResult` action 统一管理（自动在开始识别时设 true，结束时设 false）。
- **改了更好**: 清晰的状态所有权。

---

## P2-C10: `katex` 同时通过 `app.config.globalProperties` 注入和组件直接 import

- **文件**: `frontend/src/main.js:10` + `frontend/src/components/ResultPanel.vue:6`
- **当前做法**: `main.js` 设置 `app.config.globalProperties.$katex = katex`，但 `ResultPanel.vue` 直接 `import katex from 'katex'`。
- **问题**: `$katex` 全局属性完全没人使用（所有组件都直接 import）。这是遗留代码。
- **修复方案**: 删除 `main.js:3,10`（import katex 和 globalProperties 赋值）。`ResultPanel.vue` 的 import 保留。
- **改了更好**: 减少无用的全局属性注入。

---

## P2-C11: `get_frontend_url` 中 sys.exit(1) 但 `__name__ == '__main__'` 时 multiprocessing.freeze_support 可能不执行

- **文件**: `backend/main.py:35-53,137-139`
- **当前做法**: `get_frontend_url()` 找不到前端文件时调 `sys.exit(1)`，但这是在 `main()` 函数内部。
- **问题**: 小问题。但对于打包后的 exe，如果 web/dist 没打进包，用户看到的是静默退出而非错误信息。
- **修复方案**: 改为 `raise SystemExit("Frontend not found. Run 'npm run build' in frontend/ first.")`。
- **改了更好**: 用户/开发者能知道出了什么问题。

---

# 三、可靠性与边界情况

## P0-R1: 模型加载失败后前端永远显示"加载中"

- **文件**: `frontend/src/App.vue:20-21` + `frontend/src/stores/app.js:7` + `backend/model_manager.py:49-54`
- **当前做法**: 模型加载失败时 `callback(False)` → `window.onModelError()` → `store.status = 'error'`。但如果删除回调机制（P1-A3），前端轮询 `get_model_status()` 时只有 `'ready'` / `'loading'` / `'not_started'` 三种状态，**没有 error 状态**。
- **问题**: `model_manager.py:49-54` 的 except 分支只打 log，不设置任何"失败"标记。`is_ready()` 返回 `False`，`is_loading()` 变成 `False`（finally 清掉）。前端 `get_model_status()` 返回 `'not_started'`——但实际意思是"加载失败了"，前端不知道。
- **修复方案**: `model_manager` 增加 `_model_error` 状态。`get_model_status()` 返回 `'error'`。前端显示"模型加载失败，请检查日志"。
- **改了更好**: 用户不会对着"加载中"转 10 分钟。

---

## P0-R2: `_save_json` 静默吞掉所有异常

- **文件**: `backend/api.py:37-41`
- **当前做法**: `try: ... except Exception as e: log.error(...)`——打日志后继续执行。
- **问题**: 如果磁盘满了、权限不足、路径不存在——所有写入失败都静默忽略。用户看到"保存成功"但实际数据丢失。
- **修复方案**: 至少区分可恢复和不可恢复错误。或者改为抛异常，让调用方决定如何处理。
- **改了更好**: 写入失败时用户能得到反馈。

---

## P2-R3: `_load_json` 同样静默吞错

- **文件**: `backend/api.py:28-34`
- **当前做法**: JSON 解析失败时返回 default（空列表），不打日志。
- **修复方案**: 至少 `log.warning(f"Failed to parse {path.name}, using default: {e}")`。
- **改了更好**: 用户损坏了 history.json 时，能在日志中看到线索。

---

## P2-R4: 前端 `paste` 事件在 document 级别注册，无组件生命周期绑定

- **文件**: `frontend/src/components/CaptureZone.vue:32-33`
- **当前做法**: `onMounted(() => document.addEventListener('paste', onPaste))` + `onUnmounted(() => document.removeEventListener(...))`。
- **问题**: 如果 `CaptureZone` 因为 `v-if` 被卸载再重新挂载，事件监听正确绑定。但如果多实例并存（虽然当前没有），多个 `onPaste` 同时触发。
- **修复方案**: 当前没有多实例，这个问题不严重。但风格上可以把 paste 监听移到 `App.vue`（全局只有一个）。
- **改了更好**: 事件监听位置与生命周期一致。

---

## P3-R5: `latex-ocr.log` 无限增长

- **文件**: `backend/main.py:18-26`
- **当前做法**: `logging.FileHandler(_log_file)`——普通 FileHandler，无大小限制。
- **修复方案**: 使用 `RotatingFileHandler`，限制 maxBytes=10MB，backupCount=3。
- **改了更好**: 长期运行不会吃光磁盘。

---

## P3-R6: `tray.py` 中 `_icon` 全局变量无锁保护

- **文件**: `backend/tray.py:13,27,57-60`
- **当前做法**: `_icon` 模块级变量，`start_tray` 写入，`stop_tray` 读取并调用 `.stop()`。
- **问题**: 如果在 `start_tray` 设置 `_icon` 之前 `stop_tray` 被调用，会静默无效（`_icon` is None）。当前调用顺序避免了这个问题，但代码本身不防御。
- **修复方案**: 文档注释说明调用顺序约束，或加 `threading.Lock`。
- **改了更好**: 防御性编程。

---

# 四、构建与工程化

## P1-B1: `element-plus` 和 `@element-plus/icons-vue` 是死依赖

- **文件**: `frontend/package.json:12-13`
- **当前做法**: `package.json` dependencies 包含 `element-plus: ^2.9.0` 和 `@element-plus/icons-vue: ^2.3.2`。
- **问题**: PROJECT_SUMMARY.md 明确写道"V2-UI 进一步去掉了 Element Plus，完全用自定义 CSS 替代"。但 package.json 没同步更新。这两个包合计 ~1.5MB JS + ~400KB CSS——每次 `npm install` 都白下。
- **修复方案**: 从 `package.json` dependencies 中删除这两个包。
- **验证方式**: `npm install && npm run build` 成功，前端正常显示。

---

## P1-B2: `requirements.txt` 与 `build.bat` 依赖列表不一致

- **文件**: `requirements.txt` vs `build.bat:52-62`
- **当前做法**:
  - `requirements.txt` 包含: pix2tex[api], Pillow, numpy, pywebview, pystray（5个包）
  - `build.bat` 实际安装: torch, torchvision, pix2tex[api], pywebview, pystray, pyinstaller（6个包）
- **问题**: `requirements.txt` 缺少 `torch`, `torchvision`, `pyinstaller`。如果有人直接 `pip install -r requirements.txt`，import torch 失败。`build.bat` 包的列表和 `requirements.txt` 各自维护，迟早不同步。
- **修复方案**: `requirements.txt` 列出所有依赖（包括从 PyTorch 官方 index 装的 torch）。`build.bat` 改为 `pip install -r requirements.txt`，再加 `--index-url` 参数。
- **改了更好**: 单一依赖源。

---

## P2-B3: `build.bat` 重用旧 venv 不检查 Python 版本

- **文件**: `build.bat:43-44`
- **当前做法**: 检查 `build_venv` 是否存在，存在就直接复用。
- **问题**: 上次 Python 3.12 建的 venv，本次用 3.13 启动。C 扩展 ABI 不兼容，导致神秘 import 错误。
- **修复方案**: 读取 `build_venv\pyvenv.cfg` 中的 Python 版本号，不匹配则删除重建。
- **改了更好**: 消除 "It works on my machine" 类问题。

---

## P2-B4: 无 `.gitignore` 文件

- **文件**: 项目根目录
- **当前做法**: 没有 `.gitignore`。
- **问题**: `build_venv/`, `node_modules/`, `dist/`, `build/`, `__pycache__/`, `.claude/` 全都会进入 git。
- **修复方案**: 创建 `.gitignore`：
  ```
  build_venv/
  node_modules/
  dist/
  build/
  __pycache__/
  *.pyc
  .claude/
  *.log
  ```
- **改了更好**: 保护仓库不被误操作污染。

---

## P2-B5: `package.json` 无 `typecheck` / `lint` 脚本

- **文件**: `frontend/package.json:6-10`
- **当前做法**: scripts 只有 `dev`, `build`, `preview`。
- **修复方案**: 至少加 `"typecheck": "vue-tsc --noEmit"`（需要 `vue-tsc` devDep）和 `"lint": "eslint src/"`。
- **改了更好**: CI 可以跑质量检查。

---

## P2-B6: `vite.config.js` 的 `host: '127.0.0.1'` vs `package.json` dev server

- **文件**: `frontend/vite.config.js:11-14`
- **当前做法**: `host: '127.0.0.1'`。backend `main.py:40-44` 硬编码 `127.0.0.1:5173`。
- **问题**: 如果 Vite 改了配置但 backend 没同步，开发模式下前端连不上。
- **修复方案**: 抽取共享配置常量，或在 CLAUDE.md 中明确约定。当前不算 bug，是维护风险。
- **改了更好**: 降低维护者的心智负担。

---

## P3-B7: `LatexOCR-v2.spec` 中有死隐藏导入

- **文件**: `LatexOCR-v2.spec:35-41`
- **当前做法**: `hiddenimports` 包含 `clr`, `cv2`, `einops`, `munch`, `x_transformers`, `imagesize`, `yaml`, `scipy`, `scipy.spatial`, `scipy.spatial.distance`。
- **问题**: `clr`（Pythonnet 的 CLR 互操作）在这个纯 CPU 项目中完全不需要。`cv2` 在代码中无引用（pix2tex 内部可能通过 PIL 处理图像而非 opencv）。其他大部分已被 `collect_all('pix2tex')` 覆盖（transitive deps）。
- **修复方案**: 逐个验证后删除不需要的条目。每少一个隐藏导入，spec 文件就干净一分。
- **改了更好**: 避免误导维护者。

---

# 五、更简洁的实现

## P2-S1: CSS 样式在 `<style scoped>` 和 `styles.css` 中重复定义

- **文件**: `frontend/src/App.vue:73-81` vs `frontend/src/assets/styles.css:79-108`
- **当前做法**: `.titlebar`, `.titlebar-left`, `.titlebar-dot`, `.titlebar-btn` 等样式同时出现在 `App.vue` 的 scoped style 和全局 `styles.css` 中。值略有不同（如 padding 差 0.05rem）。
- **问题**: 两处样式定义略有不同，scoped 的优先级更高（属性选择器），但全局样式覆盖非 scoped 元素。结果是样式不一致且难以调试。
- **修复方案**: scoped 中只放布局相关（position, z-index），颜色/字体相关全部在 `styles.css` 全局定义。
- **改了更好**: 单一职责。改颜色只改一处。

---

## P2-S2: Toast 系统用了 `window._showToast` 全局函数而非 provide/inject

- **文件**: `frontend/src/App.vue:14-18` + `frontend/src/components/CaptureZone.vue:34` + `frontend/src/components/ResultPanel.vue:26` + `frontend/src/components/HistoryList.vue:14-15`
- **当前做法**: App.vue 定义了 `window._showToast` 全局函数。子组件通过 `window._showToast?.(msg, type)` 调用。CaptureZone.vue 还包了一层 `showToast(m, t)`。
- **问题**: 全局 `window` 污染，无法类型检查，IDE 无智能提示。
- **修复方案**: 用 Vue 的 `provide`/`inject`：
  ```javascript
  // App.vue
  provide('toast', showToast)
  // 子组件
  const toast = inject('toast')
  toast('Copied!')
  ```
- **改了更好**: 标准的 Vue 依赖注入，类型安全。

---

## P2-S3: `api.py` 中 `_load_json` 和 `_save_json` 是模块级函数但只为 Api 类服务

- **文件**: `backend/api.py:28-41`
- **当前做法**: 两个模块级函数，接收 `Path` 参数。`Api.__init__` 调用 `_load_json(HISTORY_FILE, [])`。
- **问题**: 它们和 `HISTORY_FILE` / `MAX_HISTORY` 一样，本质上是 `Api` 的私有实现细节。放在模块作用域暗示"其他地方也会用"，但实际没有。
- **修复方案**: 改为 `Api` 的静态方法或直接内联到 `__init__` / `save_history` 中。
- **改了更好**: 缩小作用域，减少认知负担。

---

## P3-S4: `ResultPanel.vue` 中三个复制按钮模板重复

- **文件**: `frontend/src/components/ResultPanel.vue:50-62`
- **当前做法**: 三个 `<button>` 标签结构几乎一样（图标 + 文本），各自硬编码。
- **修复方案**: 用 `v-for` 渲染：
  ```javascript
  const copyModes = [
    { key: 'latex', label: '复制 LaTeX', fmt: (t) => t },
    { key: 'inline', label: '行内公式', fmt: (t) => `$${t}$` },
    { key: 'display', label: '行间公式', fmt: (t) => `\\[${t}\\]` },
  ]
  ```
- **改了更好**: 添加新复制模式只需改数据，不用改模板。

---

## P3-S5: `ResultPanel.vue` copy 函数中 API 错误被静默处理

- **文件**: `frontend/src/components/ResultPanel.vue:20-28`
- **当前做法**: `catch { window._showToast?.('Copy failed', 'error') }`——不记录具体错误。
- **修复方案**: `catch (e) { console.error('Copy failed:', e); window._showToast?.('Copy failed', 'error') }`。
- **改了更好**: 调试时有线索。

---

## P3-S6: 前端 `escapeHtml` 只对 `item.latex` 调用，`item.image` 和 `item.time` 不做转义

- **文件**: `frontend/src/components/HistoryList.vue:32` (模板中直接 `{{ item.time }}`)
- **当前做法**: Vue 模板中的 `{{ }}` 插值自动转义 HTML，所以 time 和 image 通过 `{{ }}` 是安全的。但 `item.image` 作为 `:src` 属性值是 data URL，不会被 XSS。
- **问题**: 实际上没有漏洞——Vue 的模板插值是安全的。但审查中确认这一点很重要。另一方面，`:src="item.image"` 如果 item.image 被篡改为 `javascript:` URL，有一定风险（虽然 data URL 以 `data:` 开头）。
- **修复方案**: 确保存储的 image 始终以 `data:image/` 开头。在 `addToHistory` 中验证。
- **改了更好**: 纵深防御。

---

# 六、总结

## 问题统计

| 优先级 | 数量 | 关键文件 |
|--------|------|----------|
| P0 | 6 | model_manager.py, api.py, main.py, stores/app.js |
| P1 | 5 | api.py, package.json, requirements.txt, build.bat, vite.config.js |
| P2 | 17 | 几乎所有文件 |
| P3 | 6 | main.py, tray.py, ResultPanel.vue |
| **合计** | **34** | |

## 按维度统计

| 维度 | P0 | P1 | P2 | P3 | 合计 |
|------|----|----|----|----|------|
| 架构 | 2 | 2 | 3 | 0 | 7 |
| 代码实现 | 3 | 2 | 5 | 0 | 10 |
| 可靠性 | 2 | 0 | 3 | 2 | 7 |
| 构建工程化 | 0 | 2 | 4 | 1 | 7 |
| 简洁实现 | 0 | 0 | 3 | 3 | 6 |
| **合计** | **7** | **6** | **18** | **6** | **37** |

## 修复顺序建议

```
第一轮（今天，1-2h）
  ├── P0-C1: os._exit(0) → sys.exit(0)
  ├── P0-C2: 原子写 history.json
  ├── P0-A2: model_manager 加线程锁
  ├── P0-A1: 统一 history 数据源（只保留 Python 端）
  ├── P0-R1: 模型加载失败状态传递
  └── P0-C3: 图片大小限制

第二轮（1-2h）
  ├── P1-A3: 删除 window.onModelReady 回调
  ├── P1-C4+P1-C5: 删除 Python 端剪贴板，前端直接用 navigator.clipboard
  ├── P1-B1: 删除 element-plus 死依赖
  ├── P1-B2: 统一 requirements.txt
  └── P1-A4: 统一 usePywebview / getApi

第三轮（1-2h）
  ├── P2-A5: 抽取 shared.py
  ├── P2-A6: 处理 AppHeader.vue 死组件
  ├── P2-R2+P2-R3: 异常添加日志
  ├── P2-S1: CSS 去重
  ├── P2-S2: provide/inject 替代 window._showToast
  └── P2-B3-B6: 工程化改进

第四轮（锦上添花）
  ├── P3 各项
  └── 附带建议
```

## 附带建议（不逐条修复，知悉即可）

1. **考虑迁移到 ONNX Runtime**: pix2tex (PyTorch) 打包体积 ~1.1GB。`rapid_latex_ocr` 基于 ONNX，打包体积约 200-400MB，识别精度接近，速度更快。
2. **日志轮转**: `latex-ocr.log` 无限增长，应用 `RotatingFileHandler(..., maxBytes=10*1024*1024, backupCount=3)`。
3. **添加 `.github/workflows/build.yml`**: CI 自动构建可减少"在我机器上能跑"的问题。
4. **Vue DevTools 检查**: 生产构建中确认 `__VUE_PROD_DEVTOOLS__` 等编译时常量已关闭。
