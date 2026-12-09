import secrets
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.constants import ErrorCode, RoomRole
from app.errors import AppError
from app.logging import get_logger
from app.models import Room, RoomMember, User
from app.repositories import rooms as room_repo
from app.schemas.rooms import (
    InviteTokenResponse,
    RoomDetailResponse,
    RoomMemberResponse,
    RoomsListResponse,
    RoomSummaryResponse,
)

logger = get_logger(__name__)


def _generate_invite_token() -> str:
    return secrets.token_urlsafe(16)


async def _build_room_detail(
    db: AsyncSession,
    room: Room,
    my_role: RoomRole,
    settings: Settings,
) -> RoomDetailResponse:
    member_rows = await room_repo.list_room_members_with_users(db, room.id)
    event_count = await room_repo.count_room_events(db, room.id)
    members = [
        RoomMemberResponse(
            user_id=user.id,
            telegram_id=user.telegram_id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            role=RoomRole(member.role),
            joined_at=member.joined_at,
        )
        for member, user in member_rows
    ]
    return RoomDetailResponse(
        id=room.id,
        name=room.name,
        my_role=my_role,
        invite_token=room.invite_token if my_role == RoomRole.ADMIN else None,
        member_count=len(members),
        event_count=event_count,
        max_members=settings.max_room_members,
        max_events=settings.max_events_per_room,
        members=members,
        created_at=room.created_at,
    )


async def list_user_rooms(
    db: AsyncSession,
    user: User,
    settings: Settings,
) -> RoomsListResponse:
    rows = await room_repo.list_user_rooms_with_stats(db, user.id)
    admin_count = sum(1 for _, role, _, _ in rows if role == RoomRole.ADMIN)
    return RoomsListResponse(
        rooms=[
            RoomSummaryResponse(
                id=room.id,
                name=room.name,
                my_role=RoomRole(role),
                member_count=member_count,
                event_count=event_count,
                created_at=room.created_at,
            )
            for room, role, member_count, event_count in rows
        ],
        admin_rooms_count=admin_count,
        max_admin_rooms=settings.max_admin_rooms,
        member_rooms_count=len(rows),
        max_member_rooms=settings.max_member_rooms,
    )


async def create_room(
    db: AsyncSession,
    user: User,
    name: str,
    settings: Settings,
) -> RoomDetailResponse:
    admin_count = await room_repo.count_user_admin_rooms(db, user.id)
    if admin_count >= settings.max_admin_rooms:
        logger.warning("limit_exceeded", limit="max_admin_rooms", user_id=user.id, current=admin_count)
        raise AppError(
            409,
            ErrorCode.ADMIN_ROOM_LIMIT_REACHED,
            f"Admin room limit reached ({settings.max_admin_rooms}).",
        )

    member_count = await room_repo.count_user_member_rooms(db, user.id)
    if member_count >= settings.max_member_rooms:
        logger.warning("limit_exceeded", limit="max_member_rooms", user_id=user.id, current=member_count)
        raise AppError(
            409,
            ErrorCode.MEMBER_ROOM_LIMIT_REACHED,
            f"Joined room limit reached ({settings.max_member_rooms}).",
        )

    room, _ = await room_repo.create_room_with_admin(
        db,
        name=name,
        invite_token=_generate_invite_token(),
        creator_id=user.id,
    )
    await db.commit()
    logger.info("room_created", room_id=room.id, user_id=user.id)
    return await _build_room_detail(db, room, RoomRole.ADMIN, settings)


async def get_room_detail(
    db: AsyncSession,
    room_id: UUID,
    member: RoomMember,
    settings: Settings,
) -> RoomDetailResponse:
    room = await room_repo.get_room_by_id(db, room_id)
    if room is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Room not found.")
    return await _build_room_detail(db, room, RoomRole(member.role), settings)


async def update_room(
    db: AsyncSession,
    room_id: UUID,
    name: str,
    member: RoomMember,
    settings: Settings,
) -> RoomDetailResponse:
    room = await room_repo.get_room_by_id(db, room_id)
    if room is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Room not found.")
    room.name = name
    await db.commit()
    return await _build_room_detail(db, room, RoomRole(member.role), settings)


async def delete_room(db: AsyncSession, room_id: UUID) -> None:
    room = await room_repo.get_room_by_id(db, room_id)
    if room is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Room not found.")
    await room_repo.delete_room(db, room)
    await db.commit()
    logger.info("room_deleted", room_id=room_id)


