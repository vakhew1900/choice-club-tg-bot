import asyncio
from dataclasses import dataclass
from aiogram import Bot, Dispatcher
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.bot.handlers import build_bot_router
from app.config import Settings
from app.logging import get_logger
from app.services.notifications import process_due_notifications

logger = get_logger(__name__)


class AiogramSender:
    def __init__(self, bot: Bot) -> None:
        self._bot = bot

    async def send_message(self, telegram_id: int, text: str) -> None:
        await self._bot.send_message(chat_id=telegram_id, text=text)


@dataclass
class BotRuntime:
    bot: Bot
    dispatcher: Dispatcher
    polling_task: asyncio.Task[None]
    worker_task: asyncio.Task[None]


async def run_notification_worker(
    session_maker: async_sessionmaker[AsyncSession],
    bot: Bot,
    poll_seconds: int,
) -> None:
    sender = AiogramSender(bot)
    while True:
        try:
            async with session_maker() as db:
                await process_due_notifications(db, sender)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("notification_worker_error", error=str(exc))
        await asyncio.sleep(poll_seconds)


async def start_bot_and_worker(
    session_maker: async_sessionmaker[AsyncSession],
    settings: Settings,
) -> BotRuntime | None:
    if not settings.bot_token:
        logger.info("bot_disabled_no_token")
        return None

    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    dispatcher.include_router(build_bot_router(session_maker, settings))

    polling_task = asyncio.create_task(
        dispatcher.start_polling(bot, handle_signals=False),
        name="aiogram-polling",
    )
    worker_task = asyncio.create_task(
        run_notification_worker(session_maker, bot, settings.notification_poll_seconds),
        name="notification-worker",
    )
    logger.info("bot_and_worker_started", poll_seconds=settings.notification_poll_seconds)
    return BotRuntime(
        bot=bot,
        dispatcher=dispatcher,
        polling_task=polling_task,
        worker_task=worker_task,
    )


async def stop_bot_and_worker(runtime: BotRuntime | None) -> None:
    if runtime is None:
        return
    runtime.worker_task.cancel()
    runtime.polling_task.cancel()
    for task in (runtime.worker_task, runtime.polling_task):
        try:
            await task
        except asyncio.CancelledError:
            pass
    await runtime.bot.session.close()
    logger.info("bot_and_worker_stopped")
