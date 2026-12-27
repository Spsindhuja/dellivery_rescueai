@echo off
cd /d "%~dp0backend"
if not exist venv python -m venv venv
call venv\Scripts\activate.bat
pip install -r requirements.txt || exit /b 1
if not exist .env copy ..\.env.example .env
start "" http://127.0.0.1:8000/ui/
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
