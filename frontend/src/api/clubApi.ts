import {
  apiClient,
  type ApiSchemas,
  type EventDetailResponse,
  type EventSummaryResponse,
  extractApiError,
  type MeResponse,
  type ProposalResponse,
  type RoomDetailResponse,
  type RoomsListResponse,
} from './client';
import type { EventStatus, RoomRole, SelectionMode, TimeSelectionStatus } from '../constants/domain';

export async function fetchMe(): Promise<MeResponse> {
  const { data, error, response } = await apiClient.GET('/api/me');
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function fetchRooms(): Promise<RoomsListResponse> {
  const { data, error, response } = await apiClient.GET('/api/rooms');
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function createRoom(name: string): Promise<RoomDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/rooms', {
    body: { name },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function joinRoom(inviteToken: string): Promise<RoomDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/rooms/join/{invite_token}', {
    params: { path: { invite_token: inviteToken } },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function fetchRoomDetail(roomId: string): Promise<RoomDetailResponse> {
  const { data, error, response } = await apiClient.GET('/api/rooms/{room_id}', {
    params: { path: { room_id: roomId } },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function renameRoom(roomId: string, name: string): Promise<RoomDetailResponse> {
  const { data, error, response } = await apiClient.PATCH('/api/rooms/{room_id}', {
    params: { path: { room_id: roomId } },
    body: { name },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function deleteRoom(roomId: string): Promise<void> {
  const { error, response } = await apiClient.DELETE('/api/rooms/{room_id}', {
    params: { path: { room_id: roomId } },
  });
  if (error) throw extractApiError(error, response.status);
}

export async function rotateRoomInvite(roomId: string): Promise<string> {
  const { data, error, response } = await apiClient.POST('/api/rooms/{room_id}/invite/rotate', {
    params: { path: { room_id: roomId } },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data.invite_token;
}

export async function leaveRoom(roomId: string): Promise<void> {
  const { error, response } = await apiClient.POST('/api/rooms/{room_id}/leave', {
    params: { path: { room_id: roomId } },
  });
  if (error) throw extractApiError(error, response.status);
}

export async function updateMemberRole(
  roomId: string,
  userId: string,
  role: RoomRole,
): Promise<RoomDetailResponse> {
  const { data, error, response } = await apiClient.PATCH(
    '/api/rooms/{room_id}/members/{user_id}/role',
    {
      params: { path: { room_id: roomId, user_id: userId } },
      body: { role },
    },
  );
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function kickMember(roomId: string, userId: string): Promise<void> {
  const { error, response } = await apiClient.DELETE('/api/rooms/{room_id}/members/{user_id}', {
    params: { path: { room_id: roomId, user_id: userId } },
  });
  if (error) throw extractApiError(error, response.status);
}

export async function fetchRoomEvents(roomId: string): Promise<EventSummaryResponse[]> {
  const { data, error, response } = await apiClient.GET('/api/rooms/{room_id}/events', {
    params: { path: { room_id: roomId } },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function createEvent(
  roomId: string,
  body: ApiSchemas['EventCreateRequest'],
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/rooms/{room_id}/events', {
    params: { path: { room_id: roomId } },
    body,
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function fetchEventDetail(eventId: string): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.GET('/api/events/{event_id}', {
    params: { path: { event_id: eventId } },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function updateEvent(
  eventId: string,
  body: ApiSchemas['EventUpdateRequest'],
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.PATCH('/api/events/{event_id}', {
    params: { path: { event_id: eventId } },
    body,
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function deleteEvent(eventId: string): Promise<void> {
  const { error, response } = await apiClient.DELETE('/api/events/{event_id}', {
    params: { path: { event_id: eventId } },
  });
  if (error) throw extractApiError(error, response.status);
}

export async function addProposal(
  eventId: string,
  title: string,
  comment?: string | null,
): Promise<ProposalResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/proposals', {
    params: { path: { event_id: eventId } },
    body: { title, comment: comment || null },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function deleteProposal(eventId: string, proposalId: string): Promise<void> {
  const { error, response } = await apiClient.DELETE(
    '/api/events/{event_id}/proposals/{proposal_id}',
    {
      params: { path: { event_id: eventId, proposal_id: proposalId } },
    },
  );
  if (error) throw extractApiError(error, response.status);
}

export async function changeEventMode(
  eventId: string,
  status: EventStatus,
  selectionMode: SelectionMode | null,
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/mode', {
    params: { path: { event_id: eventId } },
    body: { status, selection_mode: selectionMode },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function castVote(eventId: string, proposalId: string): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/vote', {
    params: { path: { event_id: eventId } },
    body: { proposal_id: proposalId },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function submitPikuco(
  eventId: string,
  winnerProposalId: string,
  scores: Record<string, number>,
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/pikuco', {
    params: { path: { event_id: eventId } },
    body: { winner_proposal_id: winnerProposalId, scores },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function decideEvent(
  eventId: string,
  payload: { winnerProposalId?: string; directWinnerTitle?: string },
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/decide', {
    params: { path: { event_id: eventId } },
    body: {
      winner_proposal_id: payload.winnerProposalId ?? null,
      direct_winner_title: payload.directWinnerTitle ?? null,
    },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function updateTimeConfig(
  eventId: string,
  body: ApiSchemas['TimeConfigRequest'],
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.PUT('/api/events/{event_id}/time/config', {
    params: { path: { event_id: eventId } },
    body,
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function addTimeAvailability(
  eventId: string,
  startAt: string,
  endAt: string,
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST(
    '/api/events/{event_id}/time/availabilities',
    {
      params: { path: { event_id: eventId } },
      body: { start_at: startAt, end_at: endAt },
    },
  );
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function deleteTimeAvailability(
  eventId: string,
  availabilityId: string,
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.DELETE(
    '/api/events/{event_id}/time/availabilities/{availability_id}',
    {
      params: { path: { event_id: eventId, availability_id: availabilityId } },
    },
  );
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function changeTimeMode(
  eventId: string,
  status: TimeSelectionStatus,
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/time/mode', {
    params: { path: { event_id: eventId } },
    body: { status },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function castTimeVote(
  eventId: string,
  optionId: string,
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/time/vote', {
    params: { path: { event_id: eventId } },
    body: { option_id: optionId },
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}

export async function scheduleEventTime(
  eventId: string,
  body: ApiSchemas['EventScheduleRequest'],
): Promise<EventDetailResponse> {
  const { data, error, response } = await apiClient.POST('/api/events/{event_id}/time/schedule', {
    params: { path: { event_id: eventId } },
    body,
  });
  if (error || !data) throw extractApiError(error, response.status);
  return data;
}
