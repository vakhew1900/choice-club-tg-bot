import { useCallback, useEffect, useState } from 'react';
import * as clubApi from '../api/clubApi';
import type { ApiSchemas, EventDetailResponse, MeResponse } from '../api/client';
import type { EventStatus, SelectionMode } from '../constants/domain';

export function useEventDetail(eventId: number) {
  const [me, setMe] = useState<MeResponse | null>(null);
  const [event, setEvent] = useState<EventDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [meData, detail] = await Promise.all([
        clubApi.fetchMe(),
        clubApi.fetchEventDetail(eventId),
      ]);
      setMe(meData);
      setEvent(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось загрузить мероприятие');
    } finally {
      setLoading(false);
    }
  }, [eventId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const updateEvent = useCallback(
    async (body: ApiSchemas['EventUpdateRequest']) => {
      const updated = await clubApi.updateEvent(eventId, body);
      setEvent(updated);
    },
    [eventId],
  );

  const deleteEvent = useCallback(async () => {
    await clubApi.deleteEvent(eventId);
  }, [eventId]);

  const addProposal = useCallback(
    async (title: string, comment?: string | null) => {
      await clubApi.addProposal(eventId, title, comment);
      await reload();
    },
    [eventId, reload],
  );

  const deleteProposal = useCallback(
    async (proposalId: number) => {
      await clubApi.deleteProposal(eventId, proposalId);
      await reload();
    },
    [eventId, reload],
  );

  const changeMode = useCallback(
    async (status: EventStatus, mode: SelectionMode | null) => {
      const updated = await clubApi.changeEventMode(eventId, status, mode);
      setEvent(updated);
    },
    [eventId],
  );

  const vote = useCallback(
    async (proposalId: number) => {
      const updated = await clubApi.castVote(eventId, proposalId);
      setEvent(updated);
    },
    [eventId],
  );

  const submitPikuco = useCallback(
    async (winnerProposalId: number, scores: Record<string, number>) => {
      const updated = await clubApi.submitPikuco(eventId, winnerProposalId, scores);
      setEvent(updated);
    },
    [eventId],
  );

  const decide = useCallback(
    async (payload: { winnerProposalId?: number; directWinnerTitle?: string }) => {
      const updated = await clubApi.decideEvent(eventId, payload);
      setEvent(updated);
    },
    [eventId],
  );

  return {
    me,
    event,
    loading,
    error,
    reload,
    updateEvent,
    deleteEvent,
    addProposal,
    deleteProposal,
    changeMode,
    vote,
    submitPikuco,
    decide,
  };
}
