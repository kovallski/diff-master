#!/usr/bin/env python
"""Скрипт для создания/обновления .env файла"""
import os
from pathlib import Path

# Содержимое .env файла
env_content = """DATABASE_URL=postgresql://legal_diff_user:dev123@localhost:5432/legal_diff
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
SECRET_KEY=n^dj9=m&zgsl!b-dkmq^20ypn=4)j@iq8ozm%v*h@#t-t=z=cb
OPENAI_API_KEY=sk-bf8cb200fe8f4b2e99e6f81e2511a083
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=noreply@example.com
SMTP_FROM_NAME=Legal Diff
BACKEND_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173
DISABLE_AUTH=true
"""

# Путь к .env файлу
script_dir = Path(__file__).parent.absolute()
env_path = script_dir / ".env"

print(f"Создание/обновление .env файла в: {env_path}")

# Если файл существует, обновляем его, сохраняя существующие значения
try:
    if env_path.exists():
        print("✓ Файл .env существует, обновляем DISABLE_AUTH...")
        with open(env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Обновляем или добавляем DISABLE_AUTH
        new_lines = []
        found = False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('DISABLE_AUTH='):
                new_lines.append('DISABLE_AUTH=true\n')
                found = True
            else:
                new_lines.append(line)
        
        if not found:
            # Убираем последний перевод строки, если он есть
            if new_lines and new_lines[-1].endswith('\n') and new_lines[-1].strip():
                new_lines.append('DISABLE_AUTH=true\n')
            else:
                if new_lines and not new_lines[-1].endswith('\n'):
                    new_lines[-1] = new_lines[-1] + '\n'
                new_lines.append('DISABLE_AUTH=true\n')
        
        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
        print("✓ DISABLE_AUTH=true обновлен в существующем файле")
    else:
        # Создаем новый файл
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(env_content)
    
    # Проверяем, что файл создан
    if env_path.exists():
        file_size = env_path.stat().st_size
        print(f"✓ Файл .env создан успешно!")
        print(f"  Размер: {file_size} байт")
        
        # Показываем первые строки
        with open(env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            print(f"  Количество строк: {len(lines)}")
            print(f"  Первые 3 строки:")
            for i, line in enumerate(lines[:3], 1):
                print(f"    {i}. {line.strip()}")
    else:
        print("✗ Ошибка: файл не был создан")
        
except Exception as e:
    print(f"✗ Ошибка при создании файла: {e}")
    import traceback
    traceback.print_exc()





