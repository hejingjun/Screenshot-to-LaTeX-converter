# LatexOCR V2-UI 项目总结文档

## 1. 项目背景

一款将数学公式截图自动转换为 LaTeX 代码的 Windows 桌面工具。用户通过粘贴截图（Ctrl+V）、拖拽或点击上传图片，工具调用本地 OCR 模型完成公式识别，并支持 KaTeX 实时渲染预览、一键复制 LaTeX 代码、历史记录管理等功能。

项目经历了四个版本的迭代：

| 版本 | 目录 | 识别引擎 | 前端方案 | 打包体积 |
|------|------|----------|----------|----------|
| Classic | `图片转公式/` | pix2tex (PyTorch) | 原生 HTML/JS + FastAPI | ~1.2 GB |
| Vue | `图片转公式-v2/` | pix2tex (PyTorch) | Vue 3 + Element Plus 全量 | ~1.1 GB |
| Lite | `LatexOCR-Lite/` | RapidLatexOCR (ONNX) | Vue 3 + 裸 CSS 玻璃态 | ~392 MB |
| **V2-UI** | **`图片转公式-V2-UI/`** | **pix2tex (PyTorch)** | **Vue 3 + 裸 CSS 玻璃态** | **~1.1 GB** |

**V2-UI** 是当前最成熟的版本：保留了 v2 的 pix2tex 引擎（高精度），同时移植了 Lite 版的前端 UI 优化（中文界面、主题切换、视觉层次改进）。

---

## 2. 核心功能

| 功能 | 说明 |
|------|------|
| 图片上传 | 点击文件选择器、拖拽图片到上传区域 |
| 剪贴板粘贴 | Ctrl+V 粘贴截图，自动开始识别 |
| 公式识别 | 调用 pix2tex (LaTeX-OCR) 引擎，输出 LaTeX 代码 |
| 公式预览 | KaTeX 实时渲染可视化的公式 |
| LaTeX 复制 | 三种格式：原始 / 行内 `$…$` / 行间 `\[…\]` |
| 历史记录 | 最近 5 条，支持点击重新查看和复制 |
| 系统托盘 | 关闭窗口最小化到托盘，右键可退出 |
| 主题切换 | 暗色/亮色一键切换，localStorage 持久化 |
| frameless 窗口 | 自定义标题栏，无原生窗口边框 |

---

## 3. 技术栈及版本

### 后端 (Python)

| 包 | 版本 | 用途 |
|---|-------|------|
| pix2tex | 0.1.4 | LaTeX-OCR 识别引擎 |
| torch | 2.12.1+cpu | PyTorch CPU（pix2tex 依赖） |
| torchvision | 0.27.1+cpu | 图像处理（pix2tex 依赖） |
| transformers | 5.12.1 | 模型架构（pix2tex 依赖） |
| x-transformers | 0.15.0 | transformer 工具集 |
| pywebview | 6.2.1 | 原生窗口容器（EdgeChromium 后端） |
| pystray | 0.19.5 | 系统托盘图标 |
| Pillow | 12.2.0 | 图片预处理 |
| numpy | 2.4.4 | 数值计算 |
| opencv-python-headless | 4.13.0.92 | 图片预处理（pix2tex 依赖） |
| fastapi | 0.137.2 | HTTP API（仅 Classic 版使用） |
| uvicorn | 0.49.0 | ASGI 服务器（仅 Classic 版使用） |

### 前端 (Vue 3)

| 包 | 版本 | 用途 |
|---|-------|------|
| vue | 3.5+ | 前端框架 |
| pinia | 2.2+ | 状态管理 |
| element-plus | 2.9+ | UI 组件库（仅在 V2-UI 有保留，实际改用裸 CSS） |
| @element-plus/icons-vue | 2.3+ | 图标库（仅保留 6 个按需注册） |
| katex | 0.16.9 | LaTeX 公式渲染 |
| vite | 6.0+ | 前端构建工具 |
| @vitejs/plugin-vue | 5.0+ | Vite Vue 插件 |

### 打包工具

| 工具 | 版本 | 用途 |
|------|------|------|
| PyInstaller | 6.21.0 | Python 应用打包为 exe |

---

## 4. 项目结构

