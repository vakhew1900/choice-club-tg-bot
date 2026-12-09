from uuid import UUID
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.deps import (
    enforce_rate_limit,
    get_current_user,
    get_db,
    get_settings,
    require_room_admin,
    require_room_member,
)
from app.models import RoomMember, User
from app.schemas.events import (
    EventCreateRequest,
    EventDetailResponse,
    EventSummaryResponse,
    EventUpdateRequest,
    ProposalCreateRequest,
    ProposalResponse,
)
from app.services import events as event_service

router = APIRouter(tags=["events"])


@router.get(
    "/api/rooms/{room_id}/events",
    response_model=list[EventSummaryResponse],
    dependencies=[Depends(require_room_member)],
)
async def list_room_events(
    room_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[EventSummaryResponse]:
    return await event_service.list_room_events(db, room_id)


@router.post(
    "/api/rooms/{room_id}/events",
    response_model=EventDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
async def create_event(
    room_id: UUID,
    payload: EventCreateRequest,
    db: AsyncSession = Depends(get_db),
    member: RoomMember = Depends(require_room_admin),
    settings: Settings = Depends(get_settings),
) -> EventDetailResponse:
    return await event_service.create_event(db, room_id, payload, member, settings)


@router.get("/api/events/{event_id}", response_model=EventDetailResponse)
async def get_event(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventDetailResponse:
    return await event_service.get_event_detail(db, event_id, current_user)


@router.patch(
    "/api/events/{event_id}",
    response_model=EventDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def update_event(
    event_id: UUID,
    payload: EventUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> EventDetailResponse:
    return await event_service.update_event(db, event_id, payload, current_user, settings)


@router.delete(
    "/api/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(enforce_rate_limit)],
)
async def delete_event(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    await event_service.delete_event(db, event_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/api/events/{event_id}/proposals",
    response_model=ProposalResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
async def add_proposal(
    event_id: UUID,
    payload: ProposalCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProposalResponse:
    return await event_service.add_proposal(db, event_id, payload, current_user)


@router.delete(
    "/api/events/{event_id}/proposals/{proposal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(enforce_rate_limit)],
)
async def delete_proposal(
    event_id: UUID,
    proposal_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    await event_service.delete_proposal(db, event_id, proposal_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
