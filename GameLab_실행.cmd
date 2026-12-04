@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 goto failed
if /I "%~1"=="--check" goto check
if not exist ".venv\Scripts\python.exe" (
    echo Preparing the Game Lab environment...
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import streamlit, pypdf" >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
if not exist ".env" copy ".env.example" ".env" >nul
".venv\Scripts\python.exe" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health',timeout=2)" >nul 2>nul
if not errorlevel 1 (
    start "" "http://127.0.0.1:8501/"
    exit /b 0
)
echo Starting Game Lab. Press Ctrl+C in this window to stop the server.
".venv\Scripts\python.exe" scripts\launch_app.py
if errorlevel 1 goto failed
exit /b 0
:check
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" -c "import streamlit, pypdf; from pathlib import Path; assert Path('app.py').is_file(); print('Game Lab launcher check: OK')"
exit /b %errorlevel%
:failed
echo Game Lab could not start. Check Python installation and network access.
pause
exit /b 1
