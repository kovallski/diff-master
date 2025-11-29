# Backend server startup script
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

Write-Host "Starting backend server..." -ForegroundColor Green
Write-Host "Directory: $scriptDir" -ForegroundColor Gray

# Check for .env file
$envPath = Join-Path $scriptDir ".env"
if (-not (Test-Path $envPath)) {
    Write-Host ""
    Write-Host "Creating .env file..." -ForegroundColor Yellow
    python create_env_file.py
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error creating .env file!" -ForegroundColor Red
        exit 1
    }
}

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

# Activate virtual environment and start server
Write-Host ""
Write-Host "Activating virtual environment and starting server..." -ForegroundColor Green
Write-Host "Server will be available at: http://localhost:8000" -ForegroundColor Cyan
Write-Host "API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host ""

& $venvPath -m uvicorn app.app:app --reload --host 0.0.0.0 --port 8000
