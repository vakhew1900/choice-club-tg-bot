from collections.abc import AsyncIterator
from urllib.parse import unquote
from uuid import UUID
from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import TelegramUserData, verify_telegram_init_data
from app.config import Settings
from app.constants import (
    AppEnv,
    ErrorCode,
    HEADER_DEV_FIRST_NAME,
    HEADER_DEV_USER_ID,
    HEADER_DEV_USERNAME,
    HEADER_TELEGRAM_INIT_DATA,
    RoomRole,
)
from app.errors import AppError
from app.logging import get_logger
from app.models import RoomMember, User
from app.rate_limit import SlidingWindowRateLimiter
from app.repositories import rooms as room_repo
from app.repositories import users as user_repo

logger = get_logger(__name__)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_rate_limiter(request: Request) -> SlidingWindowRateLimiter:
    return request.app.state.rate_limiter


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    session_maker = request.app.state.session_maker
    async with session_maker() as session:
        yield session


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    x_telegram_init_data: str | None = Header(default=None, alias=HEADER_TELEGRAM_INIT_DATA),
    x_dev_user_id: str | None = Header(default=None, alias=HEADER_DEV_USER_ID),
    x_dev_username: str | None = Header(default=None, alias=HEADER_DEV_USERNAME),
    x_dev_first_name: str | None = Header(default=None, alias=HEADER_DEV_FIRST_NAME),
) -> User:
    user_data: TelegramUserData | None = None

    if x_telegram_init_data:
        user_data = verify_telegram_init_data(x_telegram_init_data, settings.bot_token)
    elif settings.env == AppEnv.DEV and settings.dev_auth_bypass and x_dev_user_id:
        try:
            dev_id = int(x_dev_user_id)
        except ValueError as exc:
            raise AppError(401, ErrorCode.UNAUTHORIZED, "Invalid X-Dev-User-Id header.") from exc
        user_data = TelegramUserData(
            telegram_id=dev_id,
            username=unquote(x_dev_username) if x_dev_username else f"dev_{dev_id}",
            first_name=unquote(x_dev_first_name) if x_dev_first_name else f"Dev User {dev_id}",
            last_name=None,
        )
    else:
        raise AppError(401, ErrorCode.UNAUTHORIZED, "Authentication required.")

    user = await user_repo.upsert_user(
        db,
        telegram_id=user_data.telegram_id,
        username=user_data.username,
        first_name=user_data.first_name,
        last_name=user_data.last_name,
    )
    await db.commit()
    return user


def enforce_rate_limit(
    current_user: User = Depends(get_current_user),
    limiter: SlidingWindowRateLimiter = Depends(get_rate_limiter),
) -> None:
    try:
        limiter.check(current_user.id)
    except AppError:
        logger.warning("rate_limit_exceeded", user_id=str(current_user.id))
        raise


async def require_room_member(
    room_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RoomMember:
    member = await room_repo.get_member(db, room_id=room_id, user_id=current_user.id)
    if member is None:
        raise AppError(403, ErrorCode.FORBIDDEN, "You are not a member of this room.")
    return member


async def require_room_admin(
    member: RoomMember = Depends(require_room_member),
) -> RoomMember:
    if member.role != RoomRole.ADMIN:
        raise AppError(403, ErrorCode.FORBIDDEN, "Admin role is required for this action.")
    return member
