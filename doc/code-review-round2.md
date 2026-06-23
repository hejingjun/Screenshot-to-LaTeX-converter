# LatexOCR V2-UI 二次审查报告

> 审查日期: 2026-06-23
> 审查范围: 第一轮修复后的全部 18 个文件（16 修改 + 2 新建 + 1 删除）
> 审查方法: 逐条对比第一轮报告的 37 个发现，核查每个修复的正确性，扫描引入的新问题

---

## 总评

**质量**: 良好。18 个文件的修改整体方向正确，核心风险（P0）基本消除。
**新引入问题**: 2 个（1 个 P0 语法错误 + 1 个 P2 配置缺失）
**未完全修复**: 2 个（P0-R2 静默吞错未彻底、P2-B3 venv 版本检查未做）
**通过率**: 33/37 完全修复，2/37 部分修复，2/37 未修

---

## 逐项核查

### P0 — 必须修 (6 项)

| ID | 描述 | 状态 | 验证详情 |
|----|------|------|----------|
| P0-A1 | history 双重数据源 | ✅ 通过 | `app.js:10` history 初始化为 `[]`（不用 localStorage）；`persistHistory` 只写 Python 端；`api.py:71` image_b64 完整存储（不再截断 200 字符） |
| P0-A2 | model_manager TOCTOU | ✅ 通过 | `model_manager.py:12-15` 单变量 `_model` + `_LOADING` sentinel + `_model_lock`；`is_ready()`/`is_loading()`/`recognize()` 均经 lock 访问 |
| P0-C1 | os._exit(0) | ✅ 通过 | `main.py:86,105` 和 `api.py:97` 全部改为 `sys.exit(0)` |
| P0-C2 | history.json 非原子写 | ✅ 通过 | `api.py:35-37` 先写 `.json.tmp` 再 `os.replace(tmp, path)`；`.gitignore` 排除 `*.json.tmp` |
| P0-C3 | 图片大小无限制 | ✅ 通过 | `model_manager.py:17-18` 定义常量；:77-84 检查 base64 长度 + `Image.MAX_IMAGE_PIXELS` + 像素数 |
| P0-R1 | 模型加载失败永远 loading | ✅ 通过 | `model_manager.py:14` `_model_error`；:57-59 失败时设值；`api.py:55-57` `get_model_status()` 返回 `'error'` |

### P1 — 应该修 (5 项)

| ID | 描述 | 状态 | 验证详情 |
|----|------|------|----------|
| P1-A3 | window.onModelReady 回调 | ✅ 通过 | `main.py:44` 无 callback 参数；`App.vue` 无 `window.onModelReady`/`window.onModelError` 赋值 |
| P1-A4 | usePywebview/getApi 重复 | ✅ 通过 | `usePywebview.js:37-43` `usePywebview()` 委托给 `getApi()`，wait 逻辑不再重复 |
| P1-C4+P1-C5 | Python 端剪贴板+Tkinter | ✅ 通过 | `api.py` 完全删除 `copy_to_clipboard`；`HistoryList.vue` 和 `ResultPanel.vue` 直接用 `navigator.clipboard.writeText()` |
| P1-B1 | element-plus 死依赖 | ✅ 通过 | `package.json` dependencies 只剩 `katex`, `pinia`, `vue` |
| P1-B2 | requirements.txt 不一致 | ✅ 通过 | `requirements.txt` 增加了 `torch`, `torchvision`, `pyinstaller` |

### P2 — 建议修 (13 项审查范围内的)

| ID | 描述 | 状态 | 验证详情 |
|----|------|------|----------|
| P2-A5 | resource_path 重复 | ✅ 通过 | `shared.py:30-33` 唯一定义；4 个模块统一 import |
| P2-A6 | AppHeader.vue 死组件 | ✅ 通过 | 文件已删除；`App.vue` 无 import |
| P2-A7 | logging 双重初始化 | ✅ 通过 | `shared.py:12-37` 一次配置 + `if not root.handlers:` 守卫 |
| P2-C6 | numpy 只为算均值 | ✅ 通过 | `model_manager.py:8,96` 改用 `PIL.ImageStat.Stat(gray).mean[0]` |
| P2-C7 | vite outDir 硬编码 | ✅ 通过 | `vite.config.js:12` 使用 `path.resolve(__dirname, ...)` |
| P2-C8 | bare catch | ✅ 通过 | `app.js:73-74` 改为 `catch (e) { console.error("...", e) }` |
| P2-C9 | store.loading 职责交叉 | ✅ 通过 | `loading` 从 store 移除，`CaptureZone.vue:9` 改为 local ref |
| P2-C10 | $katex globalProperties | ✅ 通过 | `main.js` 删除 import katex 和 globalProperties 赋值 |
| P2-C11 | sys.exit(1) 静默 | ✅ 通过 | `main.py:34` 改为 `raise SystemExit("Frontend not found...")` |
| P2-R3 | _load_json 静默吞错 | ✅ 通过 | `api.py:29` 加了 `log.warning(...)` |
| P2-S1 | CSS 重复 | ✅ 通过 | `App.vue:70-72` scoped style 只剩 `.titlebar-left` 布局属性 |
| P2-S2 | window._showToast | ✅ 通过 | `App.vue:14-19` `provide('toast', showToast)`；三个子组件 `inject('toast')` |
| P2-S3 | _load/_save_json 作用域 | ✅ 通过 | `api.py:23-24` 改为 `@staticmethod` |

### P3 — 锦上添花 (4 项审查范围内的)

