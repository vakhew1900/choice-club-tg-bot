from typing import Final
from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.filters.command import CommandObject
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.errors import AppError
from app.logging import get_logger
from app.repositories import users as user_repo
from app.services import rooms as room_service

logger = get_logger(__name__)

_ROOM_DEEP_LINK_PREFIX: Final[str] = "room_"


def _build_webapp_keyboard(webapp_url: str) -> InlineKeyboardMarkup | None:
    if not webapp_url.startswith("https://"):
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Открыть Mini App",
                    web_app=WebAppInfo(url=webapp_url),
                )
            ]
        ]
    )


def build_bot_router(
    session_maker: async_sessionmaker[AsyncSession],
    settings: Settings,
) -> Router:
    router = Router(name="club_bot")

    @router.message(CommandStart())
    async def handle_start(message: Message, command: CommandObject) -> None:
        tg_user = message.from_user
        if tg_user is None:
            return

        async with session_maker() as db:
            user = await user_repo.upsert_user(
                db,
                telegram_id=tg_user.id,
                username=tg_user.username,
                first_name=tg_user.first_name or "",
                last_name=tg_user.last_name,
            )
            await db.commit()

            args = (command.args or "").strip()
            keyboard = _build_webapp_keyboard(settings.webapp_url)

            if args.startswith(_ROOM_DEEP_LINK_PREFIX):
                token = args.removeprefix(_ROOM_DEEP_LINK_PREFIX)
                try:
                    room = await room_service.join_room_by_token(db, user, token, settings)
                except AppError as exc:
                    logger.warning(
                        "bot_invite_join_failed",
                        telegram_id=tg_user.id,
                        code=exc.code,
                    )
                    await message.answer(
                        f"Не удалось войти в комнату: {exc.message}",
                        reply_markup=keyboard,
                    )
                    return

                await message.answer(
                    f"Вы вступили в комнату «{room.name}»! Откройте Mini App, чтобы смотреть мероприятия и участвовать в выборе.",
                    reply_markup=keyboard,
                )
                return

        await message.answer(
            "Добро пожаловать в клуб! Откройте Mini App, чтобы создать комнату или посмотреть свои встречи.",
            reply_markup=keyboard,
        )

    return router
