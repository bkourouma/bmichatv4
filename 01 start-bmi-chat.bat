@echo off
setlocal enabledelayedexpansion

echo ========================================
echo       BMI Chat System Startup
echo ========================================
echo.

:: Set colors for better visibility
color 0A

:: Change to project directory
cd /d "%~dp0"

echo [1/5] Stopping existing processes on ports 3000 and 4000...
echo.

:: Function to kill processes on a specific port
:: Kill processes on port 4000 (Backend)
echo 🛑 Checking port 4000 (Backend)...
set "found_4000=false"
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :4000 ^| findstr LISTENING') do (
    set pid=%%a
    set "found_4000=true"
    echo Found process !pid! on port 4000, terminating...
    taskkill /F /PID !pid! >nul 2>&1
    if !errorlevel! equ 0 (
        echo ✅ Successfully stopped process !pid!
    ) else (
        echo ⚠️  Could not stop process !pid!
    )
)
if "!found_4000!"=="false" (
    echo ℹ️  Port 4000 is already free
)

:: Kill processes on port 3000 (Frontend)
echo 🛑 Checking port 3000 (Frontend)...
set "found_3000=false"
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :3000 ^| findstr LISTENING') do (
    set pid=%%a
    set "found_3000=true"
    echo Found process !pid! on port 3000, terminating...
    taskkill /F /PID !pid! >nul 2>&1
    if !errorlevel! equ 0 (
        echo ✅ Successfully stopped process !pid!
    ) else (
        echo ⚠️  Could not stop process !pid!
    )
)
if "!found_3000!"=="false" (
    echo ℹ️  Port 3000 is already free
)

:: Additional cleanup - kill any BMI Chat related processes
echo 🧹 Cleaning up BMI Chat processes...
taskkill /F /FI "WINDOWTITLE eq BMI Chat Backend*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq BMI Chat Frontend*" >nul 2>&1

:: Wait a moment for processes to fully terminate
echo ⏳ Waiting for processes to terminate...
timeout /t 3 /nobreak >nul

:: Also kill any uvicorn or node processes that might be hanging
echo.
echo [2/5] Cleaning up any hanging processes...
taskkill /F /IM "uvicorn.exe" >nul 2>&1
taskkill /F /IM "python.exe" /FI "WINDOWTITLE eq *uvicorn*" >nul 2>&1
taskkill /F /IM "node.exe" /FI "WINDOWTITLE eq *vite*" >nul 2>&1

echo ✅ Port cleanup completed
echo.

:: Wait a moment for ports to be released
echo [3/5] Waiting for ports to be released...
timeout /t 3 /nobreak >nul
echo ✅ Ready to start services
echo.

:: Check if required directories exist
echo [4/5] Verifying project structure...
if not exist "app\main.py" (
    echo ❌ Error: Backend files not found! Make sure you're in the correct directory.
    echo Current directory: %CD%
    pause
    exit /b 1
)

if not exist "frontend\package.json" (
    echo ❌ Error: Frontend files not found! Make sure frontend directory exists.
    pause
    exit /b 1
)

echo ✅ Project structure verified
echo.

:: Start the backend and frontend
echo [5/5] Starting BMI Chat System...
echo.

:: Create a new command window for the backend
echo 🚀 Starting Backend (FastAPI) on port 4000...
start "BMI Chat Backend" cmd /k "echo Starting BMI Chat Backend... && python -m uvicorn app.main:app --host 0.0.0.0 --port 4000 --reload"

:: Wait a bit for backend to start
echo ⏳ Waiting for backend to initialize...
timeout /t 8 /nobreak >nul

:: Create a new command window for the frontend
echo 🚀 Starting Frontend (React) on port 3000...
start "BMI Chat Frontend" cmd /k "echo Starting BMI Chat Frontend... && cd frontend && npm run dev -- --port 3000"

:: Wait a bit for frontend to start
echo ⏳ Waiting for frontend to initialize...
timeout /t 5 /nobreak >nul

echo.
echo ========================================
echo     BMI Chat System Started! 🎉
echo ========================================
echo.
echo 📊 Backend API:  http://localhost:4000
echo 🌐 Frontend App: http://localhost:3000
echo.
echo 📝 Two new command windows have opened:
echo    - BMI Chat Backend (FastAPI server)
echo    - BMI Chat Frontend (React dev server)
echo.
echo 🔗 Opening browser in 5 seconds...
timeout /t 5 /nobreak >nul

:: Open the frontend in default browser
start http://localhost:3000

echo.
echo ✅ BMI Chat System is now running!
echo.
echo 💡 Tips:
echo    - Keep both terminal windows open
echo    - The system will auto-reload on code changes
echo    - Close terminal windows to stop the servers
echo.
echo Press any key to close this window...
pause >nul
