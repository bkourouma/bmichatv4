# Stop anything listening on ports 4000 and 3000
$ErrorActionPreference = 'SilentlyContinue'

function Kill-Port([int]$Port) {
    try {
        $pids = (Get-NetTCPConnection -LocalPort $Port -State Listen | Select-Object -ExpandProperty OwningProcess | Sort-Object -Unique)
        if ($pids) {
            foreach ($pid in $pids) {
                Write-Host "Killing PID $pid on port $Port"
                Stop-Process -Id $pid -Force
            }
        } else {
            Write-Host "No listeners on port $Port"
        }
    } catch {}
}

Kill-Port 4000
Kill-Port 3000
Write-Host "Stopped listeners on 4000 and 3000."
