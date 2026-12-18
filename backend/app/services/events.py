from collections import Counter
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.constants import (
    ensure_utc,
    ErrorCode,
    EventStatus,
    NotificationKind,
    RoomRole,
    SelectionMode,
    TimeSelectionStatus,
)
from app.errors import AppError
from app.logging import get_logger
from app.models import Event, PikucoResult, Proposal, RoomMember, User
from app.repositories import events as event_repo
from app.repositories import rooms as room_repo
from app.repositories import time_scheduling as time_repo
from app.services import notifications as notification_service
from app.services.time_overlaps import compute_time_overlaps, format_user_display_name
from app.schemas.events import (
    EventCreateRequest,
    EventDetailResponse,
    EventSummaryResponse,
    EventUpdateRequest,
    ParticipantStatusResponse,
    PikucoLeaderboardEntry,
    ProposalCreateRequest,
    ProposalResponse,
)
from app.schemas.time_scheduling import (
    TimeAvailabilityResponse,
    TimePollOptionResponse,
)

logger = get_logger(__name__)


def validate_timezone(tz_name: str) -> str:
    try:
        ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise AppError(422, ErrorCode.INVALID_TIMEZONE, f"Unknown IANA timezone: {tz_name}") from exc
    return tz_name


_validate_timezone = validate_timezone
_format_user_display_name = format_user_display_name


def aggregate_pikuco_leaderboard(
    proposals: list[Proposal],
    results: list[PikucoResult],
) -> list[PikucoLeaderboardEntry]:
    """Aggregate Pikuco wins and first places across all participant submissions."""
    total_wins: Counter[UUID] = Counter()
    first_places: Counter[UUID] = Counter()

    for res in results:
        first_places[res.winner_proposal_id] += 1
        for raw_proposal_id, wins in res.scores_json.items():
            total_wins[UUID(raw_proposal_id)] += int(wins)

    entries = [
        PikucoLeaderboardEntry(
            proposal_id=proposal.id,
            title=proposal.title,
            total_wins=total_wins.get(proposal.id, 0),
            first_places=first_places.get(proposal.id, 0),
        )
        for proposal in proposals
    ]
    entries.sort(key=lambda item: (-item.total_wins, -item.first_places, str(item.proposal_id)))
    return entries


async def get_event_and_member(
    db: AsyncSession,
    event_id: UUID,
    user_id: UUID,
    *,
    require_admin: bool = False,
) -> tuple[Event, RoomMember]:
    event = await event_repo.get_event_by_id(db, event_id)
    if event is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Event not found.")
    member = await room_repo.get_member(db, event.room_id, user_id)
    if member is None:
        raise AppError(403, ErrorCode.FORBIDDEN, "You are not a member of this room.")
    if require_admin and member.role != RoomRole.ADMIN:
        raise AppError(403, ErrorCode.FORBIDDEN, "Admin role is required for this action.")
    return event, member


