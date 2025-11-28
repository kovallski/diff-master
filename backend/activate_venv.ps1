# Скрипт для активации виртуального окружения с обходом политики выполнения
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$activateScript = Join-Path $scriptDir "venv\Scripts\Activate.ps1"

if (-not (Test-Path $activateScript)) {
    Write-Host "Ошибка: Виртуальное окружение не найдено!" -ForegroundColor Red
    Write-Host "Путь: $activateScript" -ForegroundColor Gray
    Write-Host "`nСначала создайте виртуальное окружение:" -ForegroundColor Yellow
    Write-Host "  .\find_and_create_venv.ps1" -ForegroundColor Cyan
    exit 1
}

Write-Host "Активация виртуального окружения..." -ForegroundColor Green

# Используем обходной путь для выполнения скрипта активации
try {
    # Запускаем активацию с обходом политики выполнения
    & powershell -ExecutionPolicy Bypass -File $activateScript
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n✓ Виртуальное окружение активировано!" -ForegroundColor Green
        Write-Host "`nТеперь вы можете установить зависимости:" -ForegroundColor Yellow
        Write-Host "  pip install -r requirements.txt" -ForegroundColor Cyan
    }
} catch {
    Write-Host "`nОшибка при активации: $_" -ForegroundColor Red
    Write-Host "`nПопробуйте использовать batch файл:" -ForegroundColor Yellow
    Write-Host "  venv\Scripts\activate.bat" -ForegroundColor Cyan
    exit 1
}

