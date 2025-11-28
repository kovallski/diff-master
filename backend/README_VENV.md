# Создание виртуального окружения

## Быстрый старт

Выполните один из следующих вариантов в терминале из корня проекта:

### Вариант 1: Автоматический поиск Python (РЕКОМЕНДУЕТСЯ, если python/py не работают)
```powershell
.\backend\find_and_create_venv.ps1
```

Этот скрипт автоматически найдет установленный Python и создаст виртуальное окружение.

### Вариант 2: Использовать Python launcher
```powershell
py backend\setup_venv.py
```

или

```powershell
cd backend
py -m venv venv
```

### Вариант 3: Использовать batch файл
```cmd
backend\create_venv.bat
```

### Вариант 4: Использовать PowerShell скрипт
```powershell
.\backend\create_venv.ps1
```

## Если Python не найден

Если вы получаете ошибку "Python was not found", попробуйте:

1. **Использовать Python launcher `py`:**
   ```powershell
   py --version  # Проверьте, что py работает
   py -m venv backend\venv
   ```

2. **Найти Python вручную:**
   ```powershell
   # Проверьте стандартные пути установки
   Get-ChildItem "$env:LOCALAPPDATA\Programs\Python" -Recurse -Filter "python.exe" -ErrorAction SilentlyContinue
   Get-ChildItem "$env:ProgramFiles\Python*" -Recurse -Filter "python.exe" -ErrorAction SilentlyContinue
   ```

3. **Добавить Python в PATH:**
   - Откройте "Параметры системы" → "Переменные среды"
   - Добавьте путь к Python в переменную PATH
   - Обычные пути: `C:\Python3x\` или `C:\Users\<User>\AppData\Local\Programs\Python\Python3x\`

4. **Использовать полный путь к Python:**
   ```powershell
   & "C:\Python39\python.exe" -m venv backend\venv
   ```

## Активация виртуального окружения

После создания виртуального окружения активируйте его:

### Если появляется ошибка "выполнение сценариев отключено"

**Вариант 1: Использовать обходной путь (рекомендуется, не требует прав администратора):**
```powershell
cd backend
powershell -ExecutionPolicy Bypass -File .\venv\Scripts\Activate.ps1
```

**Вариант 2: Использовать batch файл (работает всегда):**
```cmd
cd backend
venv\Scripts\activate.bat
```

**Вариант 3: Изменить политику выполнения (требует прав):**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\backend\venv\Scripts\Activate.ps1
```

**Вариант 4: Временно обойти политику для одной команды:**
```powershell
cd backend
powershell -ExecutionPolicy Bypass -Command ".\venv\Scripts\Activate.ps1"
```

### Обычная активация (если политика уже настроена):

**Windows PowerShell:**
```powershell
cd backend
.\venv\Scripts\Activate.ps1
```

**Windows CMD:**
```cmd
cd backend
venv\Scripts\activate.bat
```

## Установка зависимостей

После активации виртуального окружения:
```powershell
pip install -r backend\requirements.txt
```