async def build_event_detail(
    db: AsyncSession,
    event: Event,
    member: RoomMember,
) -> EventDetailResponse:
    proposals_with_authors = await event_repo.list_proposals_with_authors(db, event.id)
    votes = await event_repo.list_votes(db, event.id)
    pikuco_results = await event_repo.list_pikuco_results(db, event.id)
    room_members = await room_repo.list_room_members_with_users(db, event.room_id)
    availabilities_with_users = await time_repo.list_availabilities_with_users(db, event.id)
    time_poll_options = await time_repo.list_poll_options(db, event.id)
    time_poll_votes = await time_repo.list_poll_votes(db, event.id)

    vote_counts: Counter[UUID] = Counter(v.proposal_id for v in votes)
    voter_ids = {v.user_id for v in votes}
    my_vote_proposal_id = next((v.proposal_id for v in votes if v.user_id == member.user_id), None)

    pikuco_user_ids = {r.user_id for r in pikuco_results}
    my_pikuco_submitted = member.user_id in pikuco_user_ids

    time_submitted_user_ids = {avail.user_id for avail, _ in availabilities_with_users}
    time_vote_counts: Counter[UUID] = Counter(v.option_id for v in time_poll_votes)
    time_voter_ids = {v.user_id for v in time_poll_votes}
    my_time_vote_option_id = next(
        (v.option_id for v in time_poll_votes if v.user_id == member.user_id),
        None,
    )
    my_time_availabilities = [
        TimeAvailabilityResponse(
            id=avail.id,
            event_id=avail.event_id,
            user_id=avail.user_id,
            start_at=avail.start_at,
            end_at=avail.end_at,
            created_at=avail.created_at,
        )
        for avail, _ in availabilities_with_users
        if avail.user_id == member.user_id
    ]
    time_overlaps = compute_time_overlaps(availabilities_with_users)
    poll_option_responses = [
        TimePollOptionResponse(
            id=opt.id,
            event_id=opt.event_id,
            start_at=opt.start_at,
            end_at=opt.end_at,
            available_count=opt.available_count,
            vote_count=time_vote_counts.get(opt.id, 0),
            created_at=opt.created_at,
        )
        for opt in time_poll_options
    ]

    proposals_only = [p for p, _ in proposals_with_authors]
    winner_title = next(
        (p.title for p in proposals_only if p.id == event.winner_proposal_id),
        None,
    )

    leaderboard = (
        aggregate_pikuco_leaderboard(proposals_only, pikuco_results)
        if pikuco_results
        else []
    )

    return EventDetailResponse(
        id=event.id,
        room_id=event.room_id,
        my_role=RoomRole(member.role),
        title=event.title,
        description=event.description,
        scheduled_at=event.scheduled_at,
        timezone=event.timezone,
        start_reminder_minutes=event.start_reminder_minutes,
        time_window_start_date=event.time_window_start_date,
        time_window_end_date=event.time_window_end_date,
        time_selection_status=TimeSelectionStatus(event.time_selection_status),
        status=EventStatus(event.status),
        selection_mode=SelectionMode(event.selection_mode) if event.selection_mode else None,
        max_proposals_per_user=event.max_proposals_per_user,
        max_total_proposals=event.max_total_proposals,
        winner_proposal_id=event.winner_proposal_id,
        winner_title=winner_title,
        created_at=event.created_at,
        proposals=[
            ProposalResponse(
                id=proposal.id,
                event_id=proposal.event_id,
                author_id=proposal.author_id,
                author_name=_format_user_display_name(author),
                title=proposal.title,
                comment=proposal.comment,
                vote_count=vote_counts.get(proposal.id, 0),
                created_at=proposal.created_at,
            )
            for proposal, author in proposals_with_authors
        ],
        participants=[
            ParticipantStatusResponse(
                user_id=user.id,
                telegram_id=user.telegram_id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                role=RoomRole(rm.role),
                has_voted=user.id in voter_ids,
                has_completed_pikuco=user.id in pikuco_user_ids,
                has_submitted_time=user.id in time_submitted_user_ids,
                has_voted_time=user.id in time_voter_ids,
            )
            for rm, user in room_members
        ],
        my_vote_proposal_id=my_vote_proposal_id,
        my_pikuco_submitted=my_pikuco_submitted,
        pikuco_leaderboard=leaderboard,
        my_time_availabilities=my_time_availabilities,
        time_overlaps=time_overlaps,
        time_poll_options=poll_option_responses,
        my_time_vote_option_id=my_time_vote_option_id,
    )


async def list_room_events(db: AsyncSession, room_id: UUID) -> list[EventSummaryResponse]:
    events = await event_repo.list_room_events(db, room_id)
    event_ids = [ev.id for ev in events]
    proposal_counts = await event_repo.count_proposals_for_events(db, event_ids)
    winner_ids = [ev.winner_proposal_id for ev in events if ev.winner_proposal_id is not None]
    winners_by_id = await event_repo.get_proposals_by_ids(db, winner_ids)

    return [
        EventSummaryResponse(
            id=ev.id,
            room_id=ev.room_id,
            title=ev.title,
            description=ev.description,
            scheduled_at=ev.scheduled_at,
            timezone=ev.timezone,
            status=EventStatus(ev.status),
            selection_mode=SelectionMode(ev.selection_mode) if ev.selection_mode else None,
            proposal_count=proposal_counts.get(ev.id, 0),
            winner_proposal_id=ev.winner_proposal_id,
            winner_title=winners_by_id[ev.winner_proposal_id].title
            if ev.winner_proposal_id in winners_by_id
            else None,
            created_at=ev.created_at,
        )
        for ev in events
    ]


