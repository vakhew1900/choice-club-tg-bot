from uuid import UUID
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import RoomRole
from app.models import Event, Room, RoomMember, User


async def get_member(db: AsyncSession, room_id: UUID, user_id: UUID) -> RoomMember | None:
    result = await db.execute(
        select(RoomMember).where(
            RoomMember.room_id == room_id,
            RoomMember.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def get_room_by_id(db: AsyncSession, room_id: UUID) -> Room | None:
    result = await db.execute(select(Room).where(Room.id == room_id))
    return result.scalar_one_or_none()


async def get_room_by_invite_token(db: AsyncSession, invite_token: str) -> Room | None:
    result = await db.execute(select(Room).where(Room.invite_token == invite_token))
    return result.scalar_one_or_none()


async def count_user_admin_rooms(db: AsyncSession, user_id: UUID) -> int:
    result = await db.execute(
        select(func.count(RoomMember.id)).where(
            RoomMember.user_id == user_id,
            RoomMember.role == RoomRole.ADMIN,
        )
    )
    return int(result.scalar_one())


async def count_user_member_rooms(db: AsyncSession, user_id: UUID) -> int:
    result = await db.execute(
        select(func.count(RoomMember.id)).where(RoomMember.user_id == user_id)
    )
    return int(result.scalar_one())


async def count_room_members(db: AsyncSession, room_id: UUID) -> int:
    result = await db.execute(
        select(func.count(RoomMember.id)).where(RoomMember.room_id == room_id)
    )
    return int(result.scalar_one())


async def count_room_admins(db: AsyncSession, room_id: UUID) -> int:
    result = await db.execute(
        select(func.count(RoomMember.id)).where(
            RoomMember.room_id == room_id,
            RoomMember.role == RoomRole.ADMIN,
        )
    )
    return int(result.scalar_one())


async def count_room_events(db: AsyncSession, room_id: UUID) -> int:
    result = await db.execute(
        select(func.count(Event.id)).where(Event.room_id == room_id)
    )
    return int(result.scalar_one())


async def list_user_rooms_with_stats(
    db: AsyncSession, user_id: UUID
) -> list[tuple[Room, str, int, int]]:
    member_count_sq = (
        select(RoomMember.room_id, func.count(RoomMember.id).label("member_count"))
        .group_by(RoomMember.room_id)
        .subquery()
    )
    event_count_sq = (
        select(Event.room_id, func.count(Event.id).label("event_count"))
        .group_by(Event.room_id)
        .subquery()
    )
    stmt = (
        select(
            Room,
            RoomMember.role,
            func.coalesce(member_count_sq.c.member_count, 0),
            func.coalesce(event_count_sq.c.event_count, 0),
        )
        .join(RoomMember, RoomMember.room_id == Room.id)
        .outerjoin(member_count_sq, member_count_sq.c.room_id == Room.id)
        .outerjoin(event_count_sq, event_count_sq.c.room_id == Room.id)
        .where(RoomMember.user_id == user_id)
        .order_by(Room.created_at.desc(), Room.id.desc())
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], str(row[1]), int(row[2]), int(row[3])) for row in rows]


async def list_room_members_with_users(
    db: AsyncSession, room_id: UUID
) -> list[tuple[RoomMember, User]]:
    stmt = (
        select(RoomMember, User)
        .join(User, User.id == RoomMember.user_id)
        .where(RoomMember.room_id == room_id)
        .order_by(RoomMember.joined_at.asc(), RoomMember.id.asc())
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1]) for row in rows]


async def create_room_with_admin(
    db: AsyncSession,
    *,
    name: str,
    invite_token: str,
    creator_id: UUID,
) -> tuple[Room, RoomMember]:
    room = Room(name=name, invite_token=invite_token, created_by=creator_id)
    db.add(room)
    await db.flush()
    member = RoomMember(room_id=room.id, user_id=creator_id, role=RoomRole.ADMIN)
    db.add(member)
    await db.flush()
    return room, member


async def add_member(
    db: AsyncSession,
    *,
    room_id: UUID,
    user_id: UUID,
    role: str = RoomRole.MEMBER,
) -> RoomMember:
    member = RoomMember(room_id=room_id, user_id=user_id, role=role)
    db.add(member)
    await db.flush()
    return member


async def remove_member(db: AsyncSession, member: RoomMember) -> None:
    await db.delete(member)
    await db.flush()


async def delete_room(db: AsyncSession, room: Room) -> None:
    await db.execute(
        update(Event).where(Event.room_id == room.id).values(winner_proposal_id=None)
    )
    await db.flush()
    await db.delete(room)
    await db.flush()
