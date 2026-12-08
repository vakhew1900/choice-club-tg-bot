from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RoomMember


async def get_member(db: AsyncSession, room_id: int, user_id: int) -> RoomMember | None:
    result = await db.execute(
        select(RoomMember).where(
            RoomMember.room_id == room_id,
            RoomMember.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()
