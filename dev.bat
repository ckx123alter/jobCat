@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHON=C:\Users\CKX\AppData\Local\Programs\Python\Python311\python.exe"

if not exist "%PYTHON%" (
    echo [ERROR] Python not found: %PYTHON%
    pause
    exit /b 1
)

echo ============================================
echo   QiuZhiMiao - Dev Mode ^(HMR Enabled^)
echo ============================================
echo.

cd frontend

if not exist "node_modules\" (
    echo [1/3] Installing frontend dependencies...
    call npm install --no-audit --no-fund
    echo   Done
) else (
    echo [1/3] Dependencies already installed, skip
)

cd ..

echo [2/3] Starting backend on http://127.0.0.1:8000
start "QiuZhiMiao Backend" "%PYTHON%" -m uvicorn backend.app:app --host 0.0.0.0 --port 8000

echo [3/3] Starting frontend dev server ^(HMR^)...
echo.
echo   Press Ctrl+C to stop
echo ============================================

cd frontend
call npx vite --host --open
