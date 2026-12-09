from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import enforce_rate_limit, get_current_user, get_db
from app.models import User
from app.schemas.events import EventDetailResponse
from app.schemas.selection import (
    DecideEventRequest,
    EventModeRequest,
    PikucoSubmitRequest,
    VoteRequest,
)
from app.services import selection as selection_service

router = APIRouter(prefix="/api/events", tags=["selection"])


@router.post(
    "/{event_id}/mode",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def change_mode(
    event_id: UUID,
    payload: EventModeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await selection_service.change_selection_mode(db, event_id, payload, current_user)


@router.post(
    "/{event_id}/vote",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def vote(
    event_id: UUID,
    payload: VoteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await selection_service.cast_vote(db, event_id, payload, current_user)


@router.post(
    "/{event_id}/pikuco",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def submit_pikuco(
    event_id: UUID,
    payload: PikucoSubmitRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await selection_service.submit_pikuco(db, event_id, payload, current_user)


@router.post(
    "/{event_id}/decide",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def decide(
    event_id: UUID,
    payload: DecideEventRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await selection_service.decide_event(db, event_id, payload, current_user)
