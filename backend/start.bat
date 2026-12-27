@echo off
:: Dellivery RescueAI Backend Startup
echo Starting Dellivery RescueAI Backend...

:: Change to backend directory
cd /d "%~dp0"

:: Activate virtual environment if it exists
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
    echo Virtual environment activated
) else (
    echo No virtual environment found
    echo Running with system Python
)

:: Install dependencies if needed
if not exist .\libs\fastapi.py (
    echo Installing dependencies...
    pip install -r requirements.txt
)

:: Set environment variables if not already set
if "%TMS_API_KEY%" == "" (
    set TMS_API_KEY=
)

:: Start the server
echo Starting Uvicorn server...
call uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
