# LaTeX OCR — 图片转 LaTeX 公式 (V2-UI)

本地运行的 Windows 桌面工具，将数学公式截图转换为 LaTeX 代码。

基于 **pix2tex** (LaTeX-OCR) PyTorch 引擎，Vue 3 前端，pywebview 原生窗口。无 HTTP 服务、无浏览器依赖。

## 功能

| 功能 | 说明 |
|------|------|
| 图片识别 | 拖拽 / 点击上传 / `Ctrl+V` 粘贴截图 |
| 公式预览 | KaTeX 实时渲染，所见即所得 |
| 多种复制 | 原始 LaTeX / 行内 `$...$` / 行间 `\[...\]` |
| 历史记录 | 最近 5 条，点击回顾，跨会话持久化 |
| 系统托盘 | 关闭窗口隐藏到托盘，右键退出 |
| 主题切换 | 暗色 / 亮色一键切换 |

## 截图

*(运行 `python backend/main.py` 后截图放在此处)*

## 快速开始

### 环境要求

- **Python 3.13**（3.14 不兼容，PyTorch 无预编译包）
- **Node.js + npm**（仅构建前端时需要）
- **Windows 10/11**

### 从源码运行

```bash
# 1. 安装 Python 依赖（国内用阿里云镜像）
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install pix2tex[api] pywebview pystray Pillow numpy -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com

# 2. 构建前端
cd frontend && npm install && npm run build && cd ..

# 3. 运行
python backend/main.py
```

### 一键打包

```bash
build.bat
```

输出在 `dist/LatexOCR-V2-UI/`，复制整个文件夹即可使用。

### 直接下载

从 [Releases](../../releases) 下载 `LatexOCR-V2-UI.zip`，解压后双击 `LatexOCR-V2-UI.exe`。

## 项目结构

```
backend/                    # Python 后端
  main.py                   # 入口（pywebview + pystray）
  api.py                    # JS 桥接（@webview.expose）
  model_manager.py          # pix2tex 模型管理
  tray.py                   # 系统托盘
  shared.py                 # 公共工具（日志、路径）
  web/dist/                 # Vue 构建产物
frontend/                   # Vue 3 前端
  src/
    App.vue                 # 根组件（标题栏 + toast）
    main.js                 # 入口（Pinia + KaTeX）
    stores/app.js           # 状态管理
    composables/            # pywebview 桥接
    assets/styles.css       # 全局样式（主题变量）
    components/
      CaptureZone.vue       # 上传/粘贴区域
      ResultPanel.vue       # 公式预览 + LaTeX 代码
      HistoryList.vue       # 历史记录
LatexOCR-v2.spec            # PyInstaller 打包配置
build.bat                   # 一键构建
requirements.txt            # Python 依赖
```

## 技术栈

| 层 | 技术 |
|----|------|
| OCR 引擎 | pix2tex (LaTeX-OCR) + PyTorch CPU |
| 桌面框架 | pywebview (EdgeChromium) + pystray |
| 前端 | Vue 3 (Composition API) + Pinia + KaTeX |
| 打包 | PyInstaller |
| 通信 | pywebview JS Bridge（直调，无 HTTP） |

## 已知限制

- 打包体积 ~1.1 GB（主要来自 PyTorch + 模型权重）
- 首次运行需下载模型权重（~200 MB，从 GitHub Releases）
- CPU-only 推理，识别耗时 1-3 秒
- 仅 Windows 平台

## 开发

```bash
# 前端开发模式（Vite HMR）
cd frontend && npm run dev

# 后端开发模式（从 Vite dev server 加载）
python backend/main.py --dev
```

## 许可证

MIT

## 致谢

- [LaTeX-OCR](https://github.com/lukas-blecher/LaTeX-OCR) — pix2tex 模型
- [KaTeX](https://katex.org/) — 公式渲染
- [pywebview](https://pywebview.flowrl.com/) — 桌面窗口
