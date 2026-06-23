@echo off
title LatexOCR V2-UI Build Tool

echo.
echo  ========================================
echo    LatexOCR V2-UI Build Tool
echo    (pix2tex + PyTorch, updated UI)
echo  ========================================
echo.

REM -- Step 1: Check Node.js --
echo [1/6] Checking Node.js...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js not found.
    pause & exit /b 1
)
echo      Node.js OK

REM -- Step 2: Check Python --
echo [2/6] Finding Python...
set PYTHON_CMD=
D:\Program Files\Python313\python.exe --version >nul 2>&1
if %errorlevel% equ 0 ( set PYTHON_CMD=D:\Program Files\Python313\python.exe & goto python_found )
py -3.13 --version >nul 2>&1
if %errorlevel% equ 0 ( set PYTHON_CMD=py -3.13 & goto python_found )
echo [ERROR] Python 3.13 not found
pause & exit /b 1

:python_found
%PYTHON_CMD% --version

REM -- Step 3: Build Vue frontend --
echo [3/6] Building Vue frontend...
cd frontend
if not exist "node_modules" call npm install -q 2>nul
call npm run build
if %errorlevel% neq 0 ( echo [ERROR] Vue build failed & pause & exit /b 1 )
cd ..
echo      Frontend built to backend/web/dist/

REM -- Step 4: Setup Python venv + install deps --
echo [4/6] Setting up Python environment...
if not exist "build_venv" (
    %PYTHON_CMD% -m venv build_venv
    call build_venv\Scripts\activate.bat
    python -m pip install --upgrade pip -q -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com 2>nul
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu --timeout 120 -q
    pip install "pix2tex[api]" pywebview pystray pyinstaller -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com --timeout 120 -q
) else (
    call build_venv\Scripts\activate.bat
)

REM -- Step 5: Skip model download if already present --
echo [5/6] Checking model weights...
set CKPT_DIR=build_venv\Lib\site-packages\pix2tex\model\checkpoints
if not exist "%CKPT_DIR%" mkdir "%CKPT_DIR%"
if exist "%CKPT_DIR%\weights.pth" if exist "%CKPT_DIR%\image_resizer.pth" goto weights_ok
echo      Downloading weights (may take a while if GitHub is slow)...
curl -L -o "%CKPT_DIR%\weights.pth" "https://github.com/lukas-blecher/LaTeX-OCR/releases/download/v0.0.1/weights.pth" --connect-timeout 10 --retry 2
curl -L -o "%CKPT_DIR%\image_resizer.pth" "https://github.com/lukas-blecher/LaTeX-OCR/releases/download/v0.0.1/image_resizer.pth" --connect-timeout 10 --retry 2
:weights_ok

REM -- Clean old builds --
taskkill /f /im LatexOCR-V2-UI.exe >nul 2>&1
rmdir /s /q dist 2>nul
rmdir /s /q build 2>nul

REM -- Step 6: PyInstaller build --
echo [6/6] Building with PyInstaller (this takes 5-10 min)...
pyinstaller LatexOCR-v2.spec --clean --noconfirm
if %errorlevel% neq 0 ( echo [ERROR] Build failed & pause & exit /b 1 )

echo.
echo  ========================================
echo    BUILD SUCCESSFUL!
echo    Output: dist\LatexOCR-V2-UI\
echo  ========================================
explorer dist\LatexOCR-V2-UI
pause
