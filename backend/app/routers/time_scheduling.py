from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import enforce_rate_limit, get_current_user, get_db
from app.models import User
from app.schemas.events import EventDetailResponse
from app.schemas.time_scheduling import (
    EventScheduleRequest,
    TimeAvailabilityCreateRequest,
    TimeConfigRequest,
    TimeModeRequest,
    TimeVoteRequest,
)
from app.services import time_scheduling as time_service

router = APIRouter(prefix="/api/events", tags=["time"])


@router.put(
    "/{event_id}/time/config",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def update_time_config(
    event_id: UUID,
    payload: TimeConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await time_service.update_time_config(db, event_id, payload, current_user)


@router.post(
    "/{event_id}/time/availabilities",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def add_time_availability(
    event_id: UUID,
    payload: TimeAvailabilityCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await time_service.add_time_availability(db, event_id, payload, current_user)


@router.delete(
    "/{event_id}/time/availabilities/{availability_id}",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def delete_time_availability(
    event_id: UUID,
    availability_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await time_service.delete_time_availability(db, event_id, availability_id, current_user)


@router.post(
    "/{event_id}/time/mode",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def change_time_mode(
    event_id: UUID,
    payload: TimeModeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await time_service.change_time_mode(db, event_id, payload, current_user)


@router.post(
    "/{event_id}/time/vote",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def cast_time_vote(
    event_id: UUID,
    payload: TimeVoteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await time_service.cast_time_vote(db, event_id, payload, current_user)


@router.post(
    "/{event_id}/time/schedule",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def schedule_event_time(
    event_id: UUID,
    payload: EventScheduleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await time_service.schedule_event_time(db, event_id, payload, current_user)
