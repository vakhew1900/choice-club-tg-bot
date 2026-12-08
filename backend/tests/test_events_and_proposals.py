from datetime import datetime, timedelta, timezone
from httpx import AsyncClient

from app.constants import ErrorCode, EventStatus
from tests.conftest import dev_headers


async def _create_room_with_two_users(client: AsyncClient) -> tuple[int, dict[str, str], dict[str, str]]:
    alice = dev_headers(301, "Alice", "alice")
    bob = dev_headers(302, "Bob", "bob")
    created = await client.post("/api/rooms", json={"name": "Book Club"}, headers=alice)
    assert created.status_code == 201
    room = created.json()
    joined = await client.post(f"/api/rooms/join/{room['invite_token']}", headers=bob)
    assert joined.status_code == 200
    return room["id"], alice, bob


async def test_admin_creates_up_to_five_events_and_non_admin_forbidden(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    room_id, alice, bob = await _create_room_with_two_users(client)

    forbidden = await client.post(
        f"/api/rooms/{room_id}/events",
        json={"title": "Unauthorized Event"},
        headers=bob,
    )
    assert forbidden.status_code == 403

    for i in range(5):
        resp = await client.post(
            f"/api/rooms/{room_id}/events",
            json={"title": f"Meeting {i + 1}"},
            headers=alice,
        )
        assert resp.status_code == 201

    sixth = await client.post(
        f"/api/rooms/{room_id}/events",
        json={"title": "Meeting 6"},
        headers=alice,
    )
    assert sixth.status_code == 409
    assert sixth.json()["code"] == ErrorCode.EVENT_LIMIT_REACHED


async def test_proposals_enforce_user_limit_total_limit_and_text_caps(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    room_id, alice, bob = await _create_room_with_two_users(client)

    # Event title > 100 chars -> 422
    too_long_event = await client.post(
        f"/api/rooms/{room_id}/events",
        json={"title": "x" * 101},
        headers=alice,
    )
    assert too_long_event.status_code == 422

    # max_total_proposals > 100 -> 422
    over_cap = await client.post(
        f"/api/rooms/{room_id}/events",
        json={"title": "Over cap", "max_total_proposals": 101},
        headers=alice,
    )
    assert over_cap.status_code == 422

    ev = await client.post(
        f"/api/rooms/{room_id}/events",
        json={
            "title": "December Read",
            "max_proposals_per_user": 2,
            "max_total_proposals": 3,
        },
        headers=alice,
    )
    assert ev.status_code == 201
    event_id = ev.json()["id"]

    # Proposal title > 120 or comment > 300 -> 422
    bad_title = await client.post(
        f"/api/events/{event_id}/proposals",
        json={"title": "a" * 121},
        headers=alice,
    )
    assert bad_title.status_code == 422
    bad_comment = await client.post(
        f"/api/events/{event_id}/proposals",
        json={"title": "Valid", "comment": "c" * 301},
        headers=alice,
    )
    assert bad_comment.status_code == 422

    # Alice adds 2 proposals (reaches per-user limit)
    for title in ["Dune", "Hyperion"]:
        r = await client.post(
            f"/api/events/{event_id}/proposals",
            json={"title": title},
            headers=alice,
        )
        assert r.status_code == 201

    third_alice = await client.post(
        f"/api/events/{event_id}/proposals",
        json={"title": "Foundation"},
        headers=alice,
    )
    assert third_alice.status_code == 409
    assert third_alice.json()["code"] == ErrorCode.PROPOSAL_USER_LIMIT_REACHED

    # Bob adds 1 proposal -> reaches total limit (3)
    bob_first = await client.post(
        f"/api/events/{event_id}/proposals",
        json={"title": "Solaris", "comment": "Classic sci-fi"},
        headers=bob,
    )
    assert bob_first.status_code == 201

    bob_second = await client.post(
        f"/api/events/{event_id}/proposals",
        json={"title": "Blindsight"},
        headers=bob,
    )
    assert bob_second.status_code == 409
    assert bob_second.json()["code"] == ErrorCode.PROPOSAL_TOTAL_LIMIT_REACHED


async def test_proposal_delete_permissions_and_event_detail_participants(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    room_id, alice, bob = await _create_room_with_two_users(client)

    ev = await client.post(f"/api/rooms/{room_id}/events", json={"title": "Movie Night"}, headers=alice)
    event_id = ev.json()["id"]

    p_alice = await client.post(f"/api/events/{event_id}/proposals", json={"title": "Arrival"}, headers=alice)
    p_bob = await client.post(f"/api/events/{event_id}/proposals", json={"title": "Blade Runner"}, headers=bob)
    p_alice_id = p_alice.json()["id"]
    p_bob_id = p_bob.json()["id"]

    # Bob cannot delete Alice's proposal
    del_forbidden = await client.delete(f"/api/events/{event_id}/proposals/{p_alice_id}", headers=bob)
    assert del_forbidden.status_code == 403

    # Detail contains proposals with author names and all room participants
    detail = await client.get(f"/api/events/{event_id}", headers=bob)
    assert detail.status_code == 200
    body = detail.json()
    assert len(body["participants"]) == 2
    assert {p["first_name"] for p in body["participants"]} == {"Alice", "Bob"}
    assert all(p["has_voted"] is False and p["has_completed_pikuco"] is False for p in body["participants"])
    assert {p["author_name"] for p in body["proposals"]} == {"Alice", "Bob"}

    # Bob deletes own proposal
    del_own = await client.delete(f"/api/events/{event_id}/proposals/{p_bob_id}", headers=bob)
    assert del_own.status_code == 204

    # Admin deletes remaining proposal
    del_admin = await client.delete(f"/api/events/{event_id}/proposals/{p_alice_id}", headers=alice)
    assert del_admin.status_code == 204


async def test_admin_sets_updates_clears_schedule_and_creates_direct_decided_event(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    room_id, alice, _ = await _create_room_with_two_users(client)

    ev = await client.post(f"/api/rooms/{room_id}/events", json={"title": "Scheduled Event"}, headers=alice)
    event_id = ev.json()["id"]

    dt = (datetime.now(timezone.utc) + timedelta(days=5)).replace(microsecond=0)
    patched = await client.patch(
        f"/api/events/{event_id}",
        json={"scheduled_at": dt.isoformat(), "timezone": "Europe/Moscow"},
        headers=alice,
    )
    assert patched.status_code == 200
    assert patched.json()["timezone"] == "Europe/Moscow"
    assert patched.json()["scheduled_at"] is not None

    # Patch title only without touching scheduled_at
    patched_title = await client.patch(
        f"/api/events/{event_id}",
        json={"title": "Renamed Event"},
        headers=alice,
    )
    assert patched_title.status_code == 200
    assert patched_title.json()["scheduled_at"] is not None

    # Clear scheduled_at explicitly
    cleared = await client.patch(
        f"/api/events/{event_id}",
        json={"scheduled_at": None},
        headers=alice,
    )
    assert cleared.status_code == 200
    assert cleared.json()["scheduled_at"] is None

    # Direct admin decision at event creation time
    direct = await client.post(
        f"/api/rooms/{room_id}/events",
        json={"title": "Special Screening", "direct_winner_title": "Interstellar"},
        headers=alice,
    )
    assert direct.status_code == 201
    direct_body = direct.json()
    assert direct_body["status"] == EventStatus.DECIDED
    assert direct_body["winner_title"] == "Interstellar"
    assert direct_body["winner_proposal_id"] is not None
