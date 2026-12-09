from uuid import UUID
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.config import Settings
from app.constants import ErrorCode, EventStatus, RoomRole
from app.db import Base
from app.main import create_app
from app.models import Event, Proposal, Vote
from tests.conftest import dev_headers


async def test_create_room_and_enforce_admin_limit(app_with_client: tuple[object, AsyncClient]) -> None:
    _, client = app_with_client
    alice = dev_headers(101, "Alice")

    for i in range(3):
        resp = await client.post("/api/rooms", json={"name": f"Club {i + 1}"}, headers=alice)
        assert resp.status_code == 201
        data = resp.json()
        assert data["my_role"] == RoomRole.ADMIN
        assert data["invite_token"]

    fourth = await client.post("/api/rooms", json={"name": "Club 4"}, headers=alice)
    assert fourth.status_code == 409
    assert fourth.json()["code"] == ErrorCode.ADMIN_ROOM_LIMIT_REACHED


async def test_invite_join_and_rotate_invalidates_old_token(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    alice = dev_headers(101, "Alice")
    bob = dev_headers(102, "Bob")
    carol = dev_headers(103, "Carol")

    created = await client.post("/api/rooms", json={"name": "Sci-Fi Club"}, headers=alice)
    room_id = created.json()["id"]
    old_token = created.json()["invite_token"]

    join_bob = await client.post(f"/api/rooms/join/{old_token}", headers=bob)
    assert join_bob.status_code == 200
    assert join_bob.json()["my_role"] == RoomRole.MEMBER

    rotate = await client.post(f"/api/rooms/{room_id}/invite/rotate", headers=alice)
    assert rotate.status_code == 200
    new_token = rotate.json()["invite_token"]
    assert new_token != old_token

    join_old = await client.post(f"/api/rooms/join/{old_token}", headers=carol)
    assert join_old.status_code == 404

    join_new = await client.post(f"/api/rooms/join/{new_token}", headers=carol)
    assert join_new.status_code == 200


async def test_sole_admin_lockout_and_quota_release_after_handoff(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    alice = dev_headers(101, "Alice")
    bob = dev_headers(102, "Bob")

    rooms = []
    for i in range(3):
        r = await client.post("/api/rooms", json={"name": f"Room {i + 1}"}, headers=alice)
        assert r.status_code == 201
        rooms.append(r.json())

    room1 = rooms[0]
    room1_id = room1["id"]

    # Sole admin cannot leave
    leave_blocked = await client.post(f"/api/rooms/{room1_id}/leave", headers=alice)
    assert leave_blocked.status_code == 409
    assert leave_blocked.json()["code"] == ErrorCode.LAST_ADMIN_CANNOT_LEAVE

    # Get Alice's internal user_id from room detail
    detail = await client.get(f"/api/rooms/{room1_id}", headers=alice)
    alice_user_id = detail.json()["members"][0]["user_id"]

    # Sole admin cannot self-demote
    demote_blocked = await client.patch(
        f"/api/rooms/{room1_id}/members/{alice_user_id}/role",
        json={"role": RoomRole.MEMBER},
        headers=alice,
    )
    assert demote_blocked.status_code == 409
    assert demote_blocked.json()["code"] == ErrorCode.LAST_ADMIN_CANNOT_LEAVE

    # Bob joins, Alice promotes Bob to admin, then Alice leaves -> frees admin slot!
    await client.post(f"/api/rooms/join/{room1['invite_token']}", headers=bob)
    detail_after_join = await client.get(f"/api/rooms/{room1_id}", headers=alice)
    bob_user_id = next(m["user_id"] for m in detail_after_join.json()["members"] if m["user_id"] != alice_user_id)

    promote = await client.patch(
        f"/api/rooms/{room1_id}/members/{bob_user_id}/role",
        json={"role": RoomRole.ADMIN},
        headers=alice,
    )
    assert promote.status_code == 200

    leave_ok = await client.post(f"/api/rooms/{room1_id}/leave", headers=alice)
    assert leave_ok.status_code == 204

    # Alice can now create a new room (slot freed)
    new_room = await client.post("/api/rooms", json={"name": "Room 4 After Handoff"}, headers=alice)
    assert new_room.status_code == 201


async def test_kick_member_preserves_historical_proposals_and_votes(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    app, client = app_with_client
    alice = dev_headers(101, "Alice")
    bob = dev_headers(102, "Bob")

    created = await client.post("/api/rooms", json={"name": "History Room"}, headers=alice)
    room_id = created.json()["id"]
    token = created.json()["invite_token"]

    await client.post(f"/api/rooms/join/{token}", headers=bob)
    detail = await client.get(f"/api/rooms/{room_id}", headers=alice)
    members = detail.json()["members"]
    alice_id = next(m["user_id"] for m in members if m["first_name"] == "Alice")
    bob_id = next(m["user_id"] for m in members if m["first_name"] == "Bob")

    # Seed historical event, proposal and vote authored by Bob
    async with app.state.session_maker() as session:
        event = Event(
            room_id=UUID(room_id),
            created_by=UUID(alice_id),
            title="Past Meeting",
            status=EventStatus.DECIDED,
            max_proposals_per_user=2,
            max_total_proposals=20,
        )
        session.add(event)
        await session.flush()
        proposal = Proposal(event_id=event.id, author_id=UUID(bob_id), title="Dune")
        session.add(proposal)
        await session.flush()
        event.winner_proposal_id = proposal.id
        vote = Vote(event_id=event.id, user_id=UUID(bob_id), proposal_id=proposal.id)
        session.add(vote)
        await session.commit()
        proposal_id = proposal.id
        vote_id = vote.id

    # Kick Bob and rotate invite link
    kick = await client.delete(f"/api/rooms/{room_id}/members/{bob_id}", headers=alice)
    assert kick.status_code == 204
    await client.post(f"/api/rooms/{room_id}/invite/rotate", headers=alice)

    # Bob cannot rejoin with old link
    rejoin_old = await client.post(f"/api/rooms/join/{token}", headers=bob)
    assert rejoin_old.status_code == 404

    # Historical proposal and vote remain intact
    async with app.state.session_maker() as session:
        kept_proposal = (await session.execute(select(Proposal).where(Proposal.id == proposal_id))).scalar_one_or_none()
        kept_vote = (await session.execute(select(Vote).where(Vote.id == vote_id))).scalar_one_or_none()
        assert kept_proposal is not None
        assert kept_vote is not None


async def test_room_member_limit_returns_409() -> None:
    settings = Settings(
        _env_file=None,
        env="dev",
        dev_auth_bypass=True,
        database_url="sqlite+aiosqlite:///:memory:",
        max_room_members=2,
        rate_limit_per_minute=100,
    )
    app = create_app(settings=settings, start_background_tasks=False)
    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            created = await client.post("/api/rooms", json={"name": "Small Room"}, headers=dev_headers(201))
            token = created.json()["invite_token"]

            second = await client.post(f"/api/rooms/join/{token}", headers=dev_headers(202))
            assert second.status_code == 200

            third = await client.post(f"/api/rooms/join/{token}", headers=dev_headers(203))
            assert third.status_code == 409
            assert third.json()["code"] == ErrorCode.ROOM_MEMBER_LIMIT_REACHED
    finally:
        await app.state.engine.dispose()
