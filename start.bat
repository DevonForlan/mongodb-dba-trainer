@echo off
rem Starts the MongoDB DBA Trainer on http://127.0.0.1:8000 (works from any location; uses the first working venv).
cd /d "%~dp0"
set PORT=%1
if "%PORT%"=="" set PORT=8000
set PY=
for %%V in (.venv313 .venv) do if not defined PY if exist "%%V\Scripts\python.exe" ("%%V\Scripts\python.exe" -c "import fastapi,uvicorn" >nul 2>nul && set PY=%%V\Scripts\python.exe)
if not defined PY (echo No working virtualenv found. Create one: python -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt & exit /b 1)
echo Using %PY%  -  opening http://127.0.0.1:%PORT%/dashboard.html
start "" "http://127.0.0.1:%PORT%/dashboard.html"
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%
