@echo off
REM ===========================================================================
REM  Doosan M1013 Dual-Arm Monitor - one-click launcher (Windows)
REM  Messages are ASCII on purpose: Chinese text in .bat breaks under cp936.
REM ===========================================================================
setlocal
cd /d "%~dp0"

echo [1/4] Checking Python ...
where python >nul 2>&1
if errorlevel 1 (
    echo [error] "python" not found in PATH.
    echo         Install Python 3.10+ x64 from https://www.python.org/downloads/windows/
    echo         and tick "Add python.exe to PATH" during setup.
    pause
    exit /b 1
)

REM --- create venv + install deps on first run -------------------------------
if not exist ".venv\Scripts\pythonw.exe" (
    echo [2/4] Creating virtual environment .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [error] Failed to create venv. Check your Python installation.
        pause
        exit /b 1
    )
    echo [3/4] Installing dependencies ^(first run only, may take a few minutes^) ...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [error] Dependency installation failed.
        echo         Try a faster mirror:
        echo           .venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
        pause
        exit /b 1
    )
) else (
    echo [2/4] Virtual environment found, skipping install.
    echo [3/4] Dependencies already installed.
)

REM --- verify DRFL runtime ---------------------------------------------------
echo [4/4] Checking DRFL runtime ...
if not exist "drfl\DRFLWin64.dll" (
    if not exist "DRFLWin64.dll" (
        echo.
        echo [warn] DRFLWin64.dll not found in .\drfl\
        echo        Run this once to pull it from an existing Doosan/VisualGrip install:
        echo            python tools\setup_drfl.py
        echo        Or point config.json "dll_dir" to a folder containing DRFLWin64.dll.
        echo        Full guide: README.md  -^>  Step 3
        echo.
        echo        Launching anyway - the app will ask you to pick the folder.
        echo.
        pause
    )
)

start "" ".venv\Scripts\pythonw.exe" "app.py"
endlocal
