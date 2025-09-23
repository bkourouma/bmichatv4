# BMI Chat Frontend Startup Script
# Starts the React frontend on port 3000

Write-Host "🚀 Starting BMI Chat Frontend..." -ForegroundColor Green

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

# Stop any processes on port 3000
Stop-ProcessesOnPort -Port 3000

# Change to frontend directory
Set-Location "D:/ONEDRIVE/APPS/ChatBotsSaas/frontend"

# Start frontend
Write-Host "🚀 Starting frontend development server..." -ForegroundColor Green
Write-Host "📍 Frontend will be available at: http://localhost:3000" -ForegroundColor Cyan
Write-Host "🔐 Login page: http://localhost:3000/login" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host "=" * 50

npm run dev
