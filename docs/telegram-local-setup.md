# Запуск Telegram-бота и Mini App на Windows

Инструкция для запуска реального бота и Mini App на локальной машине под Windows. Есть два варианта: через Docker Compose (быстрее и ближе к проду) и напрямую без Docker.

## Зачем нужен HTTPS-туннель (`cloudflared`)

Клиент Telegram открывает Mini App как обычный сайт, поэтому локальный адрес `http://127.0.0.1:8000` для него недоступен. Кроме того, Telegram принимает только HTTPS-ссылки.

Команда `cloudflared tunnel --url http://127.0.0.1:8000` выдаёт временный публичный адрес `https://<random>.trycloudflare.com` без регистрации в Cloudflare и без своего домена.

- Адрес работает, пока открыто окно терминала с процессом `cloudflared`.
- После каждого перезапуска `cloudflared` адрес меняется: нужно обновить `WEBAPP_URL` в `.env`, перезапустить приложение и (если настраивали) обновить ссылку в Menu Button у `@BotFather`.
- Для постоянного адреса без смены URL нужен либо Cloudflare Named Tunnel со своим доменом, либо деплой на VPS (см. [README.md](../README.md)).

## Шаг 1. Создать бота в `@BotFather`

1. Откройте `@BotFather` в Telegram и отправьте `/newbot`.
2. Задайте имя и `username` бота (должен заканчиваться на `bot`).
3. Сохраните выданный токен (`BOT_TOKEN`).

## Шаг 2. Поднять HTTPS-туннель

Установите `cloudflared` (один раз):

```powershell
winget install Cloudflare.cloudflared
```

Запустите туннель в отдельном окне PowerShell и не закрывайте его во время работы бота:

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

Скопируйте из вывода адрес вида `https://<random>.trycloudflare.com`.

## Шаг 3. Запустить приложение

### Вариант A: через Docker Compose (рекомендуется)

`docker-compose.yml` и `Dockerfile` сами собирают фронтенд, поднимают PostgreSQL, применяют миграции Alembic и запускают `uvicorn` с ботом на порту `8000`.

1. Скопируйте `.env.prod.example` в `.env` в корне репозитория и заполните параметры:

```env
ENV=prod
DEV_AUTH_BYPASS=false

POSTGRES_USER=club
POSTGRES_PASSWORD=придумайте_пароль
POSTGRES_DB=club
DATABASE_URL=postgresql+asyncpg://club:придумайте_пароль@postgres:5432/club

BOT_TOKEN=токен_от_BotFather
WEBAPP_URL=https://<random>.trycloudflare.com
PORT=8000
```

2. Запустите сервисы из корня репозитория:

```powershell
docker compose up -d --build
```

После перезапуска `cloudflared` обновите `WEBAPP_URL` в `.env` и перезапустите контейнер без пересборки:

```powershell
docker compose up -d
```

Остановить сервисы:

```powershell
docker compose down
```

### Вариант B: напрямую без Docker (SQLite)

1. Скопируйте `.env.example` в `backend\.env` и заполните параметры:

```env
ENV=prod
DEV_AUTH_BYPASS=false
DATABASE_URL=sqlite+aiosqlite:///./dev.db
BOT_TOKEN=токен_от_BotFather
WEBAPP_URL=https://<random>.trycloudflare.com
PORT=8000
```

> Если параллельно нужен вход из обычного браузера с переключением тестовых пользователей, укажите `ENV=dev` и `DEV_AUTH_BYPASS=true`. При `ENV=prod` включение `DEV_AUTH_BYPASS=true` заблокировано валидацией конфигурации.

2. Соберите фронтенд (нужно сделать один раз и повторять после правок в `frontend\`):

```powershell
cd frontend
npm.cmd install
npm.cmd run build
```

3. Если виртуальное окружение `backend\.venv` ещё не создано, создайте его и установите зависимости:

```powershell
cd ..\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -e ".[dev]"
```

4. Примените миграции и запустите сервер:

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

После перезапуска `cloudflared` обновите `WEBAPP_URL` в `backend\.env` и перезапустите `uvicorn`.

## Шаг 4. Кнопка Menu Button в `@BotFather` (опционально)

Menu Button это постоянная кнопка слева от поля ввода в чате с ботом. Если привязать к ней `WEBAPP_URL`, Mini App можно открывать в один тап без отправки `/start`.

Настройка в `@BotFather`: `/mybots` -> выбрать бота -> `Bot Settings` -> `Menu Button` -> `Configure menu button` -> указать `WEBAPP_URL` и текст кнопки (например, `Открыть клуб`).

Шаг опциональный: бот сам присылает кнопку для открытия Mini App в ответ на `/start` и по инвайт-ссылкам. Пока используется временный `trycloudflare.com`, Menu Button можно не настраивать, чтобы не обновлять ссылку ещё и в `@BotFather`.

## Проверка работы

- Откройте бота в Telegram, отправьте `/start` и нажмите кнопку запуска Mini App.
- Инвайт-ссылка в комнату имеет формат: `https://t.me/<username_бота>?start=room_<invite_token>`.
