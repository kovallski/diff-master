#!/usr/bin/env python
"""Скрипт для установки fastapi-users"""
import subprocess
import sys

print("Установка fastapi-users...")
result = subprocess.run(
    [sys.executable, "-m", "pip", "install", "fastapi-users[sqlalchemy]>=12.0.0"],
    capture_output=True,
    text=True
)

print("STDOUT:", result.stdout)
print("STDERR:", result.stderr)
print("Return code:", result.returncode)

if result.returncode == 0:
    print("✓ fastapi-users установлен успешно!")
    
    # Проверяем импорт
    try:
        import fastapi_users
        print(f"✓ Импорт успешен: {fastapi_users.__file__}")
    except ImportError as e:
        print(f"✗ Ошибка импорта: {e}")
else:
    print("✗ Ошибка при установке")

