# Kill anything on ports 4000 (backend) and 3000 (frontend), then start both
param(
    [switch]$Frontend = $true,
    [switch]$Backend = $true
)

$ErrorActionPreference = 'SilentlyContinue'

function Kill-Port([int]$Port) {
    try {
        $pids = (Get-NetTCPConnection -LocalPort $Port -State Listen | Select-Object -ExpandProperty OwningProcess | Sort-Object -Unique)
        if ($pids) {
            foreach ($pid in $pids) {
                Write-Host "Killing PID $pid on port $Port"
                Stop-Process -Id $pid -Force
            }
        }
    } catch {}
}

function Start-Backend() {
    Write-Host "Starting backend on :4000..."
    Start-Process -NoNewWindow powershell -ArgumentList "-NoProfile","-Command","python -m uvicorn app.main:app --host 0.0.0.0 --port 4000" | Out-Null
}

function Start-Frontend() {
    Write-Host "Starting frontend on :3000..."
    Push-Location "frontend"
    Start-Process -NoNewWindow powershell -ArgumentList "-NoProfile","-Command","npm run dev" | Out-Null
    Pop-Location
}

Write-Host "Stopping listeners on 4000 and 3000..."
Kill-Port 4000
Kill-Port 3000
Start-Sleep -Seconds 1

if ($Backend) { Start-Backend }
if ($Frontend) { Start-Frontend }

Write-Host "Done. Backend: http://localhost:4000  |  Frontend: http://localhost:3000"