async def create_event(
    db: AsyncSession,
    room_id: UUID,
    payload: EventCreateRequest,
    member: RoomMember,
    settings: Settings,
) -> EventDetailResponse:
    current_count = await room_repo.count_room_events(db, room_id)
    if current_count >= settings.max_events_per_room:
        logger.warning("limit_exceeded", limit="max_events_per_room", room_id=room_id, current=current_count)
        raise AppError(
            409,
            ErrorCode.EVENT_LIMIT_REACHED,
            f"Room event limit reached ({settings.max_events_per_room}).",
        )

    if payload.max_proposals_per_user > settings.max_proposals_per_user_cap:
        raise AppError(
            422,
            ErrorCode.PROPOSAL_USER_LIMIT_REACHED,
            f"max_proposals_per_user cannot exceed {settings.max_proposals_per_user_cap}.",
        )
    if payload.max_total_proposals > settings.max_total_proposals_cap:
        raise AppError(
            422,
            ErrorCode.PROPOSAL_TOTAL_LIMIT_REACHED,
            f"max_total_proposals cannot exceed {settings.max_total_proposals_cap}.",
        )

    tz_name = _validate_timezone(payload.timezone)
    scheduled_at = ensure_utc(payload.scheduled_at) if payload.scheduled_at is not None else None

    event = Event(
        room_id=room_id,
        created_by=member.user_id,
        title=payload.title,
        description=payload.description,
        scheduled_at=scheduled_at,
        timezone=tz_name,
        start_reminder_minutes=payload.start_reminder_minutes,
        status=EventStatus.DECIDED if payload.direct_winner_title else EventStatus.COLLECTING,
        selection_mode=None,
        max_proposals_per_user=payload.max_proposals_per_user,
        max_total_proposals=payload.max_total_proposals,
    )
    await event_repo.create_event(db, event)

    if payload.direct_winner_title:
        winner_proposal = Proposal(
            event_id=event.id,
            author_id=member.user_id,
            title=payload.direct_winner_title,
            comment=None,
        )
        await event_repo.create_proposal(db, winner_proposal)
        event.winner_proposal_id = winner_proposal.id
        await notification_service.enqueue_winner_notification(db, event, payload.direct_winner_title)

    if scheduled_at is not None:
        await notification_service.sync_event_time_notifications(
            db, event, NotificationKind.TIME_SET
        )

    await db.commit()
    logger.info("event_created", event_id=event.id, room_id=room_id, direct=bool(payload.direct_winner_title))
    return await build_event_detail(db, event, member)


async def get_event_detail(
    db: AsyncSession,
    event_id: UUID,
    user: User,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=False)
    return await build_event_detail(db, event, member)


async def update_event(
    db: AsyncSession,
    event_id: UUID,
    payload: EventUpdateRequest,
    user: User,
    settings: Settings,
) -> EventDetailResponse:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=True)
    fields = payload.model_fields_set
    previous_scheduled_at = event.scheduled_at
    previous_timezone = event.timezone
    previous_reminder_minutes = event.start_reminder_minutes

    if "title" in fields and payload.title is not None:
        event.title = payload.title
    if "description" in fields:
        event.description = payload.description
    if "timezone" in fields and payload.timezone is not None:
        event.timezone = _validate_timezone(payload.timezone)
    if "scheduled_at" in fields:
        event.scheduled_at = ensure_utc(payload.scheduled_at) if payload.scheduled_at is not None else None
    if "start_reminder_minutes" in fields and payload.start_reminder_minutes is not None:
        event.start_reminder_minutes = payload.start_reminder_minutes
    if "max_proposals_per_user" in fields and payload.max_proposals_per_user is not None:
        if payload.max_proposals_per_user > settings.max_proposals_per_user_cap:
            raise AppError(
                422,
                ErrorCode.PROPOSAL_USER_LIMIT_REACHED,
                f"max_proposals_per_user cannot exceed {settings.max_proposals_per_user_cap}.",
            )
        event.max_proposals_per_user = payload.max_proposals_per_user
    if "max_total_proposals" in fields and payload.max_total_proposals is not None:
        if payload.max_total_proposals > settings.max_total_proposals_cap:
            raise AppError(
                422,
                ErrorCode.PROPOSAL_TOTAL_LIMIT_REACHED,
                f"max_total_proposals cannot exceed {settings.max_total_proposals_cap}.",
            )
        event.max_total_proposals = payload.max_total_proposals

    schedule_changed = (
        ("scheduled_at" in fields and event.scheduled_at != previous_scheduled_at)
        or ("timezone" in fields and event.timezone != previous_timezone and event.scheduled_at is not None)
    )
    reminder_changed = (
        "start_reminder_minutes" in fields
        and event.start_reminder_minutes != previous_reminder_minutes
        and event.scheduled_at is not None
    )
    if schedule_changed:
        if previous_scheduled_at is None and event.scheduled_at is not None:
            action = NotificationKind.TIME_SET
        elif event.scheduled_at is None:
            action = NotificationKind.TIME_REMOVED
        else:
            action = NotificationKind.TIME_CHANGED
        await notification_service.sync_event_time_notifications(
            db,
            event,
            action,
            previous_scheduled_at=previous_scheduled_at if action == NotificationKind.TIME_CHANGED else None,
            reschedule_message=payload.reschedule_message if action == NotificationKind.TIME_CHANGED else None,
        )
    elif reminder_changed:
        await notification_service.sync_event_time_notifications(
            db,
            event,
            NotificationKind.TIME_CHANGED,
            emit_action_notification=False,
        )

    await db.commit()
    return await build_event_detail(db, event, member)


