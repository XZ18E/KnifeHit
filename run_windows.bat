@echo off
cd /d "%~dp0"
echo === Knife Hit ===

set PYCMD=
where py >nul 2>nul && set PYCMD=py
if not defined PYCMD (where python >nul 2>nul && set PYCMD=python)
if not defined PYCMD (
    echo Python was not found. Install Python from python.org and tick Add to PATH.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    %PYCMD% -m venv .venv
    if errorlevel 1 (
        echo Failed to create .venv
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"
python -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo Failed to install pygame-ce. Check internet connection and Python version 3.10-3.15.
    pause
    exit /b 1
)

python main.py
if errorlevel 1 pause
