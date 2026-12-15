@echo off
setlocal
cd /d "%~dp0"

echo ====================================================
echo   VoiceOps Local Launcher (Backend + Frontend)
echo ====================================================
echo [1/2] Starting backend server (auto port probe)...
start "VoiceOps Backend" /D "%~dp0" cmd /k "chcp 65001 > nul && python scripts\start_backend.py"

echo [2/2] Waiting for backend proxy sync and starting frontend...
ping -n 4 127.0.0.1 > nul
start "VoiceOps Frontend" /D "%~dp0frontend" cmd /k "npm run dev"

echo.
echo ====================================================
echo [OK] Backend and Frontend launched in new windows.
echo      Workbench: http://localhost:3000
echo      Manual:    http://localhost:3000/guide
echo      API Docs:  http://localhost:3000/docs
echo ====================================================
endlocal
