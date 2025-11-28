# Пошаговая настройка Backend

## ✅ Шаг 1: Виртуальное окружение активировано
Вы уже выполнили этот шаг! ✓

## 📦 Шаг 2: Установка зависимостей

В активированном виртуальном окружении выполните:

```powershell
pip install -r requirements.txt
```

Это установит все необходимые пакеты (FastAPI, SQLAlchemy, Celery, и т.д.)

## 🐳 Шаг 3: Запуск инфраструктуры (Docker)

Откройте **новый терминал** в корне проекта и выполните:

```powershell
docker compose -f docker-compose.dev.yml up -d
```

Это запустит:
- PostgreSQL (база данных) на порту 5432
- Redis (для Celery) на порту 6379

Проверьте, что контейнеры запущены:
```powershell
docker ps
```

## 🗄️ Шаг 4: Применение миграций базы данных

В терминале с активированным виртуальным окружением (в папке `backend`):

```powershell
alembic upgrade head
```

Это создаст все необходимые таблицы в базе данных.

## 🚀 Шаг 5: Запуск сервера

### Терминал 1: API сервер

В папке `backend` с активированным виртуальным окружением:

```powershell
uvicorn app.app:app --reload --host 0.0.0.0 --port 8000
```

Сервер будет доступен по адресу: http://localhost:8000
Документация API: http://localhost:8000/docs

### Терминал 2: Celery Worker (опционально, для фоновых задач)

В папке `backend` с активированным виртуальным окружением:

```powershell
celery -A app.worker.celery_app worker --loglevel=info
```

## ✅ Проверка

1. Откройте в браузере: http://localhost:8000/docs
2. Вы должны увидеть Swagger документацию API

## 🔧 Если что-то пошло не так

### Проблема: "Module not found"
**Решение:** Убедитесь, что виртуальное окружение активировано и зависимости установлены:
```powershell
pip install -r requirements.txt
```

### Проблема: "Connection refused" к базе данных
**Решение:** Проверьте, что Docker контейнеры запущены:
```powershell
docker ps
docker compose -f docker-compose.dev.yml up -d
```

### Проблема: "Table does not exist"
**Решение:** Примените миграции:
```powershell
alembic upgrade head
```

