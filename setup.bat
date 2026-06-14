@echo off
title EDID Spoofer
cd /d "%~dp0"

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found. Install Python 3.6+ and make sure it's in your PATH.
    echo https://www.python.org/downloads/
    pause
    exit /b 1
)

python edid_cli.py
pause
