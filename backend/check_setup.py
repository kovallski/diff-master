#!/usr/bin/env python3
"""
Скрипт для проверки настроек проекта
"""
import sys
from pathlib import Path
import os

# Добавляем путь к app
sys.path.insert(0, str(Path(__file__).parent / "app"))

def check_env_file():
    """Проверка .env файла"""
    print("=" * 60)
    print("1. ПРОВЕРКА .env ФАЙЛА")
    print("=" * 60)
    
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        print("❌ Файл .env не найден!")
        print(f"   Ожидаемый путь: {env_path}")
        return False
    
    print(f"✓ Файл .env найден: {env_path}")
    
    # Читаем и проверяем содержимое
    required_vars = [
        "DATABASE_URL",
        "SECRET_KEY",
        "CELERY_BROKER_URL",
        "CELERY_RESULT_BACKEND",
        "DISABLE_AUTH"
    ]
    
    with open(env_path, 'r', encoding='utf-8') as f:
        content = f.read()
        env_vars = {}
        for line in content.splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                env_vars[key.strip()] = value.strip()
    
    missing = []
    for var in required_vars:
        if var not in env_vars:
            missing.append(var)
            print(f"❌ Отсутствует: {var}")
        else:
            value = env_vars[var]
            if var == "SECRET_KEY":
                print(f"✓ {var}: {'*' * min(20, len(value))}...")
            elif var == "DATABASE_URL":
                print(f"✓ {var}: {value[:50]}...")
            else:
                print(f"✓ {var}: {value}")
    
    if missing:
        print(f"\n❌ Отсутствуют обязательные переменные: {', '.join(missing)}")
        return False
    
    print("\n✓ Все обязательные переменные присутствуют")
    return True

def check_database_connection():
    """Проверка подключения к базе данных"""
    print("\n" + "=" * 60)
    print("2. ПРОВЕРКА ПОДКЛЮЧЕНИЯ К БАЗЕ ДАННЫХ")
    print("=" * 60)
    
    try:
        from app.config import settings
        from app.database import engine
        
        print(f"✓ DATABASE_URL загружен: {settings.DATABASE_URL[:50]}...")
        
        # Пытаемся подключиться
        import asyncio
        from sqlalchemy import text
        
        async def test_connection():
            try:
                async with engine.begin() as conn:
                    result = await conn.execute(text("SELECT 1"))
                    result.scalar()
                print("✓ Подключение к базе данных успешно")
                return True
            except Exception as e:
                print(f"❌ Ошибка подключения к базе данных: {e}")
                return False
        
        return asyncio.run(test_connection())
    except Exception as e:
        print(f"❌ Ошибка при проверке базы данных: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_dependencies():
    """Проверка установленных зависимостей"""
    print("\n" + "=" * 60)
    print("3. ПРОВЕРКА ЗАВИСИМОСТЕЙ")
    print("=" * 60)
    
    required_packages = [
        "fastapi",
        "uvicorn",
        "sqlalchemy",
        "asyncpg",
        "alembic",
        "python-docx",
        "langchain",
        "langchain-openai",
        "pydantic",
        "pydantic-settings",
        "python-dotenv",
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"✓ {package}")
        except ImportError:
            print(f"❌ {package} - не установлен")
            missing.append(package)
    
    if missing:
        print(f"\n❌ Отсутствуют пакеты: {', '.join(missing)}")
        print("   Установите их командой: pip install -r requirements.txt")
        return False
    
    print("\n✓ Все основные зависимости установлены")
    return True

def check_parsing_functions():
    """Проверка функций парсинга"""
    print("\n" + "=" * 60)
    print("4. ПРОВЕРКА ФУНКЦИЙ ПАРСИНГА")
    print("=" * 60)
    
    try:
        from app.services.parsing import parse_document_structure, parse_txt_structure
        print("✓ parse_document_structure импортирована")
        print("✓ parse_txt_structure импортирована")
        return True
    except ImportError as e:
        print(f"❌ Ошибка импорта функций парсинга: {e}")
        return False

def main():
    print("\n" + "=" * 60)
    print("ПРОВЕРКА НАСТРОЕК ПРОЕКТА")
    print("=" * 60 + "\n")
    
    results = []
    results.append(("Файл .env", check_env_file()))
    results.append(("База данных", check_database_connection()))
    results.append(("Зависимости", check_dependencies()))
    results.append(("Функции парсинга", check_parsing_functions()))
    
    print("\n" + "=" * 60)
    print("ИТОГОВЫЙ РЕЗУЛЬТАТ")
    print("=" * 60)
    
    all_ok = True
    for name, result in results:
        status = "✓" if result else "❌"
        print(f"{status} {name}")
        if not result:
            all_ok = False
    
    if all_ok:
        print("\n✓ Все проверки пройдены успешно!")
    else:
        print("\n❌ Обнаружены проблемы. Исправьте их перед использованием.")
    
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())

