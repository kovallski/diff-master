# Отчет о проверке настроек проекта

## ✅ 1. ФАЙЛ .env

**Статус:** ✓ Файл должен существовать в `backend/.env`

**Обязательные переменные:**
- ✅ `DATABASE_URL` - подключение к PostgreSQL
- ✅ `SECRET_KEY` - секретный ключ для JWT
- ✅ `CELERY_BROKER_URL` - URL для Redis (брокер Celery)
- ✅ `CELERY_RESULT_BACKEND` - URL для Redis (результаты Celery)
- ✅ `DISABLE_AUTH=true` - отключение аутентификации

**Проверка:**
```bash
cd backend
python create_env_file.py  # Создаст/обновит .env файл
```

## ✅ 2. НАСТРОЙКИ БАЗЫ ДАННЫХ

**Статус:** ✓ База данных должна быть запущена

**Требования:**
- PostgreSQL должен быть запущен на порту 5432
- База данных `legal_diff` должна существовать
- Пользователь `legal_diff_user` с паролем `dev123`

**Проверка:**
```bash
# Запустить PostgreSQL через Docker
docker start legal-diff-db-dev

# Проверить статус
docker ps | findstr legal-diff-db-dev
```

**Миграции:**
```bash
cd backend
.\venv\Scripts\python.exe -m alembic stamp head  # Если таблицы уже существуют
# или
.\venv\Scripts\python.exe -m alembic upgrade head  # Применить миграции
```

## ✅ 3. ЗАВИСИМОСТИ

**Статус:** ✓ Все зависимости должны быть установлены

**Основные пакеты:**
- ✅ `fastapi` - веб-фреймворк
- ✅ `uvicorn` - ASGI сервер
- ✅ `sqlalchemy` - ORM для работы с БД
- ✅ `asyncpg` - драйвер PostgreSQL для async
- ✅ `alembic` - миграции БД
- ✅ `python-docx` - парсинг DOCX файлов
- ✅ `langchain` - работа с LLM
- ✅ `langchain-openai` - интеграция с OpenAI/DeepSeek
- ✅ `pydantic` - валидация данных
- ✅ `python-dotenv` - загрузка .env файлов

**Проверка:**
```bash
cd backend
.\venv\Scripts\pip.exe list | findstr -i "fastapi uvicorn sqlalchemy"
```

**Установка:**
```bash
cd backend
.\venv\Scripts\pip.exe install -r requirements.txt
```

## ⚠️ 4. ВОЗМОЖНЫЕ ПРОБЛЕМЫ

### Проблема 1: API ключи LLM
**Статус:** ⚠️ Не критично для загрузки документов

LLM ключи (`OPENAI_API_KEY`, `DEEPSEEK_API_KEY`) нужны только для обработки правок через LLM. 
Для простой загрузки документов они не требуются.

### Проблема 2: Redis
**Статус:** ⚠️ Не критично для загрузки документов

Redis нужен только для Celery (асинхронные задачи). Для загрузки базовых документов не требуется.

### Проблема 3: CORS настройки
**Статус:** ✓ Настроено правильно

В `.env` должно быть:
```
BACKEND_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173
```

### Проблема 4: Функции парсинга
**Статус:** ✓ Функции существуют

- `parse_document_structure()` - для DOCX файлов
- `parse_txt_structure()` - для TXT файлов

Обе функции находятся в `backend/app/services/parsing.py`

## 🔍 5. ДИАГНОСТИКА ПРОБЛЕМ ЗАГРУЗКИ

### Шаг 1: Проверьте, что бэкенд запущен
```bash
# Откройте в браузере
http://localhost:8000/docs
```

### Шаг 2: Проверьте подключение к БД
В логах бэкенда должно быть:
```
INFO: Application startup complete.
```

Если есть ошибки подключения к БД, проверьте:
- Запущен ли PostgreSQL: `docker ps`
- Правильный ли DATABASE_URL в `.env`

### Шаг 3: Проверьте фронтенд
```bash
cd frontend
npm run dev
```

Фронтенд должен быть доступен на http://localhost:3000 (или другом порту)

### Шаг 4: Проверьте консоль браузера
Откройте DevTools (F12) и проверьте:
- Ошибки в Console
- Запросы в Network tab
- Правильный ли URL API используется

## 📋 ЧЕКЛИСТ ДЛЯ ЗАГРУЗКИ ДОКУМЕНТОВ

- [ ] PostgreSQL запущен и доступен
- [ ] Файл `backend/.env` существует и содержит все переменные
- [ ] Миграции применены (`alembic stamp head` или `alembic upgrade head`)
- [ ] Бэкенд сервер запущен на http://localhost:8000
- [ ] Фронтенд запущен и доступен
- [ ] В консоли браузера нет ошибок CORS
- [ ] Файл для загрузки имеет расширение `.docx` или `.txt`

## 🚀 БЫСТРЫЙ СТАРТ

1. **Запустить базу данных:**
   ```bash
   docker start legal-diff-db-dev legal-diff-redis-dev
   ```

2. **Проверить/создать .env:**
   ```bash
   cd backend
   python create_env_file.py
   ```

3. **Запустить бэкенд:**
   ```bash
   cd backend
   .\venv\Scripts\python.exe -m uvicorn app.app:app --reload --host 0.0.0.0 --port 8000
   ```

4. **Запустить фронтенд:**
   ```bash
   cd frontend
   npm run dev
   ```

5. **Проверить:**
   - Бэкенд: http://localhost:8000/docs
   - Фронтенд: http://localhost:3000 (или другой порт)

