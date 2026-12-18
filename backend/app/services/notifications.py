from datetime import date, datetime, timedelta
from typing import Final, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import (
    DEFAULT_START_REMINDER_MINUTES,
    DEFAULT_TIMEZONE,
    ensure_utc,
    NotificationKind,
    REMINDER_1D_HOURS,
    REMINDER_3D_HOURS,
    SelectionMode,
    utcnow,
)
from app.logging import get_logger
from app.models import Event, ScheduledNotification
from app.repositories import events as event_repo
from app.repositories import notifications as notif_repo
from app.repositories import rooms as room_repo

logger = get_logger(__name__)

_RU_MONTHS: Final[dict[int, str]] = {
    1: "янв",
    2: "фев",
    3: "мар",
    4: "апр",
    5: "мая",
    6: "июн",
    7: "июл",
    8: "авг",
    9: "сен",
    10: "окт",
    11: "ноя",
    12: "дек",
}

_TZ_LABELS: Final[dict[str, str]] = {
    "Europe/Moscow": "МСК",
    "UTC": "UTC",
}

_SELECTION_START_TEMPLATES: Final[dict[SelectionMode, str]] = {
    SelectionMode.VOTING: "🗳 [{room_name}] Началось голосование: «{event_title}»",
    SelectionMode.PIKUCO: "⚔️ [{room_name}] Начался турнир Pikuco: «{event_title}»",
    SelectionMode.WHEEL: "🎡 [{room_name}] Начался выбор (колесо фортуны): «{event_title}»",
}


class NotificationSender(Protocol):
    async def send_message(self, telegram_id: int, text: str) -> None: ...


def format_event_time(scheduled_at: datetime, tz_name: str) -> str:
    """Format a UTC datetime in the event's IANA timezone with a readable Russian label."""
    utc_dt = ensure_utc(scheduled_at)
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = ZoneInfo(DEFAULT_TIMEZONE)
        tz_name = DEFAULT_TIMEZONE
    local_dt = utc_dt.astimezone(tz)
    month_label = _RU_MONTHS[local_dt.month]
    tz_label = _TZ_LABELS.get(tz_name) or local_dt.tzname() or tz_name
    return f"{local_dt.day} {month_label}, {local_dt.strftime('%H:%M')} ({tz_label})"


def format_date_short(value: date) -> str:
    return f"{value.day} {_RU_MONTHS[value.month]}"


def format_reminder_lead_minutes(minutes: int) -> str:
    if minutes % 60 == 0 and minutes >= 60:
        hours = minutes // 60
        return f"{hours} ч"
    return f"{minutes} мин"


