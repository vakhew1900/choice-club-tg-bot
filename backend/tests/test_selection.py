from uuid import UUID
from httpx import AsyncClient

from app.constants import ErrorCode, EventStatus, SelectionMode
from app.ids import new_uuid
from tests.conftest import dev_headers


async def _setup_event_with_proposals(
    client: AsyncClient,
    titles: list[str],
) -> tuple[str, list[str], dict[str, str], dict[str, str]]:
    alice = dev_headers(401, "Alice", "alice")
    bob = dev_headers(402, "Bob", "bob")

    room = (await client.post("/api/rooms", json={"name": "Club"}, headers=alice)).json()
    await client.post(f"/api/rooms/join/{room['invite_token']}", headers=bob)

    ev = (
        await client.post(
            f"/api/rooms/{room['id']}/events",
            json={"title": "Next Pick", "max_proposals_per_user": 10},
            headers=alice,
        )
    ).json()

    proposal_ids: list[int] = []
    for title in titles:
        p = (await client.post(f"/api/events/{ev['id']}/proposals", json={"title": title}, headers=alice)).json()
        proposal_ids.append(p["id"])
    return ev["id"], proposal_ids, alice, bob


async def test_cannot_start_selection_with_fewer_than_two_proposals(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    event_id, _, alice, _ = await _setup_event_with_proposals(client, ["Only One"])

    resp = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.VOTING},
        headers=alice,
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == ErrorCode.NOT_ENOUGH_PROPOSALS


async def test_voting_change_vote_privacy_and_mode_switch_clears_votes(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    event_id, [p1, p2], alice, bob = await _setup_event_with_proposals(client, ["Dune", "Solaris"])

    start = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.VOTING},
        headers=alice,
    )
    assert start.status_code == 200
    assert start.json()["status"] == EventStatus.SELECTING
    assert start.json()["selection_mode"] == SelectionMode.VOTING

    # Alice votes p1, then changes vote to p2; Bob votes p1
    v1 = await client.post(f"/api/events/{event_id}/vote", json={"proposal_id": p1}, headers=alice)
    assert v1.status_code == 200
    assert v1.json()["my_vote_proposal_id"] == p1

    v2 = await client.post(f"/api/events/{event_id}/vote", json={"proposal_id": p2}, headers=alice)
    assert v2.status_code == 200
    assert v2.json()["my_vote_proposal_id"] == p2

    v_bob = await client.post(f"/api/events/{event_id}/vote", json={"proposal_id": p1}, headers=bob)
    assert v_bob.status_code == 200
    detail = v_bob.json()

    counts = {p["id"]: p["vote_count"] for p in detail["proposals"]}
    assert counts == {p1: 1, p2: 1}
    assert all(part["has_voted"] is True for part in detail["participants"])
    # Individual voter choices are never exposed on participants or proposals
    for part in detail["participants"]:
        assert "proposal_id" not in part
        assert "vote_proposal_id" not in part
    for prop in detail["proposals"]:
        assert "voters" not in prop

    # Switching mode to pikuco clears existing votes
    switched = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.PIKUCO},
        headers=alice,
    )
    assert switched.status_code == 200
    sw_body = switched.json()
    assert sw_body["selection_mode"] == SelectionMode.PIKUCO
    assert all(p["vote_count"] == 0 for p in sw_body["proposals"])
    assert all(part["has_voted"] is False for part in sw_body["participants"])


async def test_pikuco_submission_tampering_overwrite_and_tiebreaker(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    event_id, [p1, p2, p3], alice, bob = await _setup_event_with_proposals(
        client, ["Dune", "Solaris", "Hyperion"]
    )

    await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.PIKUCO},
        headers=alice,
    )

    # Foreign proposal ID rejected with 400
    tampered = await client.post(
        f"/api/events/{event_id}/pikuco",
        json={"winner_proposal_id": p1, "scores": {str(p1): 2, str(new_uuid()): 1}},
        headers=alice,
    )
    assert tampered.status_code == 400
    assert tampered.json()["code"] == ErrorCode.INVALID_PROPOSAL

    # Alice submits initial result, then overwrites it
    first_sub = await client.post(
        f"/api/events/{event_id}/pikuco",
        json={"winner_proposal_id": p3, "scores": {str(p3): 2, str(p1): 0, str(p2): 0}},
        headers=alice,
    )
    assert first_sub.status_code == 200

    overwrite = await client.post(
        f"/api/events/{event_id}/pikuco",
        json={"winner_proposal_id": p1, "scores": {str(p1): 2, str(p2): 1, str(p3): 0}},
        headers=alice,
    )
    assert overwrite.status_code == 200

    # Bob submits result giving p2 same total_wins (2) as p1, and p2 has 1 first place vs p1's 1 first place,
    # Wait: let's test tie-breaker where p2 has 2 total wins + 1 first place, and p3 has 2 total wins + 0 first places!
    bob_sub = await client.post(
        f"/api/events/{event_id}/pikuco",
        json={"winner_proposal_id": p2, "scores": {str(p2): 1, str(p3): 2, str(p1): 0}},
        headers=bob,
    )
    assert bob_sub.status_code == 200
    lb = bob_sub.json()["pikuco_leaderboard"]
    # Totals: p1=2 wins (1 first), p2=2 wins (1 first), p3=2 wins (0 first)
    assert lb[0]["proposal_id"] == p1
    assert lb[1]["proposal_id"] == p2
    assert lb[2]["proposal_id"] == p3
    assert lb[2]["total_wins"] == 2
    assert lb[2]["first_places"] == 0
    assert all(part["has_completed_pikuco"] is True for part in bob_sub.json()["participants"])


