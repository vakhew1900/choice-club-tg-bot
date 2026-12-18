import { useCallback, useEffect, useState } from 'react';
import * as clubApi from '../api/clubApi';
import type { ApiSchemas, EventDetailResponse, MeResponse } from '../api/client';
import type { EventStatus, SelectionMode, TimeSelectionStatus } from '../constants/domain';

export function useEventDetail(eventId: string) {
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
    async (proposalId: string) => {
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
    async (proposalId: string) => {
      const updated = await clubApi.castVote(eventId, proposalId);
      setEvent(updated);
    },
    [eventId],
  );

  const submitPikuco = useCallback(
    async (winnerProposalId: string, scores: Record<string, number>) => {
      const updated = await clubApi.submitPikuco(eventId, winnerProposalId, scores);
      setEvent(updated);
    },
    [eventId],
  );

  const decide = useCallback(
    async (payload: { winnerProposalId?: string; directWinnerTitle?: string }) => {
      const updated = await clubApi.decideEvent(eventId, payload);
      setEvent(updated);
    },
    [eventId],
  );

  const updateTimeConfig = useCallback(
    async (body: ApiSchemas['TimeConfigRequest']) => {
      const updated = await clubApi.updateTimeConfig(eventId, body);
      setEvent(updated);
    },
    [eventId],
  );

  const addTimeAvailability = useCallback(
    async (startAt: string, endAt: string) => {
      const updated = await clubApi.addTimeAvailability(eventId, startAt, endAt);
      setEvent(updated);
    },
    [eventId],
  );

  const deleteTimeAvailability = useCallback(
    async (availabilityId: string) => {
      const updated = await clubApi.deleteTimeAvailability(eventId, availabilityId);
      setEvent(updated);
    },
    [eventId],
  );

  const changeTimeMode = useCallback(
    async (status: TimeSelectionStatus) => {
      const updated = await clubApi.changeTimeMode(eventId, status);
      setEvent(updated);
    },
    [eventId],
  );

  const castTimeVote = useCallback(
    async (optionId: string) => {
      const updated = await clubApi.castTimeVote(eventId, optionId);
      setEvent(updated);
    },
    [eventId],
  );

  const scheduleEventTime = useCallback(
    async (body: ApiSchemas['EventScheduleRequest']) => {
      const updated = await clubApi.scheduleEventTime(eventId, body);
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
    updateTimeConfig,
    addTimeAvailability,
    deleteTimeAvailability,
    changeTimeMode,
    castTimeVote,
    scheduleEventTime,
  };
}
