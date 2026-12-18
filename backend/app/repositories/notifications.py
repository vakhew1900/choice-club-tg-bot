from datetime import datetime
from uuid import UUID
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import NotificationKind
from app.models import ScheduledNotification


async def cancel_unsent_reminders(db: AsyncSession, event_id: UUID, cancelled_at: datetime) -> None:
    await db.execute(
        update(ScheduledNotification)
        .where(
            ScheduledNotification.event_id == event_id,
            ScheduledNotification.sent_at.is_(None),
            ScheduledNotification.cancelled_at.is_(None),
            ScheduledNotification.kind.in_(
                [
                    NotificationKind.REMINDER_3D,
                    NotificationKind.REMINDER_1D,
                    NotificationKind.REMINDER_START,
                ]
            ),
        )
        .values(cancelled_at=cancelled_at)
    )
    await db.flush()


async def create_notification(
    db: AsyncSession,
    notification: ScheduledNotification,
) -> ScheduledNotification:
    db.add(notification)
    await db.flush()
    return notification


async def list_due_notifications(
    db: AsyncSession,
    now: datetime,
) -> list[ScheduledNotification]:
    result = await db.execute(
        select(ScheduledNotification)
        .where(
            ScheduledNotification.sent_at.is_(None),
            ScheduledNotification.cancelled_at.is_(None),
            ScheduledNotification.run_at <= now,
        )
        .order_by(ScheduledNotification.run_at.asc(), ScheduledNotification.id.asc())
    )
    return list(result.scalars().all())