def render_notification_text(
    *,
    room_name: str,
    event_title: str,
    kind: NotificationKind,
    payload: dict[str, object],
) -> str:
    raw_dt = payload.get("scheduled_at")
    raw_prev_dt = payload.get("previous_scheduled_at")
    tz_name = str(payload.get("timezone") or DEFAULT_TIMEZONE)
    formatted_time = (
        format_event_time(datetime.fromisoformat(str(raw_dt)), tz_name)
        if raw_dt
        else None
    )
    formatted_prev_time = (
        format_event_time(datetime.fromisoformat(str(raw_prev_dt)), tz_name)
        if raw_prev_dt
        else None
    )

    if kind == NotificationKind.TIME_SET and formatted_time:
        return f"📅 [{room_name}] Дата «{event_title}»: {formatted_time}"
    if kind == NotificationKind.TIME_CHANGED and formatted_time:
        reschedule_msg = str(payload.get("reschedule_message") or "").strip()
        if formatted_prev_time:
            base = f"🕒 [{room_name}] Перенос «{event_title}»: {formatted_prev_time} → {formatted_time}"
        else:
            base = f"🕒 [{room_name}] Новое время «{event_title}»: {formatted_time}"
        if reschedule_msg:
            return f"{base}\n{reschedule_msg}"
        return base
    if kind == NotificationKind.TIME_REMOVED:
        return f"🗓 [{room_name}] Дата «{event_title}» убрана"
    if kind == NotificationKind.REMINDER_3D and formatted_time:
        return f"⏰ [{room_name}] Через 3 дня «{event_title}» ({formatted_time})"
    if kind == NotificationKind.REMINDER_1D and formatted_time:
        return f"🔔 [{room_name}] Завтра «{event_title}» ({formatted_time})"
    if kind == NotificationKind.REMINDER_START and formatted_time:
        raw_minutes = payload.get("start_reminder_minutes")
        minutes = (
            int(raw_minutes)
            if isinstance(raw_minutes, (int, float, str)) and str(raw_minutes).isdigit()
            else DEFAULT_START_REMINDER_MINUTES
        )
        if minutes <= 0:
            return f"⏰ [{room_name}] «{event_title}» начинается сейчас ({formatted_time})"
        lead_label = format_reminder_lead_minutes(minutes)
        return f"⏰ [{room_name}] Через {lead_label} «{event_title}» ({formatted_time})"
    if kind == NotificationKind.TIME_COLLECTION_STARTED:
        raw_start = payload.get("start_date")
        raw_end = payload.get("end_date")
        if raw_start and raw_end:
            start_str = format_date_short(date.fromisoformat(str(raw_start)))
            end_str = format_date_short(date.fromisoformat(str(raw_end)))
            return f"📅 [{room_name}] Выбор времени для «{event_title}» ({start_str}–{end_str})"
        return f"📅 [{room_name}] Выбор времени для «{event_title}»"
    if kind == NotificationKind.TIME_VOTING_STARTED:
        return f"🗳 [{room_name}] Голосование за время: «{event_title}»"
    if kind == NotificationKind.SELECTION_STARTED:
        raw_mode = payload.get("selection_mode")
        try:
            mode = SelectionMode(str(raw_mode))
        except ValueError:
            mode = None
        if mode is not None and mode in _SELECTION_START_TEMPLATES:
            return _SELECTION_START_TEMPLATES[mode].format(
                room_name=room_name,
                event_title=event_title,
            )
        return f"🗳 [{room_name}] Начался выбор: «{event_title}»"
    if kind == NotificationKind.WINNER_DECIDED:
        winner_title = str(payload.get("winner_title") or "")
        return f"🏆 [{room_name}] «{event_title}»: {winner_title}"
    if kind == NotificationKind.WINNER_CHANGED:
        winner_title = str(payload.get("winner_title") or "")
        return f"🔄 [{room_name}] Новый итог «{event_title}»: {winner_title}"
    if kind == NotificationKind.SELECTION_REOPENED:
        return f"↩️ [{room_name}] Выбор для «{event_title}» открыт заново"
    return f"ℹ️ [{room_name}] Обновление: «{event_title}»"


async def sync_event_time_notifications(
    db: AsyncSession,
    event: Event,
    action: NotificationKind,
    *,
    previous_scheduled_at: datetime | None = None,
    reschedule_message: str | None = None,
    emit_action_notification: bool = True,
    now: datetime | None = None,
) -> None:
    """Cancel previous unsent reminders and enqueue time change + future 3d/1d/start reminders."""
    current_time = ensure_utc(now) if now is not None else utcnow()
    await notif_repo.cancel_unsent_reminders(db, event.id, cancelled_at=current_time)

    scheduled_utc = ensure_utc(event.scheduled_at) if event.scheduled_at is not None else None
    prev_utc = ensure_utc(previous_scheduled_at) if previous_scheduled_at is not None else None
    reminder_minutes = max(0, int(event.start_reminder_minutes))

    payload: dict[str, object] = {
        "scheduled_at": scheduled_utc.isoformat() if scheduled_utc else None,
        "timezone": event.timezone,
        "start_reminder_minutes": reminder_minutes,
    }
    if prev_utc is not None:
        payload["previous_scheduled_at"] = prev_utc.isoformat()
    if reschedule_message:
        payload["reschedule_message"] = reschedule_message

    if emit_action_notification:
        await notif_repo.create_notification(
            db,
            ScheduledNotification(
                event_id=event.id,
                kind=action,
                run_at=current_time,
                payload_json=payload,
            ),
        )

    if scheduled_utc is not None and action in {NotificationKind.TIME_SET, NotificationKind.TIME_CHANGED}:
        reminder_specs: list[tuple[timedelta, NotificationKind]] = [
            (timedelta(hours=REMINDER_3D_HOURS), NotificationKind.REMINDER_3D),
            (timedelta(hours=REMINDER_1D_HOURS), NotificationKind.REMINDER_1D),
            (timedelta(minutes=reminder_minutes), NotificationKind.REMINDER_START),
        ]
        for delta, kind in reminder_specs:
            reminder_at = scheduled_utc - delta
            if reminder_at > current_time:
                await notif_repo.create_notification(
                    db,
                    ScheduledNotification(
                        event_id=event.id,
                        kind=kind,
                        run_at=reminder_at,
                        payload_json=payload,
                    ),
                )


