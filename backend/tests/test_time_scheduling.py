from datetime import datetime, timedelta, timezone
from uuid import UUID
from httpx import AsyncClient
from sqlalchemy import select

from app.constants import ErrorCode, NotificationKind, TimeSelectionStatus
from app.ids import new_uuid
from app.models import ScheduledNotification, TimeAvailability, User
from app.services.time_overlaps import compute_time_overlaps
from tests.conftest import dev_headers


def _make_avail(user: User, start_h: int, start_m: int, end_h: int, end_m: int, day: int = 25) -> tuple[TimeAvailability, User]:
    return (
        TimeAvailability(
            id=new_uuid(),
            event_id=new_uuid(),
            user_id=user.id,
            start_at=datetime(2026, 12, day, start_h, start_m, tzinfo=timezone.utc),
            end_at=datetime(2026, 12, day, end_h, end_m, tzinfo=timezone.utc),
        ),
        user,
    )


def test_compute_time_overlaps_merges_ranks_and_deduplicates_user_windows() -> None:
    alice = User(id=new_uuid(), telegram_id=1, first_name="Алиса")
    bob = User(id=new_uuid(), telegram_id=2, first_name="Боб")
    carol = User(id=new_uuid(), telegram_id=3, first_name="Катя")

    overlaps = compute_time_overlaps(
        [
            # Alice adds two overlapping windows -> must not double count Alice
            _make_avail(alice, 18, 0, 21, 0),
            _make_avail(alice, 19, 0, 20, 30),
            # Bob overlaps 19:00..21:00
            _make_avail(bob, 19, 0, 22, 0),
            # Carol overlaps 20:00..21:00
            _make_avail(carol, 20, 0, 21, 0),
        ]
    )

    assert overlaps[0].available_count == 3
    assert overlaps[0].start_at == datetime(2026, 12, 25, 20, 0, tzinfo=timezone.utc)
    assert overlaps[0].end_at == datetime(2026, 12, 25, 21, 0, tzinfo=timezone.utc)
    assert overlaps[0].available_user_names == ["Алиса", "Боб", "Катя"]

    assert overlaps[1].available_count == 2
    assert overlaps[1].start_at == datetime(2026, 12, 25, 19, 0, tzinfo=timezone.utc)
    assert overlaps[1].end_at == datetime(2026, 12, 25, 19, 30, tzinfo=timezone.utc)


def test_compute_time_overlaps_handles_boundary_touch_as_single_point() -> None:
    alice = User(id=new_uuid(), telegram_id=10, first_name="Алиса")
    bob = User(id=new_uuid(), telegram_id=11, first_name="Боб")

    overlaps = compute_time_overlaps(
        [
            _make_avail(alice, 18, 0, 19, 0),
            _make_avail(bob, 19, 0, 21, 0),
        ]
    )
    assert overlaps[0].available_count == 2
    assert overlaps[0].start_at == datetime(2026, 12, 25, 19, 0, tzinfo=timezone.utc)
    assert overlaps[0].end_at == datetime(2026, 12, 25, 19, 0, tzinfo=timezone.utc)


async def _setup_room_and_event(
    client: AsyncClient,
) -> tuple[str, dict[str, str], dict[str, str]]:
    alice = dev_headers(701, "Alice", "alice")
    bob = dev_headers(702, "Bob", "bob")

    room = (await client.post("/api/rooms", json={"name": "Club"}, headers=alice)).json()
    await client.post(f"/api/rooms/join/{room['invite_token']}", headers=bob)

    ev = (
        await client.post(
            f"/api/rooms/{room['id']}/events",
            json={"title": "Movie Night", "timezone": "UTC"},
            headers=alice,
        )
    ).json()
    return ev["id"], alice, bob


