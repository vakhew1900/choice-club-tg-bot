from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
from urllib.parse import quote, urlencode

from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
import pytest

from app.auth import TelegramUserData, verify_telegram_init_data
from app.config import Settings
from app.constants import (
    AppEnv,
    ErrorCode,
    HEADER_DEV_FIRST_NAME,
    HEADER_DEV_USER_ID,
    HEADER_TELEGRAM_INIT_DATA,
    RoomRole,
)
from app.db import Base, create_engine_and_sessionmaker
from app.deps import get_current_user, get_db, get_settings, require_room_admin, require_room_member
from app.errors import AppError, app_error_handler
from app.ids import new_uuid
from app.models import Room, RoomMember, User
from app.rate_limit import SlidingWindowRateLimiter


def build_signed_init_data(
    bot_token: str,
    user: dict[str, object],
    auth_date: int,
) -> str:
    params = {
        "auth_date": str(auth_date),
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
        "user": json.dumps(user, separators=(",", ":")),
    }
    data_check_string = "\n".join(f"{k}={params[k]}" for k in sorted(params))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calculated_hash = hmac.new(
        secret_key,
        data_check_string.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    params["hash"] = calculated_hash
    return urlencode(params)


def test_verify_valid_telegram_init_data() -> None:
    bot_token = "123456:ABCDEF_TEST_TOKEN"
    now = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    init_data = build_signed_init_data(
        bot_token=bot_token,
        user={"id": 424242, "username": "alice", "first_name": "Alice", "last_name": "Smith"},
        auth_date=int(now.timestamp()) - 120,
    )

    parsed = verify_telegram_init_data(init_data, bot_token, now=now)

    assert parsed == TelegramUserData(
        telegram_id=424242,
        username="alice",
        first_name="Alice",
        last_name="Smith",
    )


def test_verify_tampered_init_data_raises_401() -> None:
    bot_token = "123456:ABCDEF_TEST_TOKEN"
    now = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    init_data = build_signed_init_data(
        bot_token=bot_token,
        user={"id": 424242, "first_name": "Alice"},
        auth_date=int(now.timestamp()),
    )
    tampered = init_data.replace("Alice", "Mallory")

    with pytest.raises(AppError) as exc_info:
        verify_telegram_init_data(tampered, bot_token, now=now)

    assert exc_info.value.status_code == 401
    assert exc_info.value.code == ErrorCode.INVALID_INIT_DATA


def test_verify_expired_init_data_raises_401() -> None:
    bot_token = "123456:ABCDEF_TEST_TOKEN"
    now = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    expired_auth_date = int((now - timedelta(hours=25)).timestamp())
    init_data = build_signed_init_data(
        bot_token=bot_token,
        user={"id": 424242, "first_name": "Alice"},
        auth_date=expired_auth_date,
    )

    with pytest.raises(AppError) as exc_info:
        verify_telegram_init_data(init_data, bot_token, now=now)

    assert exc_info.value.status_code == 401
    assert exc_info.value.code == ErrorCode.EXPIRED_INIT_DATA


def test_sliding_window_rate_limiter_blocks_31st_request() -> None:
    now = [1000.0]
    limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60, clock=lambda: now[0])
    user_a = new_uuid()
    user_b = new_uuid()

    for _ in range(30):
        limiter.check(user_id=user_a)

    with pytest.raises(AppError) as exc_info:
        limiter.check(user_id=user_a)
    assert exc_info.value.status_code == 429
    assert exc_info.value.code == ErrorCode.RATE_LIMIT_EXCEEDED

    # Different user is unaffected
    limiter.check(user_id=user_b)

    # After 61 seconds window slides and user_a can make requests again
    now[0] += 61.0
    limiter.check(user_id=user_a)


async def test_dev_auth_bypass_works_in_dev_and_fails_in_prod() -> None:
    engine, session_maker = create_engine_and_sessionmaker("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    try:
        async def override_db():
            async with session_maker() as session:
                yield session

        dev_settings = Settings(
            _env_file=None,
            env=AppEnv.DEV,
            dev_auth_bypass=True,
            bot_token="123:TEST",
        )
        prod_settings = Settings(
            _env_file=None,
            env=AppEnv.PROD,
            dev_auth_bypass=False,
            bot_token="123:TEST",
        )

        app = FastAPI()
        app.add_exception_handler(AppError, app_error_handler)
        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_settings] = lambda: dev_settings

        @app.get("/me")
        async def me(user: User = Depends(get_current_user)) -> dict[str, object]:
            return {"telegram_id": user.telegram_id, "first_name": user.first_name}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get(
                "/me",
                headers={
                    HEADER_DEV_USER_ID: "9001",
                    HEADER_DEV_FIRST_NAME: quote("Алиса"),
                },
            )
            assert resp.status_code == 200
            assert resp.json()["telegram_id"] == 9001
            assert resp.json()["first_name"] == "Алиса"

            # Switch to prod settings -> dev header must be rejected with 401
            app.dependency_overrides[get_settings] = lambda: prod_settings
            resp_prod = await client.get("/me", headers={HEADER_DEV_USER_ID: "9001"})
            assert resp_prod.status_code == 401
    finally:
        await engine.dispose()
