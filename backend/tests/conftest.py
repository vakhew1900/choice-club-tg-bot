from collections.abc import AsyncIterator
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.constants import HEADER_DEV_FIRST_NAME, HEADER_DEV_USER_ID, HEADER_DEV_USERNAME
from app.db import Base, create_engine_and_sessionmaker
from app.main import create_app


def dev_headers(telegram_id: int, first_name: str | None = None, username: str | None = None) -> dict[str, str]:
    return {
        HEADER_DEV_USER_ID: str(telegram_id),
        HEADER_DEV_FIRST_NAME: first_name or f"User{telegram_id}",
        HEADER_DEV_USERNAME: username or f"user_{telegram_id}",
    }


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        _env_file=None,
        env="dev",
        dev_auth_bypass=True,
        database_url="sqlite+aiosqlite:///:memory:",
        bot_token="123456:TEST_TOKEN",
        webapp_url="https://example.test",
        max_admin_rooms=3,
        max_member_rooms=10,
        max_room_members=50,
        max_events_per_room=5,
        max_proposals_per_user_cap=10,
        max_total_proposals_cap=100,
        rate_limit_per_minute=100,
        notification_poll_seconds=60,
    )


@pytest.fixture
async def db_session(test_settings: Settings) -> AsyncIterator[AsyncSession]:
    engine, session_maker = create_engine_and_sessionmaker(test_settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        async with session_maker() as session:
            yield session
    finally:
        await engine.dispose()


@pytest.fixture
async def app_with_client(test_settings: Settings) -> AsyncIterator[tuple[object, AsyncClient]]:
    app = create_app(settings=test_settings, start_background_tasks=False)
    engine = app.state.engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield app, client
    finally:
        await engine.dispose()