async def delete_event(db: AsyncSession, event_id: UUID, user: User) -> None:
    event, _ = await get_event_and_member(db, event_id, user.id, require_admin=True)
    await event_repo.delete_event(db, event)
    await db.commit()
    logger.info("event_deleted", event_id=event_id, user_id=user.id)


async def add_proposal(
    db: AsyncSession,
    event_id: UUID,
    payload: ProposalCreateRequest,
    user: User,
) -> ProposalResponse:
    event, _ = await get_event_and_member(db, event_id, user.id, require_admin=False)

    if event.status == EventStatus.DECIDED:
        raise AppError(409, ErrorCode.EVENT_ALREADY_DECIDED, "Event is already decided.")
    if event.status != EventStatus.COLLECTING:
        raise AppError(
            409,
            ErrorCode.INVALID_EVENT_STATE,
            "Proposals can only be added while collecting options.",
        )

    user_count = await event_repo.count_proposals_by_user(db, event.id, user.id)
    if user_count >= event.max_proposals_per_user:
        logger.warning("limit_exceeded", limit="max_proposals_per_user", event_id=event.id, user_id=user.id)
        raise AppError(
            409,
            ErrorCode.PROPOSAL_USER_LIMIT_REACHED,
            f"Per-user proposal limit reached ({event.max_proposals_per_user}).",
        )

    total_count = await event_repo.count_proposals_by_event(db, event.id)
    if total_count >= event.max_total_proposals:
        logger.warning("limit_exceeded", limit="max_total_proposals", event_id=event.id)
        raise AppError(
            409,
            ErrorCode.PROPOSAL_TOTAL_LIMIT_REACHED,
            f"Total proposal limit reached ({event.max_total_proposals}).",
        )

    proposal = Proposal(
        event_id=event.id,
        author_id=user.id,
        title=payload.title,
        comment=payload.comment,
    )
    await event_repo.create_proposal(db, proposal)
    await db.commit()

    return ProposalResponse(
        id=proposal.id,
        event_id=proposal.event_id,
        author_id=proposal.author_id,
        author_name=_format_user_display_name(user),
        title=proposal.title,
        comment=proposal.comment,
        vote_count=0,
        created_at=proposal.created_at,
    )


async def delete_proposal(
    db: AsyncSession,
    event_id: UUID,
    proposal_id: UUID,
    user: User,
) -> None:
    event, member = await get_event_and_member(db, event_id, user.id, require_admin=False)

    if event.status == EventStatus.DECIDED:
        raise AppError(409, ErrorCode.EVENT_ALREADY_DECIDED, "Cannot delete proposals after decision.")
    if event.status != EventStatus.COLLECTING:
        raise AppError(
            409,
            ErrorCode.INVALID_EVENT_STATE,
            "Proposals can only be deleted during the collecting phase.",
        )

    proposal = await event_repo.get_proposal_by_id(db, event.id, proposal_id)
    if proposal is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Proposal not found.")

    if member.role != RoomRole.ADMIN and proposal.author_id != user.id:
        raise AppError(403, ErrorCode.FORBIDDEN, "You can only delete your own proposals.")

    await event_repo.delete_proposal(db, proposal)
    await db.commit()
