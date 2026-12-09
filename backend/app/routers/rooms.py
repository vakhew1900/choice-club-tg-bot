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
from app.schemas.rooms import (
    InviteTokenResponse,
    MemberRoleUpdateRequest,
    RoomCreateRequest,
    RoomDetailResponse,
    RoomsListResponse,
    RoomUpdateRequest,
)
from app.services import rooms as room_service

router = APIRouter(prefix="/api/rooms", tags=["rooms"])


@router.get("", response_model=RoomsListResponse)
async def list_rooms(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> RoomsListResponse:
    return await room_service.list_user_rooms(db, current_user, settings)


@router.post(
    "",
    response_model=RoomDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
async def create_room(
    payload: RoomCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> RoomDetailResponse:
    return await room_service.create_room(db, current_user, payload.name, settings)


@router.post(
    "/join/{invite_token}",
    response_model=RoomDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def join_room(
    invite_token: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> RoomDetailResponse:
    return await room_service.join_room_by_token_detail(db, current_user, invite_token, settings)


@router.get("/{room_id}", response_model=RoomDetailResponse)
async def get_room(
    room_id: UUID,
    db: AsyncSession = Depends(get_db),
    member: RoomMember = Depends(require_room_member),
    settings: Settings = Depends(get_settings),
) -> RoomDetailResponse:
    return await room_service.get_room_detail(db, room_id, member, settings)


@router.patch(
    "/{room_id}",
    response_model=RoomDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def update_room(
    room_id: UUID,
    payload: RoomUpdateRequest,
    db: AsyncSession = Depends(get_db),
    member: RoomMember = Depends(require_room_admin),
    settings: Settings = Depends(get_settings),
) -> RoomDetailResponse:
    return await room_service.update_room(db, room_id, payload.name, member, settings)


@router.delete(
    "/{room_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(enforce_rate_limit), Depends(require_room_admin)],
)
async def delete_room(
    room_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> Response:
    await room_service.delete_room(db, room_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{room_id}/invite/rotate",
    response_model=InviteTokenResponse,
    dependencies=[Depends(enforce_rate_limit), Depends(require_room_admin)],
)
async def rotate_invite(
    room_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> InviteTokenResponse:
    return await room_service.rotate_invite_token(db, room_id)


@router.post(
    "/{room_id}/leave",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(enforce_rate_limit)],
)
async def leave_room(
    room_id: UUID,
    db: AsyncSession = Depends(get_db),
    member: RoomMember = Depends(require_room_member),
) -> Response:
    await room_service.leave_room(db, room_id, member)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/{room_id}/members/{user_id}/role",
    response_model=RoomDetailResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
async def update_member_role(
    room_id: UUID,
    user_id: UUID,
    payload: MemberRoleUpdateRequest,
    db: AsyncSession = Depends(get_db),
    actor_member: RoomMember = Depends(require_room_admin),
    settings: Settings = Depends(get_settings),
) -> RoomDetailResponse:
    return await room_service.update_member_role(
        db,
        room_id=room_id,
        target_user_id=user_id,
        new_role=payload.role,
        actor_member=actor_member,
        settings=settings,
    )


@router.delete(
    "/{room_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(enforce_rate_limit)],
)
async def kick_member(
    room_id: UUID,
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    actor_member: RoomMember = Depends(require_room_admin),
) -> Response:
    await room_service.kick_member(
        db,
        room_id=room_id,
        target_user_id=user_id,
        actor_member=actor_member,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
