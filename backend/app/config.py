from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.constants import (
    AppEnv,
    DEFAULT_MAX_ADMIN_ROOMS,
    DEFAULT_MAX_EVENTS_PER_ROOM,
    DEFAULT_MAX_MEMBER_ROOMS,
    DEFAULT_MAX_PROPOSALS_PER_USER_CAP,
    DEFAULT_MAX_ROOM_MEMBERS,
    DEFAULT_MAX_TOTAL_PROPOSALS_CAP,
    DEFAULT_NOTIFICATION_POLL_SECONDS,
    DEFAULT_RATE_LIMIT_PER_MINUTE,
)


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: AppEnv = AppEnv.DEV
    dev_auth_bypass: bool = False
    database_url: str = "sqlite+aiosqlite:///./dev.db"
    bot_token: str = ""
    webapp_url: str = "http://localhost:8000"
    port: int = 8000

    max_admin_rooms: int = DEFAULT_MAX_ADMIN_ROOMS
    max_member_rooms: int = DEFAULT_MAX_MEMBER_ROOMS
    max_room_members: int = DEFAULT_MAX_ROOM_MEMBERS
    max_events_per_room: int = DEFAULT_MAX_EVENTS_PER_ROOM
    max_proposals_per_user_cap: int = DEFAULT_MAX_PROPOSALS_PER_USER_CAP
    max_total_proposals_cap: int = DEFAULT_MAX_TOTAL_PROPOSALS_CAP
    rate_limit_per_minute: int = DEFAULT_RATE_LIMIT_PER_MINUTE
    notification_poll_seconds: int = DEFAULT_NOTIFICATION_POLL_SECONDS

    @model_validator(mode="after")
    def validate_dev_bypass_only_in_dev(self) -> "Settings":
        """Reject DEV_AUTH_BYPASS outside the dev environment."""
        if self.dev_auth_bypass and self.env != AppEnv.DEV:
            raise ValueError("DEV_AUTH_BYPASS cannot be enabled when ENV is not 'dev'.")
        return self
