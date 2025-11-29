# Fix Alembic migrations when tables already exist
Write-Host "Fixing Alembic migration state..." -ForegroundColor Green
Write-Host "This will mark all migrations as applied without running them." -ForegroundColor Yellow
Write-Host ""

# Get the latest migration revision (head)
$headRevision = "f1e2d3c4a1b2"

Write-Host "Stamping database with head revision: $headRevision" -ForegroundColor Cyan

.\venv\Scripts\python.exe -m alembic stamp head

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Success! Migration state fixed." -ForegroundColor Green
    Write-Host "You can now run: uvicorn app.app:app --reload --host 0.0.0.0 --port 8000" -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "Error fixing migration state." -ForegroundColor Red
}

