@echo off
title AI Crowd Intelligence — Auto Fix and Run
color 0A

echo.
echo ============================================================
echo   AI Crowd Intelligence Platform — Auto Fix and Run
echo ============================================================
echo.
echo This script will:
echo   1. Delete corrupt yolov8n.pt
echo   2. Install/upgrade all packages
echo   3. Download a fresh model from GitHub
echo   4. Launch the dashboard
echo.
pause

REM ── Step 1: Delete corrupt model everywhere ─────────────────────
echo.
echo [1/4] Deleting corrupt yolov8n.pt from all locations...

if exist "yolov8n.pt" (
    del /f /q "yolov8n.pt"
    echo       Deleted from project folder.
) else (
    echo       Not in project folder.
)

REM Also delete from Windows user cache
set CACHE1=%USERPROFILE%\.cache\ultralytics\yolov8n.pt
set CACHE2=%LOCALAPPDATA%\ultralytics\yolov8n.pt
set CACHE3=%APPDATA%\ultralytics\yolov8n.pt

if exist "%CACHE1%" ( del /f /q "%CACHE1%" && echo       Deleted from %CACHE1% )
if exist "%CACHE2%" ( del /f /q "%CACHE2%" && echo       Deleted from %CACHE2% )
if exist "%CACHE3%" ( del /f /q "%CACHE3%" && echo       Deleted from %CACHE3% )

echo       Done.

REM ── Step 2: Install/upgrade packages ────────────────────────────
echo.
echo [2/4] Installing and upgrading packages...
pip install --upgrade ultralytics opencv-contrib-python streamlit pandas numpy requests
echo       Done.

REM ── Step 3: Download fresh model directly from GitHub ───────────
echo.
echo [3/4] Downloading fresh yolov8n.pt directly from GitHub...
echo       URL: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt
echo.
python -c "import urllib.request; print('Downloading...'); urllib.request.urlretrieve('https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt', 'yolov8n.pt'); print('Done!')"

REM Verify download
python -c "
import os, sys
path = 'yolov8n.pt'
if not os.path.exists(path):
    print('ERROR: Download failed - file not found')
    sys.exit(1)
with open(path,'rb') as f:
    magic = f.read(4)
if magic != b'PK\x03\x04':
    print('ERROR: Downloaded file is invalid (bad magic bytes)')
    sys.exit(1)
size_mb = os.path.getsize(path)/1048576
print(f'Verified OK - {size_mb:.1f} MB')
"

if errorlevel 1 (
    echo.
    echo ERROR: Download failed. Check your internet connection.
    echo.
    echo Manual alternative:
    echo   Go to: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt
    echo   Save as: yolov8n.pt in this folder
    pause
    exit /b 1
)

REM ── Step 4: Launch the app ───────────────────────────────────────
echo.
echo [4/4] Launching AI Crowd Intelligence Platform...
echo       Browser will open at: http://localhost:8501
echo       Press Ctrl+C to stop.
echo.
streamlit run app.py

pause
