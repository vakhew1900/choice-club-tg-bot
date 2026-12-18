from uuid import UUID
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import TimeAvailability, TimePollOption, TimePollVote, User


async def list_availabilities_with_users(
    db: AsyncSession,
    event_id: UUID,
) -> list[tuple[TimeAvailability, User]]:
    result = await db.execute(
        select(TimeAvailability, User)
        .join(User, User.id == TimeAvailability.user_id)
        .where(TimeAvailability.event_id == event_id)
        .order_by(TimeAvailability.start_at.asc(), TimeAvailability.id.asc())
    )
    return [(row[0], row[1]) for row in result.all()]


async def count_user_availabilities(
    db: AsyncSession,
    event_id: UUID,
    user_id: UUID,
) -> int:
    result = await db.execute(
        select(func.count(TimeAvailability.id)).where(
            TimeAvailability.event_id == event_id,
            TimeAvailability.user_id == user_id,
        )
    )
    return int(result.scalar_one())


async def create_availability(
    db: AsyncSession,
    availability: TimeAvailability,
) -> TimeAvailability:
    db.add(availability)
    await db.flush()
    return availability


async def get_availability_by_id(
    db: AsyncSession,
    event_id: UUID,
    availability_id: UUID,
) -> TimeAvailability | None:
    result = await db.execute(
        select(TimeAvailability).where(
            TimeAvailability.event_id == event_id,
            TimeAvailability.id == availability_id,
        )
    )
    return result.scalar_one_or_none()


async def delete_availability(db: AsyncSession, availability: TimeAvailability) -> None:
    await db.delete(availability)
    await db.flush()


async def list_poll_options(db: AsyncSession, event_id: UUID) -> list[TimePollOption]:
    result = await db.execute(
        select(TimePollOption)
        .where(TimePollOption.event_id == event_id)
        .order_by(TimePollOption.available_count.desc(), TimePollOption.start_at.asc())
    )
    return list(result.scalars().all())


async def get_poll_option_by_id(
    db: AsyncSession,
    event_id: UUID,
    option_id: UUID,
) -> TimePollOption | None:
    result = await db.execute(
        select(TimePollOption).where(
            TimePollOption.event_id == event_id,
            TimePollOption.id == option_id,
        )
    )
    return result.scalar_one_or_none()


async def clear_poll_options_and_votes(db: AsyncSession, event_id: UUID) -> None:
    await db.execute(delete(TimePollVote).where(TimePollVote.event_id == event_id))
    await db.execute(delete(TimePollOption).where(TimePollOption.event_id == event_id))
    await db.flush()


async def replace_poll_options(
    db: AsyncSession,
    event_id: UUID,
    options: list[TimePollOption],
) -> list[TimePollOption]:
    await clear_poll_options_and_votes(db, event_id)
    db.add_all(options)
    await db.flush()
    return options


async def list_poll_votes(db: AsyncSession, event_id: UUID) -> list[TimePollVote]:
    result = await db.execute(select(TimePollVote).where(TimePollVote.event_id == event_id))
    return list(result.scalars().all())


async def upsert_poll_vote(
    db: AsyncSession,
    event_id: UUID,
    user_id: UUID,
    option_id: UUID,
) -> TimePollVote:
    result = await db.execute(
        select(TimePollVote).where(
            TimePollVote.event_id == event_id,
            TimePollVote.user_id == user_id,
        )
    )
    existing = result.scalar_one_or_none()
    if existing is not None:
        existing.option_id = option_id
        await db.flush()
        return existing

    vote = TimePollVote(event_id=event_id, user_id=user_id, option_id=option_id)
    db.add(vote)
    await db.flush()
    return vote
