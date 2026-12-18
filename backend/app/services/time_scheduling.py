from datetime import datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import (
    DEFAULT_TIMEZONE,
    ensure_utc,
    ErrorCode,
    MAX_TIME_PERIOD_DAYS,
    MAX_TIME_WINDOW_SPAN_HOURS,
    MAX_TIME_WINDOWS_PER_USER,
    NotificationKind,
    RoomRole,
    TIME_SLOT_STEP_MINUTES,
    TimeSelectionStatus,
)
from app.errors import AppError
from app.logging import get_logger
from app.models import Event, TimeAvailability, TimePollOption, User
from app.repositories import time_scheduling as time_repo
from app.schemas.events import EventDetailResponse
from app.schemas.time_scheduling import (
    EventScheduleRequest,
    TimeAvailabilityCreateRequest,
    TimeConfigRequest,
    TimeModeRequest,
    TimeVoteRequest,
)
from app.services import notifications as notification_service
from app.services.events import build_event_detail, get_event_and_member, validate_timezone
from app.services.time_overlaps import compute_time_overlaps

logger = get_logger(__name__)


def _validate_step(dt: datetime) -> None:
    if (
        dt.minute % TIME_SLOT_STEP_MINUTES != 0
        or dt.second != 0
        or dt.microsecond != 0
    ):
        raise AppError(
            422,
            ErrorCode.INVALID_TIME_STEP,
            f"Time must align to {TIME_SLOT_STEP_MINUTES}-minute intervals.",
        )


def _get_event_zoneinfo(event: Event) -> ZoneInfo:
    try:
        return ZoneInfo(event.timezone)
    except ZoneInfoNotFoundError:
        return ZoneInfo(DEFAULT_TIMEZONE)


async def update_time_config(
    db: AsyncSession,
    event_id: UUID,
    payload: TimeConfigRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=True)
    fields = payload.model_fields_set

    period_updated = False
    if "start_date" in fields or "end_date" in fields:
        if (payload.start_date is None) != (payload.end_date is None):
            raise AppError(
                422,
                ErrorCode.INVALID_TIME_RANGE,
                "Both start_date and end_date must be set or both omitted.",
            )
        if payload.start_date is not None and payload.end_date is not None:
            if payload.end_date < payload.start_date:
                raise AppError(
                    422,
                    ErrorCode.INVALID_TIME_RANGE,
                    "end_date cannot be before start_date.",
                )
            if (payload.end_date - payload.start_date).days > MAX_TIME_PERIOD_DAYS:
                raise AppError(
                    422,
                    ErrorCode.INVALID_TIME_RANGE,
                    f"Period cannot exceed {MAX_TIME_PERIOD_DAYS} days.",
                )
        event.time_window_start_date = payload.start_date
        event.time_window_end_date = payload.end_date
        period_updated = payload.start_date is not None and payload.end_date is not None

    previous_reminder = event.start_reminder_minutes
    if "start_reminder_minutes" in fields and payload.start_reminder_minutes is not None:
        event.start_reminder_minutes = payload.start_reminder_minutes

    if (
        event.scheduled_at is not None
        and event.start_reminder_minutes != previous_reminder
    ):
        await notification_service.sync_event_time_notifications(
            db,
            event,
            NotificationKind.TIME_CHANGED,
            emit_action_notification=False,
        )

    if period_updated and payload.notify:
        await notification_service.enqueue_time_collection_started_notification(db, event)

    await db.commit()
    logger.info(
        "event_time_config_updated",
        event_id=event.id,
        start_date=str(event.time_window_start_date),
        end_date=str(event.time_window_end_date),
        start_reminder_minutes=event.start_reminder_minutes,
    )
    return await build_event_detail(db, event, member)


async def add_time_availability(
    db: AsyncSession,
    event_id: UUID,
    payload: TimeAvailabilityCreateRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=False)

    if event.time_selection_status != TimeSelectionStatus.COLLECTING:
        raise AppError(
            409,
            ErrorCode.INVALID_EVENT_STATE,
            "Time windows can only be edited during collection.",
        )

    start_utc = ensure_utc(payload.start_at)
    end_utc = ensure_utc(payload.end_at)
    _validate_step(start_utc)
    _validate_step(end_utc)

    if end_utc < start_utc:
        raise AppError(
            422,
            ErrorCode.INVALID_TIME_RANGE,
            "end_at cannot be before start_at.",
        )
    if end_utc - start_utc > timedelta(hours=MAX_TIME_WINDOW_SPAN_HOURS):
        raise AppError(
            422,
            ErrorCode.INVALID_TIME_RANGE,
            f"Single window cannot exceed {MAX_TIME_WINDOW_SPAN_HOURS} hours.",
        )

    if event.time_window_start_date is not None and event.time_window_end_date is not None:
        tz = _get_event_zoneinfo(event)
        local_start_date = start_utc.astimezone(tz).date()
        local_end_date = end_utc.astimezone(tz).date()
        if (
            local_start_date < event.time_window_start_date
            or local_end_date > event.time_window_end_date
        ):
            raise AppError(
                422,
                ErrorCode.TIME_WINDOW_OUT_OF_PERIOD,
                "Selected time window falls outside the configured period.",
            )

    current_count = await time_repo.count_user_availabilities(db, event.id, user.id)
    if current_count >= MAX_TIME_WINDOWS_PER_USER:
        raise AppError(
            409,
            ErrorCode.TIME_WINDOW_LIMIT_REACHED,
            f"Per-user time window limit reached ({MAX_TIME_WINDOWS_PER_USER}).",
        )

    availability = TimeAvailability(
        event_id=event.id,
        user_id=user.id,
        start_at=start_utc,
        end_at=end_utc,
    )
    await time_repo.create_availability(db, availability)
    await db.commit()
    return await build_event_detail(db, event, member)


