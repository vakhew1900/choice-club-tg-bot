from collections import defaultdict
from datetime import datetime, timedelta
from uuid import UUID

from app.constants import (
    ensure_utc,
    MAX_TIME_OVERLAP_RESULTS,
    TIME_SLOT_STEP_MINUTES,
)
from app.models import TimeAvailability, User
from app.schemas.time_scheduling import TimeOverlapResponse

_STEP_DELTA = timedelta(minutes=TIME_SLOT_STEP_MINUTES)


def format_user_display_name(user: User) -> str:
    full_name = " ".join(part for part in [user.first_name, user.last_name] if part).strip()
    if full_name:
        return full_name
    if user.username:
        return f"@{user.username}"
    return f"User {user.telegram_id}"


def compute_time_overlaps(
    availabilities_with_users: list[tuple[TimeAvailability, User]],
    *,
    max_results: int = MAX_TIME_OVERLAP_RESULTS,
) -> list[TimeOverlapResponse]:
    """Compute merged overlapping start-time windows ranked by participant count then start time.

    Each availability [start_at, end_at] covers discrete 30-minute start points inclusive.
    Overlapping windows from the same user are deduplicated before intersecting across users.
    """
    if not availabilities_with_users:
        return []

    user_points: dict[UUID, set[datetime]] = defaultdict(set)
    user_names: dict[UUID, str] = {}

    for availability, user in availabilities_with_users:
        user_names[user.id] = format_user_display_name(user)
        current = ensure_utc(availability.start_at)
        end = ensure_utc(availability.end_at)
        while current <= end:
            user_points[user.id].add(current)
            current += _STEP_DELTA

    point_users: dict[datetime, set[UUID]] = defaultdict(set)
    for user_id, points in user_points.items():
        for point in points:
            point_users[point].add(user_id)

    sorted_points = sorted(point_users.keys())
    merged: list[tuple[datetime, datetime, frozenset[UUID]]] = []

    for point in sorted_points:
        users_at_point = frozenset(point_users[point])
        if (
            merged
            and merged[-1][2] == users_at_point
            and merged[-1][1] + _STEP_DELTA == point
        ):
            prev_start, _, prev_users = merged[-1]
            merged[-1] = (prev_start, point, prev_users)
        else:
            merged.append((point, point, users_at_point))

    merged.sort(key=lambda item: (-len(item[2]), item[0], item[1]))

    results: list[TimeOverlapResponse] = []
    for start_at, end_at, user_ids in merged[:max_results]:
        names = sorted(user_names[uid] for uid in user_ids)
        results.append(
            TimeOverlapResponse(
                start_at=start_at,
                end_at=end_at,
                available_count=len(user_ids),
                available_user_names=names,
            )
        )
    return results
