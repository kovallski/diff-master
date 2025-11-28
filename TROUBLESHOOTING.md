# Решение проблем при запуске проекта

## Проблема: "Не удается открыть страницу"

### Шаг 1: Проверьте, что серверы запущены

**Проверка Frontend:**
```powershell
# В терминале где запущен frontend должно быть:
# VITE v5.x.x  ready in xxx ms
# ➜  Local:   http://localhost:3000/
```

**Проверка Backend:**
```powershell
# В терминале где запущен backend должно быть:
# INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Проверка Docker:**
```powershell
docker ps
# Должны быть запущены: legal-diff-db-dev и legal-diff-redis-dev
```

### Шаг 2: Проверьте правильный URL

- **Frontend:** http://localhost:3000 (не 5173!)
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

### Шаг 3: Проверьте, не занят ли порт

```powershell
# Проверка порта 3000
netstat -ano | findstr :3000

# Проверка порта 8000
netstat -ano | findstr :8000
```

Если порт занят, либо остановите процесс, либо измените порт в конфигурации.

### Шаг 4: Проверьте ошибки в терминалах

**Frontend терминал:**
- Должна быть строка: `Local: http://localhost:3000/`
- Если есть ошибки - исправьте их

**Backend терминал:**
- Должна быть строка: `Uvicorn running on http://0.0.0.0:8000`
- Если есть ошибки подключения к БД - проверьте Docker

### Шаг 5: Перезапустите серверы

1. Остановите все серверы (Ctrl+C)
2. Запустите заново в правильном порядке:
   - Docker
   - Backend
   - Frontend

## Частые ошибки

### "Cannot GET /"
**Причина:** Frontend не запущен или запущен на другом порту
**Решение:** Проверьте, что `npm run dev` запущен и показывает порт 3000

### "Connection refused" в браузере
**Причина:** Сервер не запущен
**Решение:** Убедитесь, что команды `npm run dev` и `uvicorn` выполняются

### "Module not found" в терминале
**Причина:** Зависимости не установлены
**Решение:**
```powershell
cd frontend
npm install
```

### Backend не подключается к БД
**Причина:** Docker не запущен
**Решение:**
```powershell
docker compose -f docker-compose.dev.yml up -d
```

## Правильный порядок запуска

1. **Docker:**
   ```powershell
   docker compose -f docker-compose.dev.yml up -d
   ```

2. **Backend:**
   ```powershell
   cd backend
   venv\Scripts\activate.bat
   alembic upgrade head
   uvicorn app.app:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Frontend:**
   ```powershell
   cd frontend
   npm install  # если еще не установлено
   npm run dev
   ```

4. **Откройте браузер:**
   - http://localhost:3000

