from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

from app.constants import (
    DEFAULT_EVENT_PROPOSALS_PER_USER,
    DEFAULT_EVENT_TOTAL_PROPOSALS,
    DEFAULT_MAX_PROPOSALS_PER_USER_CAP,
    DEFAULT_MAX_TOTAL_PROPOSALS_CAP,
    DEFAULT_TIMEZONE,
    EventStatus,
    MAX_EVENT_DESCRIPTION_LEN,
    MAX_EVENT_TITLE_LEN,
    MAX_PROPOSAL_COMMENT_LEN,
    MAX_PROPOSAL_TITLE_LEN,
    MAX_TIMEZONE_LEN,
    RoomRole,
    SelectionMode,
)


class EventCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=MAX_EVENT_TITLE_LEN)
    description: str | None = Field(default=None, max_length=MAX_EVENT_DESCRIPTION_LEN)
    scheduled_at: datetime | None = None
    timezone: str = Field(default=DEFAULT_TIMEZONE, min_length=1, max_length=MAX_TIMEZONE_LEN)
    max_proposals_per_user: int = Field(
        default=DEFAULT_EVENT_PROPOSALS_PER_USER,
        ge=1,
        le=DEFAULT_MAX_PROPOSALS_PER_USER_CAP,
    )
    max_total_proposals: int = Field(
        default=DEFAULT_EVENT_TOTAL_PROPOSALS,
        ge=2,
        le=DEFAULT_MAX_TOTAL_PROPOSALS_CAP,
    )
    direct_winner_title: str | None = Field(default=None, max_length=MAX_PROPOSAL_TITLE_LEN)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Event title cannot be empty.")
        return cleaned

    @field_validator("description", "direct_winner_title")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class EventUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=MAX_EVENT_TITLE_LEN)
    description: str | None = Field(default=None, max_length=MAX_EVENT_DESCRIPTION_LEN)
    scheduled_at: datetime | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=MAX_TIMEZONE_LEN)
    max_proposals_per_user: int | None = Field(
        default=None,
        ge=1,
        le=DEFAULT_MAX_PROPOSALS_PER_USER_CAP,
    )
    max_total_proposals: int | None = Field(
        default=None,
        ge=2,
        le=DEFAULT_MAX_TOTAL_PROPOSALS_CAP,
    )

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Event title cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProposalCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=MAX_PROPOSAL_TITLE_LEN)
    comment: str | None = Field(default=None, max_length=MAX_PROPOSAL_COMMENT_LEN)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Proposal title cannot be empty.")
        return cleaned

    @field_validator("comment")
    @classmethod
    def strip_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProposalResponse(BaseModel):
    id: UUID
    event_id: UUID
    author_id: UUID
    author_name: str
    title: str
    comment: str | None
    vote_count: int
    created_at: datetime


class ParticipantStatusResponse(BaseModel):
    user_id: UUID
    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None
    role: RoomRole
    has_voted: bool
    has_completed_pikuco: bool


class PikucoLeaderboardEntry(BaseModel):
    proposal_id: UUID
    title: str
    total_wins: int
    first_places: int


class EventSummaryResponse(BaseModel):
    id: UUID
    room_id: UUID
    title: str
    description: str | None
    scheduled_at: datetime | None
    timezone: str
    status: EventStatus
    selection_mode: SelectionMode | None
    proposal_count: int
    winner_proposal_id: UUID | None
    winner_title: str | None
    created_at: datetime


class EventDetailResponse(BaseModel):
    id: UUID
    room_id: UUID
    my_role: RoomRole
    title: str
    description: str | None
    scheduled_at: datetime | None
    timezone: str
    status: EventStatus
    selection_mode: SelectionMode | None
    max_proposals_per_user: int
    max_total_proposals: int
    winner_proposal_id: UUID | None
    winner_title: str | None
    created_at: datetime
    proposals: list[ProposalResponse]
    participants: list[ParticipantStatusResponse]
    my_vote_proposal_id: UUID | None
    my_pikuco_submitted: bool
    pikuco_leaderboard: list[PikucoLeaderboardEntry]
