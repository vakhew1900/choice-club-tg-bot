from datetime import datetime, timezone
from enum import StrEnum
from typing import Final


class AppEnv(StrEnum):
    DEV = "dev"
    PROD = "prod"


class RoomRole(StrEnum):
    ADMIN = "admin"
    MEMBER = "member"


class EventStatus(StrEnum):
    COLLECTING = "collecting"
    SELECTING = "selecting"
    DECIDED = "decided"


class SelectionMode(StrEnum):
    VOTING = "voting"
    PIKUCO = "pikuco"
    WHEEL = "wheel"


class TimeSelectionStatus(StrEnum):
    COLLECTING = "collecting"
    VOTING = "voting"


class NotificationKind(StrEnum):
    TIME_SET = "time_set"
    TIME_CHANGED = "time_changed"
    TIME_REMOVED = "time_removed"
    REMINDER_3D = "reminder_3d"
    REMINDER_1D = "reminder_1d"
    REMINDER_START = "reminder_start"
    TIME_COLLECTION_STARTED = "time_collection_started"
    TIME_VOTING_STARTED = "time_voting_started"
    SELECTION_STARTED = "selection_started"
    WINNER_DECIDED = "winner_decided"
    WINNER_CHANGED = "winner_changed"
    SELECTION_REOPENED = "selection_reopened"


class ErrorCode(StrEnum):
    UNAUTHORIZED = "unauthorized"
    INVALID_INIT_DATA = "invalid_init_data"
    EXPIRED_INIT_DATA = "expired_init_data"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    ADMIN_ROOM_LIMIT_REACHED = "admin_room_limit_reached"
    MEMBER_ROOM_LIMIT_REACHED = "member_room_limit_reached"
    ROOM_MEMBER_LIMIT_REACHED = "room_member_limit_reached"
    EVENT_LIMIT_REACHED = "event_limit_reached"
    PROPOSAL_USER_LIMIT_REACHED = "proposal_user_limit_reached"
    PROPOSAL_TOTAL_LIMIT_REACHED = "proposal_total_limit_reached"
    LAST_ADMIN_CANNOT_LEAVE = "last_admin_cannot_leave"
    NOT_ENOUGH_PROPOSALS = "not_enough_proposals"
    INVALID_EVENT_STATE = "invalid_event_state"
    EVENT_ALREADY_DECIDED = "event_already_decided"
    INVALID_PROPOSAL = "invalid_proposal"
    INVALID_TIMEZONE = "invalid_timezone"
    INVALID_SELECTION_MODE = "invalid_selection_mode"
    INVALID_TIME_RANGE = "invalid_time_range"
    INVALID_TIME_STEP = "invalid_time_step"
    TIME_WINDOW_LIMIT_REACHED = "time_window_limit_reached"
    TIME_WINDOW_OUT_OF_PERIOD = "time_window_out_of_period"
    NO_TIME_OVERLAPS = "no_time_overlaps"
    INVALID_TIME_POLL_OPTION = "invalid_time_poll_option"


# Field length limits
MAX_ROOM_NAME_LEN: Final[int] = 80
MAX_EVENT_TITLE_LEN: Final[int] = 100
MAX_EVENT_DESCRIPTION_LEN: Final[int] = 300
MAX_PROPOSAL_TITLE_LEN: Final[int] = 120
MAX_PROPOSAL_COMMENT_LEN: Final[int] = 300
MAX_TIMEZONE_LEN: Final[int] = 64
MAX_RESCHEDULE_MESSAGE_LEN: Final[int] = 300

# Time scheduling limits
TIME_SLOT_STEP_MINUTES: Final[int] = 30
DEFAULT_START_REMINDER_MINUTES: Final[int] = 15
MAX_START_REMINDER_MINUTES: Final[int] = 1440
MAX_TIME_WINDOWS_PER_USER: Final[int] = 30
MAX_TIME_WINDOW_SPAN_HOURS: Final[int] = 24
MAX_TIME_PERIOD_DAYS: Final[int] = 60
MAX_TIME_OVERLAP_RESULTS: Final[int] = 12

# Default server limits
DEFAULT_MAX_ADMIN_ROOMS: Final[int] = 3
DEFAULT_MAX_MEMBER_ROOMS: Final[int] = 10
DEFAULT_MAX_ROOM_MEMBERS: Final[int] = 50
DEFAULT_MAX_EVENTS_PER_ROOM: Final[int] = 5
DEFAULT_MAX_PROPOSALS_PER_USER_CAP: Final[int] = 10
DEFAULT_MAX_TOTAL_PROPOSALS_CAP: Final[int] = 100
DEFAULT_EVENT_PROPOSALS_PER_USER: Final[int] = 2
DEFAULT_EVENT_TOTAL_PROPOSALS: Final[int] = 20
DEFAULT_RATE_LIMIT_PER_MINUTE: Final[int] = 30
DEFAULT_RATE_LIMIT_WINDOW_SECONDS: Final[int] = 60
DEFAULT_NOTIFICATION_POLL_SECONDS: Final[int] = 60
MIN_PROPOSALS_FOR_SELECTION: Final[int] = 2

# Auth and header names
INIT_DATA_MAX_AGE_SECONDS: Final[int] = 86400
HEADER_TELEGRAM_INIT_DATA: Final[str] = "X-Telegram-Init-Data"
HEADER_DEV_USER_ID: Final[str] = "X-Dev-User-Id"
HEADER_DEV_USERNAME: Final[str] = "X-Dev-Username"
HEADER_DEV_FIRST_NAME: Final[str] = "X-Dev-First-Name"

# Notification lead times (hours)
REMINDER_3D_HOURS: Final[int] = 72
REMINDER_1D_HOURS: Final[int] = 24
DEFAULT_TIMEZONE: Final[str] = "UTC"


def utcnow() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes (e.g., from SQLite) to UTC-aware datetimes."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
