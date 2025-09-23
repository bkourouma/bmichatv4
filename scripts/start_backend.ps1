# BMI Chat Backend Startup Script
# Stops any processes on port 4000 and starts backend on port 4001

Write-Host "🚀 Starting BMI Chat Backend..." -ForegroundColor Green

# Function to kill processes on a specific port
function Stop-ProcessesOnPort {
    param([int]$Port)
    
    Write-Host "🔍 Checking for processes on port $Port..." -ForegroundColor Yellow
    
    $processes = netstat -ano | Select-String ":$Port.*LISTENING"
    
    if ($processes) {
        Write-Host "⚠️ Found processes on port $Port, stopping them..." -ForegroundColor Yellow
        
        foreach ($line in $processes) {
            $processId = ($line -split '\s+')[-1]
            if ($processId -match '^\d+$') {
                try {
                    Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
                    Write-Host "✅ Stopped process $processId" -ForegroundColor Green
                } catch {
                    Write-Host "⚠️ Could not stop process $processId" -ForegroundColor Yellow
                }
            }
        }
        
        # Wait a moment for processes to stop
        Start-Sleep -Seconds 2
    } else {
        Write-Host "✅ Port $Port is free" -ForegroundColor Green
    }
}

# Stop any processes on port 4000 to avoid conflicts
Stop-ProcessesOnPort -Port 4000

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Cyan
& "D:/ONEDRIVE/APPS/ChatBotsSaas/.venv/Scripts/Activate.ps1"

# Start backend on port 4000
Write-Host "🚀 Starting backend server on port 4000..." -ForegroundColor Green
Write-Host "📍 Backend will be available at: http://localhost:4000" -ForegroundColor Cyan
Write-Host "📖 API Documentation: http://localhost:4000/docs" -ForegroundColor Cyan
Write-Host "❤️ Health Check: http://localhost:4000/health" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host "=" * 50

python -m uvicorn app.main:app --host 0.0.0.0 --port 4000 --reload
