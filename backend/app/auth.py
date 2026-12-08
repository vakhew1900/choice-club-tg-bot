from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
from typing import Final
from urllib.parse import parse_qsl

from app.constants import ErrorCode, INIT_DATA_MAX_AGE_SECONDS
from app.errors import AppError

_WEB_APP_DATA_KEY: Final[bytes] = b"WebAppData"


@dataclass(frozen=True)
class TelegramUserData:
    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None


def verify_telegram_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int = INIT_DATA_MAX_AGE_SECONDS,
    now: datetime | None = None,
) -> TelegramUserData:
    """Validate Telegram WebApp initData HMAC-SHA256 signature and freshness."""
    if not init_data or not bot_token:
        raise AppError(401, ErrorCode.INVALID_INIT_DATA, "Missing Telegram initData or bot token.")

    parsed_pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed_pairs.pop("hash", None)
    if not received_hash:
        raise AppError(401, ErrorCode.INVALID_INIT_DATA, "Missing hash in Telegram initData.")

    data_check_string = "\n".join(f"{key}={parsed_pairs[key]}" for key in sorted(parsed_pairs))
    secret_key = hmac.new(_WEB_APP_DATA_KEY, bot_token.encode("utf-8"), hashlib.sha256).digest()
    expected_hash = hmac.new(
        secret_key,
        data_check_string.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        raise AppError(401, ErrorCode.INVALID_INIT_DATA, "Invalid Telegram initData signature.")

    auth_date_raw = parsed_pairs.get("auth_date")
    if not auth_date_raw:
        raise AppError(401, ErrorCode.INVALID_INIT_DATA, "Missing auth_date in Telegram initData.")

    try:
        auth_timestamp = int(auth_date_raw)
    except ValueError as exc:
        raise AppError(401, ErrorCode.INVALID_INIT_DATA, "Invalid auth_date format.") from exc

    current_ts = int((now or datetime.now(timezone.utc)).timestamp())
    if current_ts - auth_timestamp > max_age_seconds:
        raise AppError(401, ErrorCode.EXPIRED_INIT_DATA, "Telegram initData has expired.")

    user_raw = parsed_pairs.get("user")
    if not user_raw:
        raise AppError(401, ErrorCode.INVALID_INIT_DATA, "Missing user payload in Telegram initData.")

    try:
        user_obj = json.loads(user_raw)
        telegram_id = int(user_obj["id"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise AppError(401, ErrorCode.INVALID_INIT_DATA, "Invalid user payload in Telegram initData.") from exc

    return TelegramUserData(
        telegram_id=telegram_id,
        username=user_obj.get("username"),
        first_name=str(user_obj.get("first_name", "")),
        last_name=user_obj.get("last_name"),
    )
