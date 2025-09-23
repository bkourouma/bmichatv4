@echo off
setlocal ENABLEEXTENSIONS ENABLEDELAYEDEXPANSION

REM Kill listeners on 4000 and 3000 then start backend and frontend
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0dev-stop.ps1"

REM Start backend (port 4000)
start "backend" cmd /c "cd /d %~dp0.. & python -m uvicorn app.main:app --host 0.0.0.0 --port 4000"

REM Start frontend (port 3000)
start "frontend" cmd /c "cd /d %~dp0..\frontend & npm run dev"

echo Backend: http://localhost:4000
echo Frontend: http://localhost:3000
endlocal
