@echo off
setlocal

set "ROOT=%~dp0"
set "BACKEND_DIR=%ROOT%backend"
set "FRONTEND_DIR=%ROOT%frontend"
set "VENV_PYTHON=D:\python\gpugpugpu\.venv\Scripts\python.exe"

if not exist "%BACKEND_DIR%\app\main.py" (
  echo [MetaCode] Backend entry not found: "%BACKEND_DIR%\app\main.py"
  pause
  exit /b 1
)

if not exist "%FRONTEND_DIR%\package.json" (
  echo [MetaCode] Frontend entry not found: "%FRONTEND_DIR%\package.json"
  pause
  exit /b 1
)

if not exist "%VENV_PYTHON%" (
  echo [MetaCode] Virtual environment Python not found: "%VENV_PYTHON%"
  pause
  exit /b 1
)

echo [MetaCode] Starting backend with gpugpugpu .venv...
start "MetaCode Backend" cmd /k "cd /d "%BACKEND_DIR%" && "%VENV_PYTHON%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

echo [MetaCode] Starting frontend...
start "MetaCode Frontend" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"

echo.
echo [MetaCode] Started.
echo Frontend: use the port shown by Vite (usually http://127.0.0.1:5173)
echo Backend:  http://127.0.0.1:8000
echo.
echo Close the service by closing the opened terminal windows.
exit /b 0