async def delete_time_availability(
    db: AsyncSession,
    event_id: UUID,
    availability_id: UUID,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=False)

    if event.time_selection_status != TimeSelectionStatus.COLLECTING:
        raise AppError(
            409,
            ErrorCode.INVALID_EVENT_STATE,
            "Time windows can only be edited during collection.",
        )

    availability = await time_repo.get_availability_by_id(db, event.id, availability_id)
    if availability is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Time window not found.")

    if member.role != RoomRole.ADMIN and availability.user_id != user.id:
        raise AppError(403, ErrorCode.FORBIDDEN, "You can only delete your own time windows.")

    await time_repo.delete_availability(db, availability)
    await db.commit()
    return await build_event_detail(db, event, member)


async def change_time_mode(
    db: AsyncSession,
    event_id: UUID,
    payload: TimeModeRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=True)
    previous_status = TimeSelectionStatus(event.time_selection_status)

    if payload.status == TimeSelectionStatus.VOTING:
        availabilities = await time_repo.list_availabilities_with_users(db, event.id)
        overlaps = compute_time_overlaps(availabilities)
        if not overlaps:
            raise AppError(
                409,
                ErrorCode.NO_TIME_OVERLAPS,
                "At least one time window is required to start time voting.",
            )
        options = [
            TimePollOption(
                event_id=event.id,
                start_at=ov.start_at,
                end_at=ov.end_at,
                available_count=ov.available_count,
            )
            for ov in overlaps
        ]
        await time_repo.replace_poll_options(db, event.id, options)
        event.time_selection_status = TimeSelectionStatus.VOTING
        if previous_status != TimeSelectionStatus.VOTING:
            await notification_service.enqueue_time_voting_started_notification(db, event)
    else:
        await time_repo.clear_poll_options_and_votes(db, event.id)
        event.time_selection_status = TimeSelectionStatus.COLLECTING

    await db.commit()
    logger.info("event_time_mode_changed", event_id=event.id, status=event.time_selection_status)
    return await build_event_detail(db, event, member)


async def cast_time_vote(
    db: AsyncSession,
    event_id: UUID,
    payload: TimeVoteRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=False)

    if event.time_selection_status != TimeSelectionStatus.VOTING:
        raise AppError(
            409,
            ErrorCode.INVALID_EVENT_STATE,
            "Time voting is not currently active.",
        )

    option = await time_repo.get_poll_option_by_id(db, event.id, payload.option_id)
    if option is None:
        raise AppError(
            400,
            ErrorCode.INVALID_TIME_POLL_OPTION,
            "Time poll option does not belong to this event.",
        )

    await time_repo.upsert_poll_vote(db, event.id, user.id, option.id)
    await db.commit()
    return await build_event_detail(db, event, member)


async def schedule_event_time(
    db: AsyncSession,
    event_id: UUID,
    payload: EventScheduleRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=True)
    fields = payload.model_fields_set

    previous_scheduled_at = event.scheduled_at
    previous_timezone = event.timezone
    previous_reminder = event.start_reminder_minutes

    if "timezone" in fields and payload.timezone is not None:
        event.timezone = validate_timezone(payload.timezone)
    if "start_reminder_minutes" in fields and payload.start_reminder_minutes is not None:
        event.start_reminder_minutes = payload.start_reminder_minutes
    if "scheduled_at" in fields:
        event.scheduled_at = (
            ensure_utc(payload.scheduled_at) if payload.scheduled_at is not None else None
        )

    schedule_changed = (
        ("scheduled_at" in fields and event.scheduled_at != previous_scheduled_at)
        or ("timezone" in fields and event.timezone != previous_timezone and event.scheduled_at is not None)
    )
    reminder_changed = (
        "start_reminder_minutes" in fields
        and event.start_reminder_minutes != previous_reminder
        and event.scheduled_at is not None
    )

    if schedule_changed:
        if previous_scheduled_at is None and event.scheduled_at is not None:
            action = NotificationKind.TIME_SET
        elif event.scheduled_at is None:
            action = NotificationKind.TIME_REMOVED
        else:
            action = NotificationKind.TIME_CHANGED

        await notification_service.sync_event_time_notifications(
            db,
            event,
            action,
            previous_scheduled_at=previous_scheduled_at if action == NotificationKind.TIME_CHANGED else None,
            reschedule_message=payload.reschedule_message if action == NotificationKind.TIME_CHANGED else None,
        )
        if event.scheduled_at is not None and event.time_selection_status == TimeSelectionStatus.VOTING:
            event.time_selection_status = TimeSelectionStatus.COLLECTING
    elif reminder_changed:
        await notification_service.sync_event_time_notifications(
            db,
            event,
            NotificationKind.TIME_CHANGED,
            emit_action_notification=False,
        )

    await db.commit()
    logger.info(
        "event_time_scheduled",
        event_id=event.id,
        scheduled_at=event.scheduled_at.isoformat() if event.scheduled_at else None,
        start_reminder_minutes=event.start_reminder_minutes,
    )
    return await build_event_detail(db, event, member)
