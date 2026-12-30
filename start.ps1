param(
    [switch]$Restart
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$EnvFile = Join-Path $Root ".env"
$EnvExample = Join-Path $Root ".env.example"

if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "Created .env from .env.example (SQLite fallback enabled)." -ForegroundColor Cyan
}

if (-not (Test-Path $VenvPython)) {
    throw "Backend virtual environment not found at $VenvPython. Create it and run 'pip install -r backend/requirements.txt'."
}

function Get-ListeningPid([int]$Port) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) { return $conn.OwningProcess }
    return $null
}

$backendPid = Get-ListeningPid 5000
$frontendPid = Get-ListeningPid 5173

if ($Restart) {
    foreach ($procId in @($backendPid, $frontendPid) | Where-Object { $_ } | Select-Object -Unique) {
        Write-Host "Stopping existing process PID $procId..." -ForegroundColor Yellow
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 1
    $backendPid = Get-ListeningPid 5000
    $frontendPid = Get-ListeningPid 5173
}

if ($backendPid) {
    Write-Host "Backend already listening on http://127.0.0.1:5000 (PID $backendPid)." -ForegroundColor Green
} else {
    Write-Host "Starting Flask backend on http://127.0.0.1:5000..." -ForegroundColor Cyan
    Start-Process -FilePath $VenvPython -ArgumentList "run.py" -WorkingDirectory $BackendDir
}

if ($frontendPid) {
    Write-Host "Frontend already listening on http://127.0.0.1:5173 (PID $frontendPid)." -ForegroundColor Green
} else {
    Write-Host "Starting Vite frontend on http://127.0.0.1:5173..." -ForegroundColor Cyan
    Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory $FrontendDir
}

Write-Host ""
Write-Host "MediBot URLs:" -ForegroundColor White
Write-Host "  Frontend: http://127.0.0.1:5173/ (or http://localhost:5173/)"
Write-Host "  Backend:  http://127.0.0.1:5000/api/health"
Write-Host "Use '.\start.ps1 -Restart' to restart both servers cleanly." -ForegroundColor DarkGray
