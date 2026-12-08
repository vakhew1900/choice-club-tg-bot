from collections.abc import AsyncIterator
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db import Base, create_engine_and_sessionmaker


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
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
        rate_limit_per_minute=30,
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
