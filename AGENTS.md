# AGENTS.md

## Проект
- Название в Obsidian: `choice-book-club-tg-bot`
- Путь к задаче 001: `projects/choice-book-club-tg-bot/001 MVP бота и Mini App/`
- Kanban-доска в Obsidian: `projects/choice-book-club-tg-bot/kanban.md`

## Архитектурные правила
- **Backend:** строгие слои сверху вниз `routers (HTTP / bot handlers) -> services -> repositories -> models`. Роутеры и хендлеры не делают прямых запросов к БД; репозитории не содержат бизнес-правил и не импортируют сервисы.
- **Константы (Python):** доменные статусы, роли, коды ошибок и лимиты выносятся в `StrEnum` и `Final` в `backend/app/constants.py` и `backend/app/config.py`.
- **Frontend:** строгие слои `pages / components -> hooks -> api -> transport`. Компоненты не вызывают `fetch` напрямую. Чистая логика в `src/lib/` не импортирует React.
- **TypeScript:** запрещены `any` и TS `enum`; используй `as const` объекты с выводом union-типов и сгенерированные OpenAPI-типы (`src/api/schema.d.ts`).
- **UI и иконки:** переиспользуемые примитивы в `src/components/ui/`, SVG-иконки в `src/components/icons/` (с `size?: 'sm' | 'md' | 'lg'`), без голых текстовых символов (`×`, `+`, `→`) в кнопках-действиях и без инлайн-`<svg>` в обычных компонентах.
- **БД:** только переносимые типы SQLAlchemy 2 (`Uuid`, `Integer`, `BigInteger`, `String`, `Text`, `DateTime`, `JSON`), подключение только через `DATABASE_URL` в `.env`. Первичные ключи таблиц — UUIDv7 через `app.ids.new_uuid`; для Telegram `callback_data`/deep-link использовать `app.ids.uuid_to_short` / `short_to_uuid` (22 символа base64url).

## Коммиты и ветки
- Основная ветка: `main`.
- Формат коммитов: Conventional Commits с кодом задачи в scope, например `feat(BACK-001): ...`, `feat(FRONT-001): ...`, `chore(DEVOPS-001): ...`.

## Локальное окружение (Windows)
- Python 3.14: `C:\Users\Tommy\AppData\Local\Python\bin\python.exe` -> виртуальное окружение в `backend\.venv`.
- npm запускать через `npm.cmd`.
