# Load VITE_API_URL from repo root .env and start Vite on port 3000
$ErrorActionPreference = 'SilentlyContinue'

$root = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $root '.env'

if (Test-Path $envPath) {
    $lines = Get-Content $envPath | Where-Object { $_ -and ($_ -notmatch '^\s*#') }
    foreach ($line in $lines) {
        if ($line -match '^\s*VITE_API_URL\s*=\s*(.+)\s*$') {
            $value = $Matches[1].Trim('"')
            $env:VITE_API_URL = $value
            Write-Host "VITE_API_URL=$value"
        }
    }
} else {
    Write-Host ".env not found at $envPath. Using existing VITE_API_URL=$($env:VITE_API_URL)"
}

Push-Location (Join-Path $root 'frontend')
try {
    npm run dev
} finally {
    Pop-Location
}

