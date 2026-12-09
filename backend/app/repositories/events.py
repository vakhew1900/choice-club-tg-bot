from uuid import UUID
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, PikucoResult, Proposal, User, Vote


async def get_event_by_id(db: AsyncSession, event_id: UUID) -> Event | None:
    result = await db.execute(select(Event).where(Event.id == event_id))
    return result.scalar_one_or_none()


async def list_room_events(db: AsyncSession, room_id: UUID) -> list[Event]:
    result = await db.execute(
        select(Event)
        .where(Event.room_id == room_id)
        .order_by(Event.created_at.desc(), Event.id.desc())
    )
    return list(result.scalars().all())


async def count_proposals_by_event(db: AsyncSession, event_id: UUID) -> int:
    result = await db.execute(
        select(func.count(Proposal.id)).where(Proposal.event_id == event_id)
    )
    return int(result.scalar_one())


async def count_proposals_by_user(db: AsyncSession, event_id: UUID, author_id: UUID) -> int:
    result = await db.execute(
        select(func.count(Proposal.id)).where(
            Proposal.event_id == event_id,
            Proposal.author_id == author_id,
        )
    )
    return int(result.scalar_one())


async def list_proposals_with_authors(
    db: AsyncSession, event_id: UUID
) -> list[tuple[Proposal, User]]:
    stmt = (
        select(Proposal, User)
        .join(User, User.id == Proposal.author_id)
        .where(Proposal.event_id == event_id)
        .order_by(Proposal.created_at.asc(), Proposal.id.asc())
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1]) for row in rows]


async def get_proposal_by_id(db: AsyncSession, event_id: UUID, proposal_id: UUID) -> Proposal | None:
    result = await db.execute(
        select(Proposal).where(
            Proposal.id == proposal_id,
            Proposal.event_id == event_id,
        )
    )
    return result.scalar_one_or_none()


async def get_proposals_by_ids(db: AsyncSession, proposal_ids: list[UUID]) -> dict[UUID, Proposal]:
    if not proposal_ids:
        return {}
    result = await db.execute(select(Proposal).where(Proposal.id.in_(proposal_ids)))
    return {p.id: p for p in result.scalars().all()}


async def count_proposals_for_events(db: AsyncSession, event_ids: list[UUID]) -> dict[UUID, int]:
    if not event_ids:
        return {}
    stmt = (
        select(Proposal.event_id, func.count(Proposal.id))
        .where(Proposal.event_id.in_(event_ids))
        .group_by(Proposal.event_id)
    )
    rows = (await db.execute(stmt)).all()
    return {row[0]: int(row[1]) for row in rows}


async def list_votes(db: AsyncSession, event_id: UUID) -> list[Vote]:
    result = await db.execute(select(Vote).where(Vote.event_id == event_id))
    return list(result.scalars().all())


async def list_pikuco_results(db: AsyncSession, event_id: UUID) -> list[PikucoResult]:
    result = await db.execute(select(PikucoResult).where(PikucoResult.event_id == event_id))
    return list(result.scalars().all())


async def create_event(db: AsyncSession, event: Event) -> Event:
    db.add(event)
    await db.flush()
    return event


async def create_proposal(db: AsyncSession, proposal: Proposal) -> Proposal:
    db.add(proposal)
    await db.flush()
    return proposal


async def delete_proposal(db: AsyncSession, proposal: Proposal) -> None:
    await db.delete(proposal)
    await db.flush()


async def delete_event(db: AsyncSession, event: Event) -> None:
    await db.execute(
        update(Event).where(Event.id == event.id).values(winner_proposal_id=None)
    )
    await db.flush()
    await db.delete(event)
    await db.flush()


async def clear_event_votes_and_pikuco(db: AsyncSession, event_id: UUID) -> None:
    await db.execute(delete(Vote).where(Vote.event_id == event_id))
    await db.execute(delete(PikucoResult).where(PikucoResult.event_id == event_id))
    await db.flush()
