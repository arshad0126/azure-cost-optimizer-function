@echo off
echo ===================================================
echo   Azure Cost Optimizer Local Serverless Environment
echo ===================================================
cd /d "%~dp0"

:: Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found in your system path.
    echo Please install Python and try again.
    pause
    exit /b
)

if not exist .venv (
    echo [INFO] Creating Python Virtual Environment (.venv)...
    python -m venv .venv
)

echo [INFO] Activating virtual environment...
call .venv\Scripts\activate

echo [INFO] Installing Azure SDK & dependencies (requirements.txt)...
pip install -r requirements.txt --quiet

echo.
echo [INFO] Running Dry-Run script...
python dry_run.py

pause
