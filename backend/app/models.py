from datetime import date, datetime
from typing import Any
from uuid import UUID
from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import (
    DEFAULT_EVENT_PROPOSALS_PER_USER,
    DEFAULT_EVENT_TOTAL_PROPOSALS,
    DEFAULT_START_REMINDER_MINUTES,
    DEFAULT_TIMEZONE,
    EventStatus,
    MAX_EVENT_DESCRIPTION_LEN,
    MAX_EVENT_TITLE_LEN,
    MAX_PROPOSAL_COMMENT_LEN,
    MAX_PROPOSAL_TITLE_LEN,
    MAX_ROOM_NAME_LEN,
    MAX_TIMEZONE_LEN,
    RoomRole,
    TimeSelectionStatus,
    utcnow,
)
from app.db import Base
from app.ids import new_uuid


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    last_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    memberships: Mapped[list["RoomMember"]] = relationship(back_populates="user")


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(MAX_ROOM_NAME_LEN), nullable=False)
    invite_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    created_by: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    members: Mapped[list["RoomMember"]] = relationship(back_populates="room", cascade="all, delete-orphan")
    events: Mapped[list["Event"]] = relationship(back_populates="room", cascade="all, delete-orphan")


class RoomMember(Base):
    __tablename__ = "room_members"
    __table_args__ = (
        UniqueConstraint("room_id", "user_id", name="uq_room_members_room_user"),
        Index("ix_room_members_user_role", "user_id", "role"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    room_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False, default=RoomRole.MEMBER)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    room: Mapped["Room"] = relationship(back_populates="members")
    user: Mapped["User"] = relationship(back_populates="memberships")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    room_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(MAX_EVENT_TITLE_LEN), nullable=False)
    description: Mapped[str | None] = mapped_column(String(MAX_EVENT_DESCRIPTION_LEN), nullable=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    timezone: Mapped[str] = mapped_column(String(MAX_TIMEZONE_LEN), nullable=False, default=DEFAULT_TIMEZONE)
    start_reminder_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=DEFAULT_START_REMINDER_MINUTES
    )
    time_window_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    time_window_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    time_selection_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=TimeSelectionStatus.COLLECTING
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=EventStatus.COLLECTING)
    selection_mode: Mapped[str | None] = mapped_column(String(16), nullable=True)
    max_proposals_per_user: Mapped[int] = mapped_column(
        Integer, nullable=False, default=DEFAULT_EVENT_PROPOSALS_PER_USER
    )
    max_total_proposals: Mapped[int] = mapped_column(
        Integer, nullable=False, default=DEFAULT_EVENT_TOTAL_PROPOSALS
    )
    winner_proposal_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "proposals.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_events_winner_proposal_id",
        ),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    room: Mapped["Room"] = relationship(back_populates="events")
    proposals: Mapped[list["Proposal"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
        foreign_keys="Proposal.event_id",
    )
    votes: Mapped[list["Vote"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    pikuco_results: Mapped[list["PikucoResult"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    notifications: Mapped[list["ScheduledNotification"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    time_availabilities: Mapped[list["TimeAvailability"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    time_poll_options: Mapped[list["TimePollOption"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    time_poll_votes: Mapped[list["TimePollVote"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(MAX_PROPOSAL_TITLE_LEN), nullable=False)
    comment: Mapped[str | None] = mapped_column(String(MAX_PROPOSAL_COMMENT_LEN), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="proposals", foreign_keys=[event_id])
    author: Mapped["User"] = relationship()


class Vote(Base):
    __tablename__ = "votes"
    __table_args__ = (UniqueConstraint("event_id", "user_id", name="uq_votes_event_user"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    proposal_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("proposals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="votes")


class PikucoResult(Base):
    __tablename__ = "pikuco_results"
    __table_args__ = (UniqueConstraint("event_id", "user_id", name="uq_pikuco_results_event_user"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    winner_proposal_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("proposals.id", ondelete="CASCADE"), nullable=False
    )
    scores_json: Mapped[dict[str, int]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="pikuco_results")


class ScheduledNotification(Base):
    __tablename__ = "scheduled_notifications"
    __table_args__ = (Index("ix_scheduled_notifications_due", "sent_at", "cancelled_at", "run_at"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="notifications")


class TimeAvailability(Base):
    __tablename__ = "time_availabilities"
    __table_args__ = (Index("ix_time_availabilities_event_user", "event_id", "user_id"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="time_availabilities")
    user: Mapped["User"] = relationship()


class TimePollOption(Base):
    __tablename__ = "time_poll_options"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    available_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="time_poll_options")


class TimePollVote(Base):
    __tablename__ = "time_poll_votes"
    __table_args__ = (UniqueConstraint("event_id", "user_id", name="uq_time_poll_votes_event_user"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    option_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("time_poll_options.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="time_poll_votes")