async def test_decide_by_proposal_and_direct_title_locks_event(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    _, client = app_with_client
    event_id, [p1, p2], alice, bob = await _setup_event_with_proposals(client, ["Dune", "Arrival"])

    # Wheel mode -> decide by proposal_id
    await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.WHEEL},
        headers=alice,
    )
    decided = await client.post(
        f"/api/events/{event_id}/decide",
        json={"winner_proposal_id": p2},
        headers=alice,
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == EventStatus.DECIDED
    assert decided.json()["winner_proposal_id"] == p2
    assert decided.json()["winner_title"] == "Arrival"

    # Post-decision mutations return 409
    assert (
        await client.post(f"/api/events/{event_id}/proposals", json={"title": "Late"}, headers=bob)
    ).status_code == 409
    assert (
        await client.post(f"/api/events/{event_id}/vote", json={"proposal_id": p1}, headers=bob)
    ).status_code == 409
    assert (
        await client.post(
            f"/api/events/{event_id}/pikuco",
            json={"winner_proposal_id": p1, "scores": {str(p1): 1}},
            headers=bob,
        )
    ).status_code == 409

    # Direct admin decision on a collecting event with 0 proposals
    room_id = decided.json()["room_id"]
    ev2 = (await client.post(f"/api/rooms/{room_id}/events", json={"title": "Quick Pick"}, headers=alice)).json()
    direct_decide = await client.post(
        f"/api/events/{ev2['id']}/decide",
        json={"direct_winner_title": "The Matrix"},
        headers=alice,
    )
    assert direct_decide.status_code == 200
    assert direct_decide.json()["status"] == EventStatus.DECIDED
    assert direct_decide.json()["winner_title"] == "The Matrix"


async def test_admin_can_change_winner_or_reopen_decided_event_with_notifications(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    app, client = app_with_client
    event_id, [p1, p2], alice, bob = await _setup_event_with_proposals(client, ["Dune", "Arrival"])

    # Initial decision: p1
    first = await client.post(
        f"/api/events/{event_id}/decide",
        json={"winner_proposal_id": p1},
        headers=alice,
    )
    assert first.status_code == 200
    assert first.json()["winner_title"] == "Dune"

    # Non-admin cannot change decision
    bob_try = await client.post(
        f"/api/events/{event_id}/decide",
        json={"winner_proposal_id": p2},
        headers=bob,
    )
    assert bob_try.status_code == 403

    # Admin changes decision to p2 -> status stays decided, winner updated
    changed = await client.post(
        f"/api/events/{event_id}/decide",
        json={"winner_proposal_id": p2},
        headers=alice,
    )
    assert changed.status_code == 200
    assert changed.json()["status"] == EventStatus.DECIDED
    assert changed.json()["winner_proposal_id"] == p2
    assert changed.json()["winner_title"] == "Arrival"

    # Admin reopens event back to collecting -> winner cleared, new proposals allowed
    reopened = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.COLLECTING, "selection_mode": None},
        headers=alice,
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == EventStatus.COLLECTING
    assert reopened.json()["winner_proposal_id"] is None
    assert reopened.json()["winner_title"] is None

    added = await client.post(
        f"/api/events/{event_id}/proposals",
        json={"title": "Solaris"},
        headers=bob,
    )
    assert added.status_code == 201

    # Verify notifications queued: winner_decided, winner_changed, selection_reopened
    from sqlalchemy import select
    from app.constants import NotificationKind
    from app.models import ScheduledNotification

    async with app.state.session_maker() as session:
        rows = list(
            (
                await session.execute(
                    select(ScheduledNotification)
                    .where(ScheduledNotification.event_id == UUID(event_id))
                    .order_by(ScheduledNotification.id.asc())
                )
            )
            .scalars()
            .all()
        )
    assert [r.kind for r in rows] == [
        NotificationKind.WINNER_DECIDED,
        NotificationKind.WINNER_CHANGED,
        NotificationKind.SELECTION_REOPENED,
    ]


async def test_starting_and_switching_selection_queues_notification_once_per_change(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    from sqlalchemy import select
    from app.constants import NotificationKind
    from app.models import ScheduledNotification

    app, client = app_with_client
    event_id, _, alice, _ = await _setup_event_with_proposals(client, ["Dune", "Arrival"])

    # Start voting -> queues SELECTION_STARTED(voting)
    resp1 = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.VOTING},
        headers=alice,
    )
    assert resp1.status_code == 200

    # Repeating the same mode does NOT queue a duplicate notification
    resp_dup = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.VOTING},
        headers=alice,
    )
    assert resp_dup.status_code == 200

    # Switching mode to pikuco -> queues SELECTION_STARTED(pikuco)
    resp2 = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.SELECTING, "selection_mode": SelectionMode.PIKUCO},
        headers=alice,
    )
    assert resp2.status_code == 200

    # Returning to collecting -> does NOT queue SELECTION_STARTED
    resp3 = await client.post(
        f"/api/events/{event_id}/mode",
        json={"status": EventStatus.COLLECTING, "selection_mode": None},
        headers=alice,
    )
    assert resp3.status_code == 200

    async with app.state.session_maker() as session:
        rows = list(
            (
                await session.execute(
                    select(ScheduledNotification)
                    .where(ScheduledNotification.event_id == UUID(event_id))
                    .order_by(ScheduledNotification.id.asc())
                )
            )
            .scalars()
            .all()
        )
    assert [(r.kind, r.payload_json) for r in rows] == [
        (NotificationKind.SELECTION_STARTED, {"selection_mode": SelectionMode.VOTING}),
        (NotificationKind.SELECTION_STARTED, {"selection_mode": SelectionMode.PIKUCO}),
    ]