async def test_time_config_availabilities_validation_and_deletion(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    app, client = app_with_client
    event_id, alice, bob = await _setup_room_and_event(client)

    # Non-admin cannot set time config
    forbidden = await client.put(
        f"/api/events/{event_id}/time/config",
        json={"start_date": "2026-12-21", "end_date": "2026-12-27", "start_reminder_minutes": 30},
        headers=bob,
    )
    assert forbidden.status_code == 403

    # Invalid range (end < start)
    bad_range = await client.put(
        f"/api/events/{event_id}/time/config",
        json={"start_date": "2026-12-27", "end_date": "2026-12-21"},
        headers=alice,
    )
    assert bad_range.status_code == 422
    assert bad_range.json()["code"] == ErrorCode.INVALID_TIME_RANGE

    # Valid period + custom reminder
    cfg = await client.put(
        f"/api/events/{event_id}/time/config",
        json={"start_date": "2026-12-21", "end_date": "2026-12-27", "start_reminder_minutes": 20},
        headers=alice,
    )
    assert cfg.status_code == 200
    body = cfg.json()
    assert body["time_window_start_date"] == "2026-12-21"
    assert body["time_window_end_date"] == "2026-12-27"
    assert body["start_reminder_minutes"] == 20

    # Invalid 15-min step rejected
    bad_step = await client.post(
        f"/api/events/{event_id}/time/availabilities",
        json={"start_at": "2026-12-25T18:15:00Z", "end_at": "2026-12-25T20:00:00Z"},
        headers=alice,
    )
    assert bad_step.status_code == 422
    assert bad_step.json()["code"] == ErrorCode.INVALID_TIME_STEP

    # Out of configured period rejected
    out_of_period = await client.post(
        f"/api/events/{event_id}/time/availabilities",
        json={"start_at": "2026-12-29T18:00:00Z", "end_at": "2026-12-29T20:00:00Z"},
        headers=alice,
    )
    assert out_of_period.status_code == 422
    assert out_of_period.json()["code"] == ErrorCode.TIME_WINDOW_OUT_OF_PERIOD

    # Alice and Bob submit overlapping windows
    r1 = await client.post(
        f"/api/events/{event_id}/time/availabilities",
        json={"start_at": "2026-12-25T18:00:00Z", "end_at": "2026-12-25T21:00:00Z"},
        headers=alice,
    )
    assert r1.status_code == 200
    alice_avail_id = r1.json()["my_time_availabilities"][0]["id"]

    r2 = await client.post(
        f"/api/events/{event_id}/time/availabilities",
        json={"start_at": "2026-12-25T19:00:00Z", "end_at": "2026-12-25T22:00:00Z"},
        headers=bob,
    )
    assert r2.status_code == 200
    detail = r2.json()
    assert detail["time_overlaps"][0]["available_count"] == 2
    assert detail["time_overlaps"][0]["start_at"].startswith("2026-12-25T19:00:00")
    assert detail["time_overlaps"][0]["end_at"].startswith("2026-12-25T21:00:00")
    assert all(p["has_submitted_time"] is True for p in detail["participants"])

    # Bob cannot delete Alice's window
    del_forbidden = await client.delete(
        f"/api/events/{event_id}/time/availabilities/{alice_avail_id}",
        headers=bob,
    )
    assert del_forbidden.status_code == 403

    # Alice deletes her own window
    del_ok = await client.delete(
        f"/api/events/{event_id}/time/availabilities/{alice_avail_id}",
        headers=alice,
    )
    assert del_ok.status_code == 200
    assert del_ok.json()["my_time_availabilities"] == []

    # Verify TIME_COLLECTION_STARTED notification was queued
    async with app.state.session_maker() as session:
        rows = list(
            (
                await session.execute(
                    select(ScheduledNotification).where(ScheduledNotification.event_id == UUID(event_id))
                )
            )
            .scalars()
            .all()
        )
    assert [r.kind for r in rows] == [NotificationKind.TIME_COLLECTION_STARTED]


async def test_time_voting_direct_schedule_and_reschedule_with_message(
    app_with_client: tuple[object, AsyncClient],
) -> None:
    app, client = app_with_client
    event_id, alice, bob = await _setup_room_and_event(client)

    # Cannot start voting with no availabilities
    empty_vote = await client.post(
        f"/api/events/{event_id}/time/mode",
        json={"status": TimeSelectionStatus.VOTING},
        headers=alice,
    )
    assert empty_vote.status_code == 409
    assert empty_vote.json()["code"] == ErrorCode.NO_TIME_OVERLAPS

    # Admin can still schedule directly before any collection
    first_dt = (datetime.now(timezone.utc) + timedelta(days=5)).replace(minute=0, second=0, microsecond=0)
    direct = await client.post(
        f"/api/events/{event_id}/time/schedule",
        json={"scheduled_at": first_dt.isoformat(), "timezone": "UTC", "start_reminder_minutes": 15},
        headers=alice,
    )
    assert direct.status_code == 200
    assert direct.json()["start_reminder_minutes"] == 15

    # Collect windows on two days -> start time voting -> both vote
    await client.post(
        f"/api/events/{event_id}/time/availabilities",
        json={"start_at": "2026-12-25T19:00:00Z", "end_at": "2026-12-25T21:00:00Z"},
        headers=alice,
    )
    await client.post(
        f"/api/events/{event_id}/time/availabilities",
        json={"start_at": "2026-12-26T16:00:00Z", "end_at": "2026-12-26T18:00:00Z"},
        headers=bob,
    )

    voting = await client.post(
        f"/api/events/{event_id}/time/mode",
        json={"status": TimeSelectionStatus.VOTING},
        headers=alice,
    )
    assert voting.status_code == 200
    poll_opts = voting.json()["time_poll_options"]
    assert len(poll_opts) == 2

    # Adding availability locked during voting
    locked = await client.post(
        f"/api/events/{event_id}/time/availabilities",
        json={"start_at": "2026-12-27T16:00:00Z", "end_at": "2026-12-27T18:00:00Z"},
        headers=bob,
    )
    assert locked.status_code == 409

    # Cast votes
    opt0_id = poll_opts[0]["id"]
    opt1_id = poll_opts[1]["id"]
    v_alice = await client.post(
        f"/api/events/{event_id}/time/vote",
        json={"option_id": opt0_id},
        headers=alice,
    )
    assert v_alice.status_code == 200
    assert v_alice.json()["my_time_vote_option_id"] == opt0_id

    v_bob = await client.post(
        f"/api/events/{event_id}/time/vote",
        json={"option_id": opt1_id},
        headers=bob,
    )
    assert v_bob.status_code == 200
    assert all(p["has_voted_time"] is True for p in v_bob.json()["participants"])

    # Reschedule with message and updated start reminder -> returns to collecting
    second_dt = first_dt + timedelta(days=2)
    rescheduled = await client.post(
        f"/api/events/{event_id}/time/schedule",
        json={
            "scheduled_at": second_dt.isoformat(),
            "start_reminder_minutes": 45,
            "reschedule_message": "В пятницу не успеваем",
        },
        headers=alice,
    )
    assert rescheduled.status_code == 200
    r_body = rescheduled.json()
    assert r_body["time_selection_status"] == TimeSelectionStatus.COLLECTING
    assert r_body["start_reminder_minutes"] == 45

    # Updating ONLY reminder minutes refreshes REMINDER_START without adding another TIME_CHANGED
    only_rem = await client.post(
        f"/api/events/{event_id}/time/schedule",
        json={"start_reminder_minutes": 60},
        headers=alice,
    )
    assert only_rem.status_code == 200
    assert only_rem.json()["start_reminder_minutes"] == 60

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
    time_changed_rows = [r for r in rows if r.kind == NotificationKind.TIME_CHANGED]
    assert len(time_changed_rows) == 1
    assert time_changed_rows[0].payload_json.get("reschedule_message") == "В пятницу не успеваем"
    assert time_changed_rows[0].payload_json.get("previous_scheduled_at") is not None

    active_start_reminders = [
        r for r in rows if r.kind == NotificationKind.REMINDER_START and r.cancelled_at is None
    ]
    assert len(active_start_reminders) == 1
    assert active_start_reminders[0].run_at.replace(tzinfo=timezone.utc) == second_dt - timedelta(minutes=60)
    assert any(r.kind == NotificationKind.TIME_VOTING_STARTED for r in rows)