```
图片转公式-V2-UI/
├── backend/
│   ├── main.py                # 主入口（pywebview + pystray）
│   ├── api.py                 # JS 桥接（@webview.expose）
│   ├── model_manager.py       # pix2tex 模型管理（异步加载）
│   ├── tray.py                # 系统托盘
│   └── web/dist/              # Vue 构建产物
├── frontend/
│   ├── package.json           # 依赖配置
│   ├── vite.config.js         # Vite 配置（输出到 ../backend/web/dist）
│   └── src/
│       ├── main.js            # Vue 入口（按需注册 Element Plus 组件/图标）
│       ├── App.vue            # 根组件（titlebar + 布局 + 主题切换 + toast）
│       ├── stores/app.js      # Pinia store（状态 + 历史 + 主题）
│       ├── composables/usePywebview.js  # pywebview 桥接封装
│       ├── assets/styles.css  # 全局样式（暗色/亮色主题 CSS 变量）
│       └── components/
│           ├── CaptureZone.vue    # 上传/粘贴区
│           ├── ResultPanel.vue    # 公式预览 + LaTeX 代码 + 复制按钮
│           └── HistoryList.vue    # 历史记录列表
├── LatexOCR-v2.spec           # PyInstaller 打包配置
├── build.bat                  # 一键构建脚本
├── requirements.txt           # Python 依赖
├── icon.png / app.ico         # 应用图标
├── README.md / README.txt     # 说明文档
└── doc/
    └── PROJECT_SUMMARY.md     # 本文件
```

**架构要点：** V2-UI 使用 pywebview 直调模式（非 HTTP/FastAPI），前后端通过 `window.pywebview.api.xxx()` 直接通信。前端加载方式：开发模式从 Vite dev server 加载，生产模式从 `backend/web/dist/index.html` 加载。

---

## 5. 迭代与修复记录

### 5.1 Python 3.14 不兼容

**问题：** 用户系统默认 Python 3.14.5，但 PyTorch 等机器学习库尚未发布兼容的预编译包。
**解决：** 使用 `D:\Program Files\Python313\python.exe` 或 `py -3.13`，构建脚本中固定指定 Python 路径。
**坑：** `python --version` 默认返回 3.14，但 `py -3.13` 可用。不要依赖默认 `python` 命令。

### 5.2 pip 国内镜像超时

**问题：** pypi.org 在国内访问极慢（15 秒 timeout），pip install 经常失败。
**解决：** 始终使用阿里云 `mirrors.aliyun.com` 镜像，备用清华 `pypi.tuna.tsinghua.edu.cn`。设置 `--timeout 120`。
**阿里云格式：** `-i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com`
**备注：** HuggingFace 和 GitHub 也无法直连。模型文件需从 GitHub Releases 预下载。

### 5.3 批处理文件编码

**问题：** Write 工具保存 .bat 文件为 UTF-8（LF 换行），cmd.exe 用 GBK 解析导致中文乱码、命令被拆分。
**解决：** .bat 文件必须纯 ASCII + CRLF 换行。不得包含中文注释或 `chcp 65001`。写完后执行：
```bash
sed -i 's/\r$//' file.bat && sed -i 's/$/\r/' file.bat
```

### 5.4 PyInstaller spec 排除项陷阱

**问题：** spec 文件中 `excludes` 排除 `unittest`、`pydoc`、`scipy`，但 pix2tex 的依赖链实际上会 import 它们。
**解决：** 只排除确认安全的模块（`matplotlib`、`IPython`、`jupyter`、`notebook`），其他一律保留。
**警告：** 每排除一个标准库都可能触发 `No module named 'xxx'` 错误，需要重新打包（15 分钟+）。

### 5.5 模型文件未打包

**问题：** 首次打包后运行时日志显示 `image_resizer.onnx must not be None`，模型文件未进入 exe。
**解决：** `collect_all('rapid_latex_ocr')` 只能收集 Python 代码，不能自动打包 ONNX 文件。需要在 spec 的 `datas` 中显式添加模型目录。

### 5.6 服务器启动阻塞

**问题：** server.py 的 FastAPI lifespan 同步加载 pix2tex 模型，阻塞 uvicorn 启动，导致 pywebview 窗口打开后服务未就绪。
**解决：** 将模型加载放入 `threading.Thread` 后台线程，服务立即接受连接，前端轮询 health check。

