@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" qa\check_live.py
pause
