# Script to create virtual environment
$backendDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPath = Join-Path $backendDir "venv"

if (Test-Path $venvPath) {
    Write-Host "Virtual environment already exists at $venvPath"
    exit 0
}

Write-Host "Searching for Python..."

# Try to find Python - check py launcher first (most reliable on Windows)
$pythonExe = $null
$pythonCmds = @("py", "python", "python3")

foreach ($cmd in $pythonCmds) {
    try {
        $found = Get-Command $cmd -ErrorAction Stop
        $pythonExe = $found.Source
        Write-Host "Found Python at: $pythonExe"
        break
    } catch {
        continue
    }
}

# If not found in PATH, try common installation paths
if (-not $pythonExe) {
    $commonPaths = @(
        "$env:LOCALAPPDATA\Programs\Python",
        "$env:ProgramFiles\Python*",
        "${env:ProgramFiles(x86)}\Python*"
    )
    
    foreach ($basePath in $commonPaths) {
        $pythonPaths = Get-ChildItem -Path $basePath -Filter "python.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($pythonPaths) {
            $pythonExe = $pythonPaths.FullName
            Write-Host "Found Python at: $pythonExe"
            break
        }
    }
}

if (-not $pythonExe) {
    Write-Host ""
    Write-Host "ERROR: Python not found!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please try one of the following:"
    Write-Host "  1. Install Python from https://www.python.org/downloads/"
    Write-Host "  2. Make sure Python is added to PATH"
    Write-Host "  3. Use the full path to python.exe"
    Write-Host "  4. Try running: py -m venv venv"
    Write-Host ""
    exit 1
}

# Create virtual environment
Write-Host "Creating virtual environment at: $venvPath"
& $pythonExe -m venv $venvPath

if ($LASTEXITCODE -eq 0) {
    Write-Host "Virtual environment created successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "To activate it, run:"
    Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor Cyan
} else {
    Write-Host "Failed to create virtual environment" -ForegroundColor Red
    exit 1
}

