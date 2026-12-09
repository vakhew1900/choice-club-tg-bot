import { useCallback, useEffect, useState } from 'react';
import * as clubApi from '../api/clubApi';
import type {
  ApiSchemas,
  EventDetailResponse,
  EventSummaryResponse,
  MeResponse,
  RoomDetailResponse,
} from '../api/client';
import type { RoomRole } from '../constants/domain';

export function useRoomDetail(roomId: string) {
  const [me, setMe] = useState<MeResponse | null>(null);
  const [room, setRoom] = useState<RoomDetailResponse | null>(null);
  const [events, setEvents] = useState<EventSummaryResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [meData, roomData, eventsData] = await Promise.all([
        clubApi.fetchMe(),
        clubApi.fetchRoomDetail(roomId),
        clubApi.fetchRoomEvents(roomId),
      ]);
      setMe(meData);
      setRoom(roomData);
      setEvents(eventsData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось загрузить комнату');
    } finally {
      setLoading(false);
    }
  }, [roomId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const createEvent = useCallback(
    async (body: ApiSchemas['EventCreateRequest']): Promise<EventDetailResponse> => {
      const created = await clubApi.createEvent(roomId, body);
      await reload();
      return created;
    },
    [roomId, reload],
  );

  const renameRoom = useCallback(
    async (name: string) => {
      const updated = await clubApi.renameRoom(roomId, name);
      setRoom(updated);
    },
    [roomId],
  );

  const rotateInvite = useCallback(async (): Promise<string> => {
    const token = await clubApi.rotateRoomInvite(roomId);
    setRoom((prev) => (prev ? { ...prev, invite_token: token } : prev));
    return token;
  }, [roomId]);

  const updateRole = useCallback(
    async (userId: string, role: RoomRole) => {
      const updated = await clubApi.updateMemberRole(roomId, userId, role);
      setRoom(updated);
    },
    [roomId],
  );

  const kickMember = useCallback(
    async (userId: string) => {
      await clubApi.kickMember(roomId, userId);
      await reload();
    },
    [roomId, reload],
  );

  const leaveRoom = useCallback(async () => {
    await clubApi.leaveRoom(roomId);
  }, [roomId]);

  const deleteRoom = useCallback(async () => {
    await clubApi.deleteRoom(roomId);
  }, [roomId]);

  return {
    me,
    room,
    events,
    loading,
    error,
    reload,
    createEvent,
    renameRoom,
    rotateInvite,
    updateRole,
    kickMember,
    leaveRoom,
    deleteRoom,
  };
}