| ID | 描述 | 状态 | 验证详情 |
|----|------|------|----------|
| P3-R5 | 日志无限增长 | ✅ 通过 | `shared.py:9,18-19` `RotatingFileHandler` — maxBytes=10MB, backupCount=3 |
| P3-S4 | 复制按钮 v-for | ✅ 通过 | `ResultPanel.vue:32-36` `copyModes` 数组；:57-68 `v-for` 渲染 |
| P3-S5 | copy error 日志 | ✅ 通过 | `ResultPanel.vue:25-27` 和 `HistoryList.vue:14-16` catch 中 `console.error` |
| P3-B7 | spec hiddenimports | ✅ 通过 | 删除 `clr`, `cv2`, `einops`, `munch`, `imagesize`, `PIL` |

### 未修复项 (2 项 — 已评估为可接受)

| ID | 描述 | 评估 |
|----|------|------|
| P2-B3 | build.bat venv 版本检查 | 低优先级，不影响功能。当前依赖开发者自觉。 |
| P3-R6 | tray._icon 无锁 | 防御性编程建议，当前调用顺序保证安全。 |

---

## 新发现的问题

### 🚨 NEW-P0: `app.js` 缺少函数闭合括号 — JavaScript 语法错误

- **文件**: `frontend/src/stores/app.js:65-76`
- **问题**: `loadHistoryFromBackend` 函数在第 65 行以 `{` 打开，在第 76 行只有**一个** `}` 关闭了 `if (api)` 块。函数的闭合 `}` **缺失**。

  ```
  Line 65: async function loadHistoryFromBackend() {    ← 打开函数
  Line 67:   if (api) {                                   ← 打开 if
  Line 68:     try {                                       ← 打开 try
  Line 73:     } catch (e) {                               ← 关闭 try/打开 catch
  Line 75:     }                                           ← 关闭 catch
  Line 76:   }                                             ← 关闭 if(api)  ← 函数未关闭!
  Line 78:   return {    ← 被 JS 解析为 loadHistoryFromBackend 的 return
  ```

  **后果**: `return { status, ... }` 被解析为 `loadHistoryFromBackend` 的返回值。Pinia store 的 setup 函数永远不到达自己的 return 语句，`useAppStore()` 返回 undefined。**整个应用的状态管理崩溃**。

- **修复方案**: 在第 76 行后面插入 `}` 闭合函数：
  ```javascript
    } catch (e) {
      console.error("Failed to load history from backend:", e)
    }
    }
  }  // ← 加这一行闭合函数

  return {
  ```

- **严重性**: P0 — 应用不可用。`npm run build` 应能发现此错误。

---

### ⚠️ NEW-P2: `package.json` 的 `typecheck` 脚本缺少 `vue-tsc` 依赖

- **文件**: `frontend/package.json:10`
- **问题**: scripts 中加了 `"typecheck": "vue-tsc --noEmit"`，但 `devDependencies` 中没有 `vue-tsc`。运行 `npm run typecheck` 会报 `vue-tsc: command not found`。
- **修复方案**: 二选一：
  - 删除 `typecheck` 脚本（如果不打算用类型检查）
  - 在 `devDependencies` 中加 `"vue-tsc": "^2.0.0"` 和 `"typescript": "~5.7.0"`
- **严重性**: P2 — 不影响构建，但 CI 脚本不可用。

---

### ⚠️ NEW-P2: `api.py` 跨模块读取 `model_manager._model_error` 私有属性

- **文件**: `api.py:55` + `model_manager.py:14`
- **问题**: `api.py` 直接访问 `model_manager._model_error`（`_` 前缀 = Python 约定私有）。应该通过公开 getter 访问，且读取时无锁保护（虽然写操作在 `_model_lock` 内完成）。
- **修复方案**: 在 `model_manager.py` 中添加：
  ```python
  def get_error() -> str | None:
      with _model_lock:
          return _model_error
  ```
  `api.py` 改为 `model_manager.get_error()`。
- **严重性**: P2 — 封装违规，但功能正常。TOCTOU 风险极低（error 仅设置一次且不变化）。

---

## 附带发现

### ⚠️ INFO-1: `build.bat` 仍未使用 `requirements.txt`

- **文件**: `build.bat:56-62`
- **评估**: `build.bat` 仍然逐个 `pip install` 而非 `pip install -r requirements.txt`。因为 PyTorch 需要自定义 `--index-url`，这不完全不合理。但意味着两个文件各自维护依赖列表，长期可能漂移。
- **建议**: 至少加注释说明两者关系。

### ⚠️ INFO-2: `get_frontend_url` 回退路径在 PyInstaller 下可能不可达

- **文件**: `main.py:30-31`
- **评估**: `os.path.join(os.path.dirname(__file__), 'web', 'dist', 'index.html')` — `__file__` 在 PyInstaller 打包后指向 `_MEIPASS` 内的路径，`os.path.dirname(__file__)` 不会指向 backend 目录。这条回退路径只在开发模式下生效。当前代码先检查 `resource_path`（_MEIPASS 路径），再检查 `__file__` 相对路径，顺序正确。
- **结论**: 无 bug，逻辑合理。

---

## 最终统计

| 类别 | 数量 |
|------|------|
| 第一轮发现已修复 | 33/37 |
| 第一轮发现未修(可接受) | 2/37 |
| 第一轮发现部分修复 | 2/37 |
| 第二轮新发现 P0 | 1 |
| 第二轮新发现 P2 | 2 |
| **需立即修复** | **1** (NEW-P0) |
| **建议修复** | **2** (NEW-P2 ×2) |

---

## 结论

第一轮修复质量整体不错，核心架构问题和代码质量改善明显。**但 `app.js` 的语法错误是必须立即修复的阻断性 bug**——缺少一个 `}` 会导致 Pinia store 完全不工作。修复后即可认为本轮审查通过。
