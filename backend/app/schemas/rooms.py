from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

from app.constants import MAX_ROOM_NAME_LEN, RoomRole


class MeResponse(BaseModel):
    id: UUID
    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None


class RoomCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_ROOM_NAME_LEN)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Room name cannot be empty.")
        return cleaned


class RoomUpdateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_ROOM_NAME_LEN)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Room name cannot be empty.")
        return cleaned


class MemberRoleUpdateRequest(BaseModel):
    role: RoomRole


class RoomMemberResponse(BaseModel):
    user_id: UUID
    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None
    role: RoomRole
    joined_at: datetime


class RoomSummaryResponse(BaseModel):
    id: UUID
    name: str
    my_role: RoomRole
    member_count: int
    event_count: int
    created_at: datetime


class RoomsListResponse(BaseModel):
    rooms: list[RoomSummaryResponse]
    admin_rooms_count: int
    max_admin_rooms: int
    member_rooms_count: int
    max_member_rooms: int


class RoomDetailResponse(BaseModel):
    id: UUID
    name: str
    my_role: RoomRole
    invite_token: str | None
    member_count: int
    event_count: int
    max_members: int
    max_events: int
    members: list[RoomMemberResponse]
    created_at: datetime


class InviteTokenResponse(BaseModel):
    invite_token: str
