from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import EventStatus, NotificationKind, RoomRole, SelectionMode
from app.models import Event, Room, RoomMember, ScheduledNotification, User
from app.services.notifications import (
    enqueue_selection_started_notification,
    enqueue_time_collection_started_notification,
    enqueue_time_voting_started_notification,
    enqueue_winner_notification,
    format_event_time,
    process_due_notifications,
    render_notification_text,
    sync_event_time_notifications,
)


class RecordingSender:
    def __init__(self, fail_for_ids: set[int] | None = None) -> None:
        self.fail_for_ids = fail_for_ids or set()
        self.sent: list[tuple[int, str]] = []

    async def send_message(self, telegram_id: int, text: str) -> None:
        if telegram_id in self.fail_for_ids:
            raise RuntimeError(f"TelegramForbiddenError: bot blocked by {telegram_id}")
        self.sent.append((telegram_id, text))


async def _seed_room_and_event(
    db: AsyncSession,
    scheduled_at: datetime | None = None,
    tz_name: str = "Europe/Moscow",
) -> tuple[Event, list[User]]:
    alice = User(telegram_id=501, username="alice", first_name="Alice")
    bob = User(telegram_id=502, username="bob", first_name="Bob")
    db.add_all([alice, bob])
    await db.flush()

    room = Room(name="Книжный клуб", invite_token="tok-notif", created_by=alice.id)
    db.add(room)
    await db.flush()
    db.add_all(
        [
            RoomMember(room_id=room.id, user_id=alice.id, role=RoomRole.ADMIN),
            RoomMember(room_id=room.id, user_id=bob.id, role=RoomRole.MEMBER),
        ]
    )
    event = Event(
        room_id=room.id,
        created_by=alice.id,
        title="Декабрьская встреча",
        scheduled_at=scheduled_at,
        timezone=tz_name,
        status=EventStatus.COLLECTING,
        max_proposals_per_user=2,
        max_total_proposals=20,
    )
    db.add(event)
    await db.commit()
    return event, [alice, bob]


async def test_schedule_five_days_ahead_creates_immediate_3d_and_1d(db_session: AsyncSession) -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    event, _ = await _seed_room_and_event(db_session, scheduled_at=now + timedelta(days=5))

    await sync_event_time_notifications(db_session, event, NotificationKind.TIME_SET, now=now)
    await db_session.commit()

    rows = list((await db_session.execute(select(ScheduledNotification))).scalars().all())
    kinds = {row.kind for row in rows if row.cancelled_at is None}
    assert kinds == {
        NotificationKind.TIME_SET,
        NotificationKind.REMINDER_3D,
        NotificationKind.REMINDER_1D,
        NotificationKind.REMINDER_START,
    }


async def test_schedule_48h_ahead_skips_past_3d_reminder(db_session: AsyncSession) -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    event, _ = await _seed_room_and_event(db_session, scheduled_at=now + timedelta(hours=48))

    await sync_event_time_notifications(db_session, event, NotificationKind.TIME_SET, now=now)
    await db_session.commit()

    rows = list((await db_session.execute(select(ScheduledNotification))).scalars().all())
    active_kinds = {row.kind for row in rows if row.cancelled_at is None}
    assert active_kinds == {
        NotificationKind.TIME_SET,
        NotificationKind.REMINDER_1D,
        NotificationKind.REMINDER_START,
    }


async def test_reschedule_and_clear_cancels_prior_unsent_reminders(db_session: AsyncSession) -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    event, _ = await _seed_room_and_event(db_session, scheduled_at=now + timedelta(days=5))

    await sync_event_time_notifications(db_session, event, NotificationKind.TIME_SET, now=now)
    await db_session.commit()

    # Update scheduled_at -> previous reminders cancelled, time_changed + new reminders added
    event.scheduled_at = now + timedelta(days=7)
    await sync_event_time_notifications(
        db_session, event, NotificationKind.TIME_CHANGED, now=now + timedelta(minutes=5)
    )
    await db_session.commit()

    rows = list((await db_session.execute(select(ScheduledNotification))).scalars().all())
    cancelled_reminders = [
        r
        for r in rows
        if r.cancelled_at is not None
        and r.kind
        in {
            NotificationKind.REMINDER_3D,
            NotificationKind.REMINDER_1D,
            NotificationKind.REMINDER_START,
        }
    ]
    assert len(cancelled_reminders) == 3

    # Clear scheduled_at -> remaining active reminders cancelled and time_removed enqueued
    event.scheduled_at = None
    await sync_event_time_notifications(
        db_session, event, NotificationKind.TIME_REMOVED, now=now + timedelta(minutes=10)
    )
    await db_session.commit()

    rows_after = list((await db_session.execute(select(ScheduledNotification))).scalars().all())
    active_reminders = [
        r
        for r in rows_after
        if r.cancelled_at is None
        and r.kind
        in {
            NotificationKind.REMINDER_3D,
            NotificationKind.REMINDER_1D,
            NotificationKind.REMINDER_START,
        }
    ]
    assert active_reminders == []
    assert any(r.kind == NotificationKind.TIME_REMOVED and r.cancelled_at is None for r in rows_after)