async def enqueue_time_collection_started_notification(
    db: AsyncSession,
    event: Event,
    now: datetime | None = None,
) -> None:
    current_time = ensure_utc(now) if now is not None else utcnow()
    payload: dict[str, object] = {}
    if event.time_window_start_date is not None:
        payload["start_date"] = event.time_window_start_date.isoformat()
    if event.time_window_end_date is not None:
        payload["end_date"] = event.time_window_end_date.isoformat()
    await notif_repo.create_notification(
        db,
        ScheduledNotification(
            event_id=event.id,
            kind=NotificationKind.TIME_COLLECTION_STARTED,
            run_at=current_time,
            payload_json=payload,
        ),
    )


async def enqueue_time_voting_started_notification(
    db: AsyncSession,
    event: Event,
    now: datetime | None = None,
) -> None:
    current_time = ensure_utc(now) if now is not None else utcnow()
    await notif_repo.create_notification(
        db,
        ScheduledNotification(
            event_id=event.id,
            kind=NotificationKind.TIME_VOTING_STARTED,
            run_at=current_time,
            payload_json={},
        ),
    )


async def enqueue_selection_started_notification(
    db: AsyncSession,
    event: Event,
    selection_mode: SelectionMode,
    now: datetime | None = None,
) -> None:
    current_time = ensure_utc(now) if now is not None else utcnow()
    await notif_repo.create_notification(
        db,
        ScheduledNotification(
            event_id=event.id,
            kind=NotificationKind.SELECTION_STARTED,
            run_at=current_time,
            payload_json={"selection_mode": str(selection_mode)},
        ),
    )


async def enqueue_winner_notification(
    db: AsyncSession,
    event: Event,
    winner_title: str,
    *,
    changed: bool = False,
    now: datetime | None = None,
) -> None:
    current_time = ensure_utc(now) if now is not None else utcnow()
    kind = NotificationKind.WINNER_CHANGED if changed else NotificationKind.WINNER_DECIDED
    await notif_repo.create_notification(
        db,
        ScheduledNotification(
            event_id=event.id,
            kind=kind,
            run_at=current_time,
            payload_json={"winner_title": winner_title},
        ),
    )


async def enqueue_selection_reopened_notification(
    db: AsyncSession,
    event: Event,
    now: datetime | None = None,
) -> None:
    current_time = ensure_utc(now) if now is not None else utcnow()
    await notif_repo.create_notification(
        db,
        ScheduledNotification(
            event_id=event.id,
            kind=NotificationKind.SELECTION_REOPENED,
            run_at=current_time,
            payload_json={},
        ),
    )


async def process_due_notifications(
    db: AsyncSession,
    sender: NotificationSender,
    now: datetime | None = None,
) -> int:
    """Send all due notifications idempotently; isolate per-user delivery failures."""
    current_time = ensure_utc(now) if now is not None else utcnow()
    due_rows = await notif_repo.list_due_notifications(db, current_time)
    if not due_rows:
        return 0

    processed = 0
    for row in due_rows:
        event = await event_repo.get_event_by_id(db, row.event_id)
        if event is None:
            row.cancelled_at = current_time
            continue

        room = await room_repo.get_room_by_id(db, event.room_id)
        if room is None:
            row.cancelled_at = current_time
            continue

        members = await room_repo.list_room_members_with_users(db, room.id)
        text = render_notification_text(
            room_name=room.name,
            event_title=event.title,
            kind=NotificationKind(row.kind),
            payload=row.payload_json or {},
        )

        for _, user in members:
            try:
                await sender.send_message(user.telegram_id, text)
            except Exception as exc:
                logger.warning(
                    "notification_delivery_failed",
                    notification_id=row.id,
                    event_id=event.id,
                    telegram_id=user.telegram_id,
                    error=str(exc),
                )

        row.sent_at = current_time
        processed += 1

    await db.commit()
    logger.info("notifications_processed", count=processed)
    return processed
