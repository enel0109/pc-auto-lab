@echo off
cd /d "%~dp0"
git pull
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
".venv\Scripts\python.exe" step5_bridge.py
pause
