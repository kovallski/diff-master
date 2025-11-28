# Скрипт для поиска Python и создания виртуального окружения
Write-Host "Поиск Python..." -ForegroundColor Yellow

$pythonExe = $null
$foundPaths = @()

# 1. Проверяем стандартные команды
Write-Host "`n1. Проверка команд в PATH..." -ForegroundColor Cyan
$commands = @("python", "python3", "py")
foreach ($cmd in $commands) {
    try {
        $result = Get-Command $cmd -ErrorAction Stop
        $foundPaths += "Команда '$cmd' -> $($result.Source)"
        if (-not $pythonExe) {
            $pythonExe = $result.Source
        }
    } catch {
        Write-Host "  '$cmd' не найден" -ForegroundColor Gray
    }
}

# 2. Проверяем стандартные пути установки
Write-Host "`n2. Проверка стандартных путей установки..." -ForegroundColor Cyan

$searchPaths = @(
    "$env:LOCALAPPDATA\Programs\Python",
    "$env:ProgramFiles\Python*",
    "${env:ProgramFiles(x86)}\Python*",
    "C:\Python*",
    "$env:USERPROFILE\Python*"
)

foreach ($basePath in $searchPaths) {
    try {
        $pythonFiles = Get-ChildItem -Path $basePath -Filter "python.exe" -Recurse -ErrorAction SilentlyContinue
        foreach ($file in $pythonFiles) {
            $foundPaths += "Файл: $($file.FullName)"
            if (-not $pythonExe) {
                $pythonExe = $file.FullName
            }
        }
    } catch {
        # Игнорируем ошибки
    }
}

# 3. Проверяем через реестр (Windows)
Write-Host "`n3. Проверка через реестр Windows..." -ForegroundColor Cyan
try {
    $regPaths = @(
        "HKLM:\SOFTWARE\Python\PythonCore\*\InstallPath",
        "HKCU:\SOFTWARE\Python\PythonCore\*\InstallPath"
    )
    
    foreach ($regPath in $regPaths) {
        $installPaths = Get-ItemProperty -Path $regPath -ErrorAction SilentlyContinue
        if ($installPaths) {
            foreach ($path in $installPaths) {
                $pythonPath = Join-Path $path.ExecutablePath "python.exe"
                if (Test-Path $pythonPath) {
                    $foundPaths += "Реестр: $pythonPath"
                    if (-not $pythonExe) {
                        $pythonExe = $pythonPath
                    }
                }
            }
        }
    }
} catch {
    Write-Host "  Не удалось проверить реестр" -ForegroundColor Gray
}

# Выводим результаты
Write-Host "`n" + "="*60 -ForegroundColor Green
if ($foundPaths.Count -gt 0) {
    Write-Host "Найдено Python установок:" -ForegroundColor Green
    foreach ($path in $foundPaths) {
        Write-Host "  - $path" -ForegroundColor White
    }
} else {
    Write-Host "Python не найден в стандартных местах!" -ForegroundColor Red
    Write-Host "`nПопробуйте:" -ForegroundColor Yellow
    Write-Host "  1. Установить Python с https://www.python.org/downloads/" -ForegroundColor White
    Write-Host "  2. При установке отметить 'Add Python to PATH'" -ForegroundColor White
    Write-Host "  3. Найти Python вручную и указать полный путь" -ForegroundColor White
    exit 1
}

# Создаем виртуальное окружение
if ($pythonExe) {
    Write-Host "`n" + "="*60 -ForegroundColor Green
    Write-Host "Используется: $pythonExe" -ForegroundColor Green
    
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $venvPath = Join-Path $scriptDir "venv"
    
    if (Test-Path $venvPath) {
        Write-Host "`nВиртуальное окружение уже существует: $venvPath" -ForegroundColor Yellow
        exit 0
    }
    
    Write-Host "`nСоздание виртуального окружения..." -ForegroundColor Cyan
    Write-Host "Путь: $venvPath" -ForegroundColor Gray
    
    try {
        & $pythonExe -m venv $venvPath
        if ($LASTEXITCODE -eq 0) {
            Write-Host "`n✓ Виртуальное окружение успешно создано!" -ForegroundColor Green
            Write-Host "`nДля активации выполните:" -ForegroundColor Yellow
            Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor Cyan
        } else {
            Write-Host "`n✗ Ошибка при создании виртуального окружения" -ForegroundColor Red
            exit 1
        }
    } catch {
        Write-Host "`n✗ Ошибка: $_" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "`nНе удалось определить путь к Python" -ForegroundColor Red
    exit 1
}



