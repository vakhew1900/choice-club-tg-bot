import asyncio
from pathlib import Path
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.config import Settings
from app.constants import AppEnv, EventStatus, RoomRole
from app.db import Base, create_engine_and_sessionmaker
from app.models import (
    Event,
    PikucoResult,
    Proposal,
    Room,
    RoomMember,
    ScheduledNotification,
    User,
    Vote,
)


def test_settings_reads_database_url_and_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///./custom.db")
    monkeypatch.setenv("ENV", "dev")
    settings = Settings(_env_file=None)

    assert settings.database_url == "sqlite+aiosqlite:///./custom.db"
    assert settings.max_admin_rooms == 3
    assert settings.max_member_rooms == 10
    assert settings.max_room_members == 50
    assert settings.max_events_per_room == 5
    assert settings.max_proposals_per_user_cap == 10
    assert settings.max_total_proposals_cap == 100
    assert settings.rate_limit_per_minute == 30
    assert settings.notification_poll_seconds == 60
    assert settings.dev_auth_bypass is False


def test_settings_rejects_dev_auth_bypass_in_prod() -> None:
    with pytest.raises(ValueError, match="DEV_AUTH_BYPASS"):
        Settings(_env_file=None, env=AppEnv.PROD, dev_auth_bypass=True)


async def test_all_eight_tables_and_unique_constraints() -> None:
    engine, session_maker = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            table_names = await conn.run_sync(lambda sync_conn: set(inspect(sync_conn).get_table_names()))

        assert table_names == {
            "users",
            "rooms",
            "room_members",
            "events",
            "proposals",
            "votes",
            "pikuco_results",
            "scheduled_notifications",
            "time_availabilities",
            "time_poll_options",
            "time_poll_votes",
        }

        async with session_maker() as session:
            user = User(telegram_id=1001, username="alice", first_name="Alice")
            session.add(user)
            await session.flush()

            room = Room(name="Book Club", invite_token="tok-1", created_by=user.id)
            session.add(room)
            await session.flush()

            session.add(RoomMember(room_id=room.id, user_id=user.id, role=RoomRole.ADMIN))
            await session.flush()

            session.add(RoomMember(room_id=room.id, user_id=user.id, role=RoomRole.MEMBER))
            with pytest.raises(IntegrityError):
                await session.flush()
            await session.rollback()

        async with session_maker() as session:
            user = User(telegram_id=1002, username="bob", first_name="Bob")
            session.add(user)
            await session.flush()

            room = Room(name="Film Club", invite_token="tok-2", created_by=user.id)
            session.add(room)
            await session.flush()

            event = Event(
                room_id=room.id,
                created_by=user.id,
                title="Friday Movie",
                status=EventStatus.COLLECTING,
                max_proposals_per_user=2,
                max_total_proposals=20,
            )
            session.add(event)
            await session.flush()

            p1 = Proposal(event_id=event.id, author_id=user.id, title="Dune")
            p2 = Proposal(event_id=event.id, author_id=user.id, title="Arrival")
            session.add_all([p1, p2])
            await session.flush()

            session.add(Vote(event_id=event.id, user_id=user.id, proposal_id=p1.id))
            await session.flush()
            session.add(Vote(event_id=event.id, user_id=user.id, proposal_id=p2.id))
            with pytest.raises(IntegrityError):
                await session.flush()
            await session.rollback()

        async with session_maker() as session:
            user = User(telegram_id=1003, username="carol", first_name="Carol")
            session.add(user)
            await session.flush()
            room = Room(name="Games", invite_token="tok-3", created_by=user.id)
            session.add(room)
            await session.flush()
            event = Event(
                room_id=room.id,
                created_by=user.id,
                title="Board Game",
                status=EventStatus.SELECTING,
                max_proposals_per_user=2,
                max_total_proposals=20,
            )
            session.add(event)
            await session.flush()
            p1 = Proposal(event_id=event.id, author_id=user.id, title="Root")
            session.add(p1)
            await session.flush()

            session.add(
                PikucoResult(
                    event_id=event.id,
                    user_id=user.id,
                    winner_proposal_id=p1.id,
                    scores_json={str(p1.id): 1},
                )
            )
            await session.flush()
            session.add(
                PikucoResult(
                    event_id=event.id,
                    user_id=user.id,
                    winner_proposal_id=p1.id,
                    scores_json={str(p1.id): 2},
                )
            )
            with pytest.raises(IntegrityError):
                await session.flush()
            await session.rollback()
    finally:
        await engine.dispose()


async def test_alembic_initial_migration_applies_cleanly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "alembic_test.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    await asyncio.to_thread(command.upgrade, alembic_cfg, "head")

    engine, _ = create_engine_and_sessionmaker(db_url)
    try:
        async with engine.begin() as conn:
            table_names = await conn.run_sync(lambda sync_conn: set(inspect(sync_conn).get_table_names()))
        assert {
            "users",
            "rooms",
            "room_members",
            "events",
            "proposals",
            "votes",
            "pikuco_results",
            "scheduled_notifications",
            "time_availabilities",
            "time_poll_options",
            "time_poll_votes",
            "alembic_version",
        }.issubset(table_names)
    finally:
        await engine.dispose()
