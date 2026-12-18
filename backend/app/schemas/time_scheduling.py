from datetime import date, datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

from app.constants import (
    MAX_RESCHEDULE_MESSAGE_LEN,
    MAX_START_REMINDER_MINUTES,
    MAX_TIMEZONE_LEN,
    TimeSelectionStatus,
)


class TimeConfigRequest(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    start_reminder_minutes: int | None = Field(
        default=None,
        ge=0,
        le=MAX_START_REMINDER_MINUTES,
    )
    notify: bool = True


class TimeAvailabilityCreateRequest(BaseModel):
    start_at: datetime
    end_at: datetime


class TimeModeRequest(BaseModel):
    status: TimeSelectionStatus


class TimeVoteRequest(BaseModel):
    option_id: UUID


class EventScheduleRequest(BaseModel):
    scheduled_at: datetime | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=MAX_TIMEZONE_LEN)
    start_reminder_minutes: int | None = Field(
        default=None,
        ge=0,
        le=MAX_START_REMINDER_MINUTES,
    )
    reschedule_message: str | None = Field(default=None, max_length=MAX_RESCHEDULE_MESSAGE_LEN)

    @field_validator("reschedule_message")
    @classmethod
    def strip_reschedule_message(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class TimeAvailabilityResponse(BaseModel):
    id: UUID
    event_id: UUID
    user_id: UUID
    start_at: datetime
    end_at: datetime
    created_at: datetime


class TimeOverlapResponse(BaseModel):
    start_at: datetime
    end_at: datetime
    available_count: int
    available_user_names: list[str]


class TimePollOptionResponse(BaseModel):
    id: UUID
    event_id: UUID
    start_at: datetime
    end_at: datetime
    available_count: int
    vote_count: int
    created_at: datetime
