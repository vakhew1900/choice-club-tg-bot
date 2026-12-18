from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import (
    ErrorCode,
    EventStatus,
    MIN_PROPOSALS_FOR_SELECTION,
    SelectionMode,
)
from app.errors import AppError
from app.logging import get_logger
from app.models import Proposal, User
from app.repositories import events as event_repo
from app.repositories import selection as selection_repo
from app.schemas.events import EventDetailResponse
from app.schemas.selection import (
    DecideEventRequest,
    EventModeRequest,
    PikucoSubmitRequest,
    VoteRequest,
)
from app.services import notifications as notification_service
from app.services.events import (
    aggregate_pikuco_leaderboard,
    build_event_detail,
    get_event_and_member,
)

__all__ = [
    "aggregate_pikuco_leaderboard",
    "cast_vote",
    "change_selection_mode",
    "decide_event",
    "submit_pikuco",
]

logger = get_logger(__name__)


async def change_selection_mode(
    db: AsyncSession,
    event_id: UUID,
    payload: EventModeRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=True)

    was_decided = event.status == EventStatus.DECIDED
    if was_decided and payload.status != EventStatus.COLLECTING:
        raise AppError(
            409,
            ErrorCode.EVENT_ALREADY_DECIDED,
            "Reopen event to collecting before starting a new selection mode.",
        )

    if payload.status == EventStatus.SELECTING:
        proposal_count = await event_repo.count_proposals_by_event(db, event.id)
        if proposal_count < MIN_PROPOSALS_FOR_SELECTION:
            raise AppError(
                409,
                ErrorCode.NOT_ENOUGH_PROPOSALS,
                f"At least {MIN_PROPOSALS_FOR_SELECTION} proposals are required to start selection.",
            )

    mode_changed = (
        event.status != payload.status or event.selection_mode != payload.selection_mode
    )
    if mode_changed:
        await event_repo.clear_event_votes_and_pikuco(db, event.id)

    event.status = payload.status
    event.selection_mode = payload.selection_mode
    if was_decided and payload.status == EventStatus.COLLECTING:
        event.winner_proposal_id = None
        await notification_service.enqueue_selection_reopened_notification(db, event)
    elif mode_changed and payload.status == EventStatus.SELECTING and payload.selection_mode is not None:
        await notification_service.enqueue_selection_started_notification(
            db, event, payload.selection_mode
        )

    await db.commit()
    logger.info(
        "event_mode_changed",
        event_id=event.id,
        status=event.status,
        selection_mode=event.selection_mode,
        reopened=was_decided,
    )
    return await build_event_detail(db, event, member)


async def cast_vote(
    db: AsyncSession,
    event_id: UUID,
    payload: VoteRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=False)

    if event.status == EventStatus.DECIDED:
        raise AppError(409, ErrorCode.EVENT_ALREADY_DECIDED, "Event is already decided.")
    if event.status != EventStatus.SELECTING or event.selection_mode != SelectionMode.VOTING:
        raise AppError(409, ErrorCode.INVALID_EVENT_STATE, "Voting is not currently active.")

    proposal = await event_repo.get_proposal_by_id(db, event.id, payload.proposal_id)
    if proposal is None:
        raise AppError(400, ErrorCode.INVALID_PROPOSAL, "Proposal does not belong to this event.")

    await selection_repo.upsert_vote(
        db,
        event_id=event.id,
        user_id=user.id,
        proposal_id=proposal.id,
    )
    await db.commit()
    return await build_event_detail(db, event, member)


async def submit_pikuco(
    db: AsyncSession,
    event_id: UUID,
    payload: PikucoSubmitRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=False)

    if event.status == EventStatus.DECIDED:
        raise AppError(409, ErrorCode.EVENT_ALREADY_DECIDED, "Event is already decided.")
    if event.status != EventStatus.SELECTING or event.selection_mode != SelectionMode.PIKUCO:
        raise AppError(409, ErrorCode.INVALID_EVENT_STATE, "Pikuco tournament is not currently active.")

    proposals_with_authors = await event_repo.list_proposals_with_authors(db, event.id)
    valid_ids = {p.id for p, _ in proposals_with_authors}

    if payload.winner_proposal_id not in valid_ids:
        raise AppError(400, ErrorCode.INVALID_PROPOSAL, "Winner proposal does not belong to this event.")

    max_possible_wins = len(valid_ids)
    normalized_scores: dict[str, int] = {}
    for proposal_id, wins in payload.scores.items():
        if proposal_id not in valid_ids:
            raise AppError(
                400,
                ErrorCode.INVALID_PROPOSAL,
                f"Proposal {proposal_id} does not belong to this event.",
            )
        if wins > max_possible_wins:
            raise AppError(
                400,
                ErrorCode.INVALID_PROPOSAL,
                f"Score {wins} exceeds maximum possible wins for this bracket.",
            )
        normalized_scores[str(proposal_id)] = wins

    await selection_repo.upsert_pikuco_result(
        db,
        event_id=event.id,
        user_id=user.id,
        winner_proposal_id=payload.winner_proposal_id,
        scores_json=normalized_scores,
    )
    await db.commit()
    return await build_event_detail(db, event, member)


async def decide_event(
    db: AsyncSession,
    event_id: UUID,
    payload: DecideEventRequest,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=True)
    was_decided = event.status == EventStatus.DECIDED

    if payload.winner_proposal_id is not None:
        proposal = await event_repo.get_proposal_by_id(db, event.id, payload.winner_proposal_id)
        if proposal is None:
            raise AppError(400, ErrorCode.INVALID_PROPOSAL, "Winner proposal does not belong to this event.")
        winner = proposal
    else:
        assert payload.direct_winner_title is not None
        winner = Proposal(
            event_id=event.id,
            author_id=user.id,
            title=payload.direct_winner_title,
            comment=None,
        )
        await event_repo.create_proposal(db, winner)
        event.selection_mode = None

    event.winner_proposal_id = winner.id
    event.status = EventStatus.DECIDED
    await notification_service.enqueue_winner_notification(
        db, event, winner.title, changed=was_decided
    )
    await db.commit()
    logger.info(
        "event_decided",
        event_id=event.id,
        winner_proposal_id=winner.id,
        changed=was_decided,
    )
    return await build_event_detail(db, event, member)