### 5.7 日志路径错误

**问题：** PyInstaller 打包后，`resource_path('.')` 指向 `sys._MEIPASS`（只读临时目录），日志和 history.json 写入后丢失。
**解决：** 用 `os.path.dirname(sys.executable)` 获取 exe 所在的可写目录。对于 history.json，数据文件路径必须与 exe 同级。

### 5.8 numpy 2.x 不兼容

**问题：** rapid-latex-ocr 的 `main.py` 第 149 行 `int(np.argmax(resizer_res, axis=-1))` 在 numpy 2.x 中返回 1-D 数组（旧版返回标量），`int()` 转换失败。
**解决：** 改为 `int(np.argmax(resizer_res).flat[0])`。
**教训：** 不要假设 numpy 函数的返回维度，2.x 版本 `argmax` 行为有 breaking change。

### 5.9 `--no-deps` 跳过了 numpy

**问题：** pip 安装 onnxruntime 带 `--no-deps` 时不会自动装 numpy，但 numpy 是必需的。
**解决：** 在 `build.bat` 中将 numpy 显式拆分为独立安装步骤，先装 numpy 再装其他依赖。

### 5.10 pywebview frameless 模式

**说明：** V2-UI 使用 `frameless=True` + `easy_drag=True` 实现自定义标题栏。
`easy_drag` 允许用户拖拽页面任意位置移动窗口（通过 `-webkit-app-region: drag`）。
标题栏中的按钮需要使用 `-webkit-app-region: no-drag` 排除拖拽区域。

### 5.11 前端 Element Plus 优化

**说明：** 原来全量注册 Element Plus（50+ 组件 + 300+ 图标），前端体积 1.4MB JS、386KB CSS。
优化后改为仅导入 5 个组件（ElButton/ElIcon/ElTabs/ElTabPane/ElImage）+ 6 个图标，体积降至 349KB JS、41KB CSS。
最终 V2-UI 进一步去掉了 Element Plus，完全用自定义 CSS 替代，进一步提升了控制力。

---

## 6. 已知问题 / 注意事项

1. **打包体积大（~1.1 GB）：** 主要来自 PyTorch CPU（~700MB）+ transformers（~50MB）+ 模型权重（~400MB）。要减小体积只能换引擎（如 Lite 版的 ONNX Runtime）。
2. **首次加载慢：** 模型权重在首次启动时从 GitHub Releases 下载，国内需要代理或 VPN。约 200MB。
3. **进程残留：** 关闭窗口时 daemon 线程可能不自动终止，需要 `os._exit(0)` 强制退出。
4. **CPU-only：** 当前使用 CPU 版 PyTorch，推理耗时 1-3 秒。有 NVIDIA GPU 可切换 CUDA 版提升速度。
5. **模型下载地址：** `https://github.com/lukas-blecher/LaTeX-OCR/releases/download/v0.0.1/weights.pth` 和 `image_resizer.pth`，不是 HuggingFace。
6. **前端开发：** Vite dev server 端口 5173，启动方式 `npm run dev`，后端访问用 `python main.py --dev`。

---

## 7. 构建流程

```bash
# 1. 构建 Vue 前端
cd frontend && npm install && npm run build && cd ..

# 2. 安装 Python 依赖
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install "pix2tex[api]" pywebview pystray

# 3. 打包
build_venv\Scripts\pyinstaller LatexOCR-v2.spec --clean --noconfirm
```

或直接双击 `build.bat`（已集成所有步骤和国内镜像）。

---

## 8. 依赖清单

### Python (requirements.txt)

```
pix2tex[api]>=0.0.30
Pillow>=10.0.0
numpy>=1.24.0
pywebview>=5.0
pystray>=0.19
```

### 运行时自动安装（build.bat handle）

```
torch==2.12.1+cpu (或最新 CPU 版)
torchvision==0.27.1+cpu
transformers==5.12.1
fastapi==0.137.2
uvicorn==0.49.0
python-multipart
opencv-python-headless
```

### 前端 (package.json)

```
vue@^3.5, pinia@^2.2, element-plus@^2.9, @element-plus/icons-vue@^2.3, katex@^0.16.9
vite@^6.0, @vitejs/plugin-vue@^5.0
```
