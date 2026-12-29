@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || python -m venv .venv || goto error
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
if not exist ".env" copy ".env.example" ".env"
echo.
echo Open http://127.0.0.1:8000 in your browser.
echo Stop with Ctrl+C. Configure .env to enable Gemini and Alumnx Jobs.
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
goto end
:error
echo Setup failed. Install Python 3.12 and run again.
pause
:end
