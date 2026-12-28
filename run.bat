@echo off
cd /d "%~dp0"
if not exist venv (
  echo Creating Python virtual environment...
  py -3.12 -m venv venv
  if errorlevel 1 python -m venv venv
)
call venv\Scripts\activate
echo Installing or updating dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env (
  copy .env.example .env
  echo.
  echo IMPORTANT: Add your Gemini API key to the .env file, then run run.bat again.
  notepad .env
  pause
  exit /b
)
echo Starting ResumeIQ AI...
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
pause
