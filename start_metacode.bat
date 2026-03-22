@echo off
setlocal

set "ROOT=%~dp0"
set "BACKEND_DIR=%ROOT%backend"
set "FRONTEND_DIR=%ROOT%frontend"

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

echo [MetaCode] Starting backend...
start "MetaCode Backend" cmd /k "cd /d "%BACKEND_DIR%" && python -m uvicorn app.main:app --reload"

echo [MetaCode] Starting frontend...
start "MetaCode Frontend" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"

echo.
echo [MetaCode] Started.
echo Frontend: http://127.0.0.1:5173
echo Backend:  http://127.0.0.1:8000
echo.
echo Close the service by closing the opened terminal windows.
exit /b 0
