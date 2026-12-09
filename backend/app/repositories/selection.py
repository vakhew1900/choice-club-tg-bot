from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import utcnow
from app.models import PikucoResult, Vote


async def upsert_vote(
    db: AsyncSession,
    *,
    event_id: UUID,
    user_id: UUID,
    proposal_id: UUID,
) -> Vote:
    result = await db.execute(
        select(Vote).where(Vote.event_id == event_id, Vote.user_id == user_id)
    )
    vote = result.scalar_one_or_none()
    if vote is None:
        vote = Vote(event_id=event_id, user_id=user_id, proposal_id=proposal_id)
        db.add(vote)
    else:
        vote.proposal_id = proposal_id
    await db.flush()
    return vote


async def upsert_pikuco_result(
    db: AsyncSession,
    *,
    event_id: UUID,
    user_id: UUID,
    winner_proposal_id: UUID,
    scores_json: dict[str, int],
) -> PikucoResult:
    result = await db.execute(
        select(PikucoResult).where(
            PikucoResult.event_id == event_id,
            PikucoResult.user_id == user_id,
        )
    )
    existing = result.scalar_one_or_none()
    now = utcnow()
    if existing is None:
        existing = PikucoResult(
            event_id=event_id,
            user_id=user_id,
            winner_proposal_id=winner_proposal_id,
            scores_json=scores_json,
            created_at=now,
            updated_at=now,
        )
        db.add(existing)
    else:
        existing.winner_proposal_id = winner_proposal_id
        existing.scores_json = scores_json
        existing.updated_at = now
    await db.flush()
    return existing