async def test_process_due_notifications_idempotent_and_resilient_to_blocked_user(
    db_session: AsyncSession,
) -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    event, [alice, bob] = await _seed_room_and_event(
        db_session,
        scheduled_at=datetime(2026, 12, 18, 16, 0, tzinfo=timezone.utc),
        tz_name="Europe/Moscow",
    )

    await enqueue_winner_notification(db_session, event, winner_title="Дюна", now=now)
    await db_session.commit()

    # Alice blocked the bot -> Bob must still receive the notification
    sender = RecordingSender(fail_for_ids={alice.telegram_id})
    processed = await process_due_notifications(db_session, sender, now=now + timedelta(seconds=1))
    assert processed == 1
    assert len(sender.sent) == 1
    assert sender.sent[0][0] == bob.telegram_id
    assert "Дюна" in sender.sent[0][1]

    # Second run is idempotent -> 0 processed, no duplicate messages
    processed_again = await process_due_notifications(db_session, sender, now=now + timedelta(seconds=60))
    assert processed_again == 0
    assert len(sender.sent) == 1


def test_format_event_time_renders_iana_timezone() -> None:
    # 16:00 UTC == 19:00 Europe/Moscow (MSK)
    dt = datetime(2026, 12, 18, 16, 0, tzinfo=timezone.utc)
    formatted = format_event_time(dt, "Europe/Moscow")
    assert "18 дек" in formatted
    assert "19:00" in formatted
    assert "МСК" in formatted


async def test_enqueue_and_deliver_selection_started_notification(
    db_session: AsyncSession,
) -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    event, [alice, bob] = await _seed_room_and_event(db_session)

    await enqueue_selection_started_notification(
        db_session, event, SelectionMode.VOTING, now=now
    )
    await db_session.commit()

    sender = RecordingSender()
    processed = await process_due_notifications(db_session, sender, now=now + timedelta(seconds=1))
    assert processed == 1
    assert len(sender.sent) == 2
    recipients = {tg_id for tg_id, _ in sender.sent}
    assert recipients == {alice.telegram_id, bob.telegram_id}
    assert all("голосование" in text.lower() and event.title in text for _, text in sender.sent)


def test_render_selection_started_notification_all_modes() -> None:
    voting_text = render_notification_text(
        room_name="Клуб",
        event_title="Фильм",
        kind=NotificationKind.SELECTION_STARTED,
        payload={"selection_mode": SelectionMode.VOTING},
    )
    pikuco_text = render_notification_text(
        room_name="Клуб",
        event_title="Фильм",
        kind=NotificationKind.SELECTION_STARTED,
        payload={"selection_mode": SelectionMode.PIKUCO},
    )
    wheel_text = render_notification_text(
        room_name="Клуб",
        event_title="Фильм",
        kind=NotificationKind.SELECTION_STARTED,
        payload={"selection_mode": SelectionMode.WHEEL},
    )
    assert "голосование" in voting_text.lower()
    assert "pikuco" in pikuco_text.lower()
    assert "колесо" in wheel_text.lower()


async def test_custom_start_reminder_minutes_and_reschedule_message(
    db_session: AsyncSession,
) -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    old_dt = datetime(2026, 12, 15, 16, 0, tzinfo=timezone.utc)
    new_dt = datetime(2026, 12, 16, 17, 0, tzinfo=timezone.utc)
    event, _ = await _seed_room_and_event(db_session, scheduled_at=new_dt, tz_name="Europe/Moscow")
    event.start_reminder_minutes = 30

    await sync_event_time_notifications(
        db_session,
        event,
        NotificationKind.TIME_CHANGED,
        previous_scheduled_at=old_dt,
        reschedule_message="Переносим на среду",
        now=now,
    )
    await db_session.commit()

    rows = list((await db_session.execute(select(ScheduledNotification))).scalars().all())
    start_row = next(r for r in rows if r.kind == NotificationKind.REMINDER_START)
    assert start_row.run_at.replace(tzinfo=timezone.utc) == new_dt - timedelta(minutes=30)

    change_row = next(r for r in rows if r.kind == NotificationKind.TIME_CHANGED)
    change_text = render_notification_text(
        room_name="Клуб",
        event_title=event.title,
        kind=NotificationKind.TIME_CHANGED,
        payload=change_row.payload_json,
    )
    assert "15 дек" in change_text
    assert "16 дек" in change_text
    assert "Переносим на среду" in change_text

    start_text_30 = render_notification_text(
        room_name="Клуб",
        event_title=event.title,
        kind=NotificationKind.REMINDER_START,
        payload=start_row.payload_json,
    )
    assert "30 мин" in start_text_30

    start_text_zero = render_notification_text(
        room_name="Клуб",
        event_title=event.title,
        kind=NotificationKind.REMINDER_START,
        payload={"scheduled_at": new_dt.isoformat(), "timezone": "Europe/Moscow", "start_reminder_minutes": 0},
    )
    assert "начинается сейчас" in start_text_zero


async def test_time_collection_and_voting_started_notifications(
    db_session: AsyncSession,
) -> None:
    from datetime import date

    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    event, [alice, bob] = await _seed_room_and_event(db_session)
    event.time_window_start_date = date(2026, 12, 21)
    event.time_window_end_date = date(2026, 12, 27)

    await enqueue_time_collection_started_notification(db_session, event, now=now)
    await enqueue_time_voting_started_notification(db_session, event, now=now)
    await db_session.commit()

    sender = RecordingSender()
    processed = await process_due_notifications(db_session, sender, now=now + timedelta(seconds=1))
    assert processed == 2
    assert len(sender.sent) == 4
    texts = [text for tg_id, text in sender.sent if tg_id == alice.telegram_id]
    assert any("21 дек" in t and "27 дек" in t for t in texts)
    assert any("Голосование за время" in t for t in texts)
    assert any(tg_id == bob.telegram_id for tg_id, _ in sender.sent)
