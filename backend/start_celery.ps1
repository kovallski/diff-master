# Celery worker startup script for Windows
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

Write-Host "Starting Celery worker..." -ForegroundColor Green
Write-Host "Directory: $scriptDir" -ForegroundColor Gray

# Check virtual environment
$venvPath = Join-Path $scriptDir "venv\Scripts\python.exe"
if (-not (Test-Path $venvPath)) {
    Write-Host "Error: Virtual environment not found!" -ForegroundColor Red
    Write-Host "Path: $venvPath" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Create virtual environment:" -ForegroundColor Yellow
    Write-Host "  python -m venv venv" -ForegroundColor Cyan
    exit 1
}

# Check if Redis is running
$redisRunning = docker ps --filter "name=legal-diff-redis-dev" --format "{{.Names}}" 2>$null
if (-not $redisRunning) {
    Write-Host ""
    Write-Host "Warning: Redis container may not be running!" -ForegroundColor Yellow
    Write-Host "Start Redis with: docker compose -f docker-compose.dev.yml up -d redis" -ForegroundColor Cyan
    Write-Host ""
}

Write-Host ""
Write-Host "Starting Celery worker with 'solo' pool (Windows compatible)..." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host ""

# Use solo pool on Windows (prefork doesn't work well on Windows)
& $venvPath -m celery -A app.worker.celery_app worker --pool=solo --loglevel=info

