@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3 launch.py
) else (
    python launch.py
)
if errorlevel 1 (
    echo Check that Python 3.11 or newer is installed and port 8000 is free.
    pause
    exit /b 1
)
