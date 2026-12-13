# Choice Book Club (Telegram Bot + Mini App)

Telegram-бот и Mini App для книжного клуба, киноклуба и других совместных встреч. Участники заходят в комнаты по ссылке-приглашению, предлагают варианты на мероприятия и выбирают победителя голосованием, турниром Pikuco или колесом фортуны (на получение и на выбывание). Администратор также может задать итоговое решение напрямую.

## Стек

- **Backend и бот:** Python 3.12+, FastAPI, aiogram 3, SQLAlchemy 2 (async), Alembic, structlog.
- **База данных:** настраивается через `DATABASE_URL` в `.env`. Локально работает SQLite (`sqlite+aiosqlite:///./dev.db`), в Docker Compose используется PostgreSQL (`postgresql+asyncpg://...`).
- **Frontend (Mini App):** React 19, TypeScript, Vite, Tailwind CSS, `openapi-typescript` + `openapi-fetch`.

## Быстрый тестовый запуск в браузере (без Telegram и Docker)

Подходит, чтобы быстро покликать интерфейс на локальной SQLite с панелью переключения тестовых пользователей (**Алиса**, **Боб**, **Катя**).

1. Скопируйте `.env.example` в `backend\.env` (в нём уже стоят `ENV=dev`, `DEV_AUTH_BYPASS=true` и `DATABASE_URL=sqlite+aiosqlite:///./dev.db`).
2. Один раз соберите фронтенд (в Windows PowerShell запускайте `npm.cmd`):
   ```powershell
   cd frontend
   npm.cmd install
   npm.cmd run build
   ```
3. Примените миграции и поднимите сервер:
   ```powershell
   cd ..\backend
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
4. Откройте в браузере **`http://localhost:8000`**.

> Если нужен hot-reload фронтенда при правках интерфейса, запустите в отдельном терминале `npm.cmd run dev` в папке `frontend` и откройте `http://localhost:5173` (запросы `/api/*` проксируются на `localhost:8000`).

### Первичная установка виртуального окружения (если `backend\.venv` ещё не создан)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
```

## Генерация OpenAPI-клиента

При изменении API на бэкенде обновите схему и сгенерированные типы:

```powershell
backend\.venv\Scripts\python.exe backend\scripts\export_openapi.py
cd frontend
npm run generate:api
```

## Тесты и сборка

```powershell
# Backend
backend\.venv\Scripts\pytest.exe backend/tests -v

# Frontend
cd frontend
npm run test
npm run typecheck
npm run build
```

После `npm run build` FastAPI автоматически отдаёт собранную статику Mini App из `frontend/dist` по адресу `http://localhost:8000`.

## Проверка в Telegram локально (туннель)

Telegram требует HTTPS для Mini App. Запустите локальный сервер на порту `8000` и откройте туннель:

```bash
cloudflared tunnel --url http://localhost:8000
# или
ngrok http 8000
```

Укажите полученный `https://...` адрес в `WEBAPP_URL` в `.env` и в настройках бота через `@BotFather`.

Подробная пошаговая инструкция для Windows (через Docker Compose и без Docker, включая настройку `@BotFather`, Menu Button и перезапуск туннеля): [docs/telegram-local-setup.md](docs/telegram-local-setup.md).

## Деплой на VPS (Docker Compose)

1. Скопируйте `.env.prod.example` в `.env` на сервере и заполните `BOT_TOKEN`, `DOMAIN`, `WEBAPP_URL` и пароль PostgreSQL (`POSTGRES_PASSWORD` + `DATABASE_URL`).
2. Запустите сервисы (включая встроенный Caddy для автоматического HTTPS):
   ```bash
   docker compose up -d --build
   ```
3. Проверьте доступность:
   ```bash
   curl https://club.example.com/api/health
   ```