async def join_room_by_token(
    db: AsyncSession,
    user: User,
    invite_token: str,
    settings: Settings,
) -> Room:
    room = await room_repo.get_room_by_invite_token(db, invite_token)
    if room is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Invite link is invalid or expired.")

    existing = await room_repo.get_member(db, room.id, user.id)
    if existing is not None:
        return room

    user_rooms = await room_repo.count_user_member_rooms(db, user.id)
    if user_rooms >= settings.max_member_rooms:
        logger.warning("limit_exceeded", limit="max_member_rooms", user_id=user.id, current=user_rooms)
        raise AppError(
            409,
            ErrorCode.MEMBER_ROOM_LIMIT_REACHED,
            f"Joined room limit reached ({settings.max_member_rooms}).",
        )

    current_members = await room_repo.count_room_members(db, room.id)
    if current_members >= settings.max_room_members:
        logger.warning(
            "limit_exceeded",
            limit="max_room_members",
            room_id=room.id,
            current=current_members,
        )
        raise AppError(
            409,
            ErrorCode.ROOM_MEMBER_LIMIT_REACHED,
            f"Room member limit reached ({settings.max_room_members}).",
        )

    await room_repo.add_member(db, room_id=room.id, user_id=user.id, role=RoomRole.MEMBER)
    await db.commit()
    logger.info("room_joined", room_id=room.id, user_id=user.id)
    return room


async def join_room_by_token_detail(
    db: AsyncSession,
    user: User,
    invite_token: str,
    settings: Settings,
) -> RoomDetailResponse:
    room = await join_room_by_token(db, user, invite_token, settings)
    member = await room_repo.get_member(db, room.id, user.id)
    role = RoomRole(member.role) if member is not None else RoomRole.MEMBER
    return await _build_room_detail(db, room, role, settings)


async def rotate_invite_token(db: AsyncSession, room_id: UUID) -> InviteTokenResponse:
    room = await room_repo.get_room_by_id(db, room_id)
    if room is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Room not found.")
    room.invite_token = _generate_invite_token()
    await db.commit()
    logger.info("invite_token_rotated", room_id=room_id)
    return InviteTokenResponse(invite_token=room.invite_token)


async def leave_room(db: AsyncSession, room_id: UUID, member: RoomMember) -> None:
    if member.role == RoomRole.ADMIN:
        admin_count = await room_repo.count_room_admins(db, room_id)
        if admin_count <= 1:
            raise AppError(
                409,
                ErrorCode.LAST_ADMIN_CANNOT_LEAVE,
                "Assign another admin or delete the room before leaving.",
            )
    await room_repo.remove_member(db, member)
    await db.commit()
    logger.info("room_left", room_id=room_id, user_id=member.user_id)


async def update_member_role(
    db: AsyncSession,
    room_id: UUID,
    target_user_id: UUID,
    new_role: RoomRole,
    actor_member: RoomMember,
    settings: Settings,
) -> RoomDetailResponse:
    target = await room_repo.get_member(db, room_id, target_user_id)
    if target is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Member not found in room.")

    if target.role == RoomRole.ADMIN and new_role == RoomRole.MEMBER:
        admin_count = await room_repo.count_room_admins(db, room_id)
        if admin_count <= 1:
            raise AppError(
                409,
                ErrorCode.LAST_ADMIN_CANNOT_LEAVE,
                "Cannot demote the last remaining admin.",
            )

    target.role = new_role
    await db.commit()
    room = await room_repo.get_room_by_id(db, room_id)
    if room is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Room not found.")
    my_role = new_role if target.user_id == actor_member.user_id else RoomRole(actor_member.role)
    return await _build_room_detail(db, room, my_role, settings)


async def kick_member(
    db: AsyncSession,
    room_id: UUID,
    target_user_id: UUID,
    actor_member: RoomMember,
) -> None:
    target = await room_repo.get_member(db, room_id, target_user_id)
    if target is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Member not found in room.")

    if target.role == RoomRole.ADMIN:
        admin_count = await room_repo.count_room_admins(db, room_id)
        if admin_count <= 1:
            raise AppError(
                409,
                ErrorCode.LAST_ADMIN_CANNOT_LEAVE,
                "Cannot remove the last remaining admin.",
            )

    await room_repo.remove_member(db, target)
    await db.commit()
    logger.info("member_kicked", room_id=room_id, target_user_id=target_user_id, by_user_id=actor_member.user_id)
