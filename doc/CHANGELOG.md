# Changelog

## v2.1.0 — 代码品质优化 (2026-06-23)

基于 code-review-report-v2.md 的安全/可靠/架构审查进行全方位优化。

### P0 安全与数据可靠性

- **os._exit(0) → sys.exit(0)**：消除暴力退出导致 history.json 写入截断的风险
- **原子写 history.json**：先写 .tmp 再 os.replace，崩溃时要么完整要么旧版本
- **model_manager 线程安全**：三变量 → 单变量 + threading.Lock + sentinel，消除 TOCTOU 竞态
- **模型加载失败状态传递**：增加 `_model_error`，`get_model_status()` 可返回 'error'，前端不会再永远显示"加载中"
- **图片上传大小限制**：10MB / 5000万像素上限，防止内存耗尽

### P1 架构与功能

- **删除 window.onModelReady 回调**：前端改为轮询 `get_model_status()`，消除 Python→JS 隐式耦合
- **删除 Python 端剪贴板**：统一用 `navigator.clipboard.writeText()`，省一次 IPC 往返
- **统一 history 数据源**：Python 端 history.json 为唯一数据源，存完整 base64，删除 localStorage 读写
- **删除 element-plus 死依赖**：从 package.json 移除，每次 npm install 少下载 ~1.9MB
- **统一 requirements.txt**：补全 torch, torchvision, pyinstaller

### P2 代码质量

- **抽取 shared.py**：resource_path + RotatingFileHandler 日志，消除三处重复定义
- **删除死组件 AppHeader.vue**：从未在模板中使用
- **导入优化**：删除未使用的 `$katex` globalProperties 注入、`numpy` import（改用 PIL.ImageStat）
- **状态清理**：loading 从 pinia store 移到 CaptureZone 本地 ref
- **provide/inject 替代 window._showToast**：标准 Vue 依赖注入，去掉全局 window 污染
- **_load_json/_save_json → Api 静态方法**：缩小作用域
- **CSS 去重**：App.vue scoped 中的 titlebar/toast 样式移入全局 styles.css
- **v-for 替代三个重复复制按钮**：添加新模式只需改数据

### 工程化

- 创建 `.gitignore`
- vite.config.js outDir 改为 `path.resolve(__dirname, ...)`
- package.json 增加 `typecheck` 脚本
- 清理 PyInstaller spec 中 6 个死 hiddenimports (clr, cv2, einops, munch, imagesize, PIL)
- 日志改为 RotatingFileHandler (10MB × 3)

### UI 优化 (2026-06-23 后续)

- 删除无用的 48px 缩略图栏，关闭按钮移入 tab 栏
- 修复公式预览**白板问题**：白底白字 → `color: #1a1a2e` + katex 字体从 1.3em → 1.6em
- 修复 KaTeX 渲染时机：DOM 挂载后才尝试渲染
- build.bat 加速：npm install / pip install 只在首次执行，模型下载用 goto 跳过

---

## v2.0.0 — 初始版本

- pix2tex (PyTorch) 引擎 + pywebview (EdgeChromium) 无 HTTP 架构
- Vue 3 + 裸 CSS 玻璃态 UI（暗色/亮色主题）
- 系统托盘 + frameless 窗口
- 历史记录、KaTeX 预览、三种复制格式
