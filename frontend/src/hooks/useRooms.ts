import { useCallback, useEffect, useState } from 'react';
import * as clubApi from '../api/clubApi';
import type { RoomDetailResponse, RoomsListResponse } from '../api/client';

export function useRooms() {
  const [data, setData] = useState<RoomsListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await clubApi.fetchRooms();
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось загрузить комнаты');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  const createRoom = useCallback(
    async (name: string): Promise<RoomDetailResponse> => {
      const created = await clubApi.createRoom(name);
      await reload();
      return created;
    },
    [reload],
  );

  const joinRoom = useCallback(
    async (inviteToken: string): Promise<RoomDetailResponse> => {
      const joined = await clubApi.joinRoom(inviteToken);
      await reload();
      return joined;
    },
    [reload],
  );

  return { data, loading, error, reload, createRoom, joinRoom };
}
