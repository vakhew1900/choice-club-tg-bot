import { useMemo, useState } from 'react';
import type { EventDetailResponse } from '../../api/client';
import { RoomRole, TimeSelectionStatus } from '../../constants/domain';
import {
  formatCompactWindowChip,
  formatPeriodShort,
  formatReminderLabel,
  formatTimeRangeLabel,
  listStartPointsInRange,
} from '../../lib/calendar';
import { formatLocalDateTime, getBrowserTimezone } from '../../lib/telegram';
import {
  BellIcon,
  CalendarIcon,
  CheckIcon,
  ClockIcon,
  CloseIcon,
  CrownIcon,
  PlusIcon,
  UsersIcon,
} from '../icons/Icons';
import { Badge, BadgeTone } from '../ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../ui/Button';
import { Card } from '../ui/Card';
import { Text, TextVariant } from '../ui/Text';
import { RescheduleModal } from './RescheduleModal';
import { TimeAvailabilityModal } from './TimeAvailabilityModal';
import { TimePeriodModal } from './TimePeriodModal';

interface TimeTabProps {
  event: EventDetailResponse;
  isAdmin: boolean;
  onUpdateConfig: (body: {
    start_date: string | null;
    end_date: string | null;
    start_reminder_minutes: number;
    notify: boolean;
  }) => Promise<void>;
  onAddAvailability: (startAt: string, endAt: string) => Promise<void>;
  onDeleteAvailability: (availabilityId: string) => Promise<void>;
  onChangeTimeMode: (status: TimeSelectionStatus) => Promise<void>;
  onVoteTime: (optionId: string) => Promise<void>;
  onScheduleTime: (body: {
    scheduled_at: string | null;
    timezone: string;
    start_reminder_minutes: number;
    reschedule_message: string | null;
  }) => Promise<void>;
}

export function TimeTab({
  event,
  isAdmin,
  onUpdateConfig,
  onAddAvailability,
  onDeleteAvailability,
  onChangeTimeMode,
  onVoteTime,
  onScheduleTime,
}: TimeTabProps) {
  const [availabilityOpen, setAvailabilityOpen] = useState(false);
  const [periodOpen, setPeriodOpen] = useState(false);
  const [rescheduleOpen, setRescheduleOpen] = useState(false);
  const [presetAssignIso, setPresetAssignIso] = useState<string | null>(null);
  const [selectedStartIso, setSelectedStartIso] = useState<string>('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isVoting = event.time_selection_status === TimeSelectionStatus.VOTING;
  const totalParticipants = Math.max(1, event.participants.length);

  const periodLabel =
    event.time_window_start_date && event.time_window_end_date
      ? formatPeriodShort(event.time_window_start_date, event.time_window_end_date)
      : null;

  const totalTimeVotes = useMemo(
    () => event.time_poll_options.reduce((sum, opt) => sum + opt.vote_count, 0),
    [event.time_poll_options],
  );

  const votingStartPoints = useMemo(() => {
    if (!isVoting || event.time_poll_options.length === 0) return [];
    const sorted = [...event.time_poll_options].sort(
      (a, b) => b.vote_count - a.vote_count || b.available_count - a.available_count,
    );
    const seen = new Set<string>();
    const points: string[] = [];
    for (const opt of sorted) {
      for (const iso of listStartPointsInRange(opt.start_at, opt.end_at)) {
        if (!seen.has(iso)) {
          seen.add(iso);
          points.push(iso);
        }
      }
    }
    return points;
  }, [isVoting, event.time_poll_options]);

  const effectiveSelectedStart = selectedStartIso || votingStartPoints[0] || '';

  const handleToggleVoting = async (nextStatus: TimeSelectionStatus) => {
    setBusy(true);
    setError(null);
    try {
      await onChangeTimeMode(nextStatus);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось переключить режим');
    } finally {
      setBusy(false);
    }
  };

  const handleVote = async (optionId: string) => {
    setBusy(true);
    setError(null);
    try {
      await onVoteTime(optionId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось проголосовать');
    } finally {
      setBusy(false);
    }
  };

  const handleAssignFromVoting = async () => {
    if (!effectiveSelectedStart) return;
    setBusy(true);
    setError(null);
    try {
      await onScheduleTime({
        scheduled_at: effectiveSelectedStart,
        timezone: getBrowserTimezone(),
        start_reminder_minutes: event.start_reminder_minutes,
        reschedule_message: null,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось назначить время');
    } finally {
      setBusy(false);
    }
  };

  const openScheduleModal = (initialIso: string | null) => {
    setPresetAssignIso(initialIso);
    setRescheduleOpen(true);
  };

  const handleDeleteAvailability = async (availabilityId: string) => {
    setBusy(true);
    setError(null);
    try {
      await onDeleteAvailability(availabilityId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось удалить время');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4">
      {error && (
        <Card className="border-[var(--app-danger)]">
          <Text className="text-[var(--app-danger)]">{error}</Text>
        </Card>
      )}

      {event.scheduled_at && (
        <Card>
          <div className="flex items-center justify-between gap-2">
            <div className="space-y-0.5 min-w-0">
              <div className="inline-flex items-center gap-1.5 text-sm font-semibold">
                <CalendarIcon size="sm" className="text-[var(--app-accent)]" />
                <span>{formatLocalDateTime(event.scheduled_at)}</span>
              </div>
              <div className="inline-flex items-center gap-1 text-xs text-[var(--app-hint)]">
                <BellIcon size="sm" className="w-3.5 h-3.5" />
                <span>Напоминание: {formatReminderLabel(event.start_reminder_minutes)}</span>
              </div>
            </div>
            {isAdmin && (
              <Button
                variant={ButtonVariant.SECONDARY}
                size={ButtonSize.SM}
                onClick={() => openScheduleModal(event.scheduled_at)}
              >
                Перенести
              </Button>
            )}
          </div>
        </Card>
      )}

      {isVoting ? (
        <Card className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <Text as="h2" variant={TextVariant.SUBTITLE}>
              Голосование
            </Text>
            <Text variant={TextVariant.CAPTION}>{totalTimeVotes}</Text>
          </div>

          <div className="space-y-2">
            {event.time_poll_options.map((opt) => {
              const isMyVote = event.my_time_vote_option_id === opt.id;
              const pct = totalTimeVotes > 0 ? Math.round((opt.vote_count / totalTimeVotes) * 100) : 0;

              return (
                <button
                  key={opt.id}
                  type="button"
                  disabled={busy}
                  onClick={() => handleVote(opt.id)}
                  className={`w-full text-left rounded-xl border p-3 transition cursor-pointer space-y-1.5 ${
                    isMyVote
                      ? 'border-[var(--app-accent)] bg-[var(--app-accent)]/10'
                      : 'border-[var(--app-border)] bg-[var(--app-bg)] hover:border-[var(--app-accent)]/50'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <Text className="font-medium">
                      {formatTimeRangeLabel(opt.start_at, opt.end_at)}
                    </Text>
                    <div className="flex items-center gap-1.5 shrink-0">
                      {isMyVote && (
                        <Badge tone={BadgeTone.ACCENT} iconOnly label="Ваш голос">
                          <CheckIcon size="sm" />
                        </Badge>
                      )}
                      <Badge tone={BadgeTone.NEUTRAL}>
                        {opt.vote_count} ({pct}%)
                      </Badge>
                    </div>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-black/10 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[var(--app-accent)] transition-all"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </button>
              );
            })}
          </div>

          {isAdmin && votingStartPoints.length > 0 && (
            <div className="pt-3 border-t border-[var(--app-border)] flex gap-2">
              <select
                aria-label="Время старта"
                value={effectiveSelectedStart}
                onChange={(e) => setSelectedStartIso(e.target.value)}
                className="flex-1 min-w-0 rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              >
                {votingStartPoints.map((iso) => (
                  <option key={iso} value={iso}>
                    {formatTimeRangeLabel(iso, iso)}
                  </option>
                ))}
              </select>
              <Button size={ButtonSize.SM} disabled={busy} onClick={handleAssignFromVoting}>
                Выбрать
              </Button>
            </div>
          )}

          {isAdmin && (
            <Button
              variant={ButtonVariant.SECONDARY}
              size={ButtonSize.SM}
              fullWidth
              disabled={busy}
              onClick={() => handleToggleVoting(TimeSelectionStatus.COLLECTING)}
            >
              Назад
            </Button>
          )}
        </Card>
      ) : (
        <Card className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <Text as="h2" variant={TextVariant.SUBTITLE}>
                Время
              </Text>
              {periodLabel && <Text variant={TextVariant.CAPTION}>{periodLabel}</Text>}
            </div>
            <div className="flex items-center gap-1.5">
              {isAdmin && (
                <Button
                  variant={ButtonVariant.SECONDARY}
                  size={ButtonSize.SM}
                  onClick={() => setPeriodOpen(true)}
                >
                  Период
                </Button>
              )}
              <Button size={ButtonSize.SM} onClick={() => setAvailabilityOpen(true)}>
                {event.my_time_availabilities.length > 0 ? (
                  <>
                    <ClockIcon size="sm" />
                    Изменить
                  </>
                ) : (
                  <>
                    <PlusIcon size="sm" />
                    Добавить
                  </>
                )}
              </Button>
            </div>
          </div>

          {event.my_time_availabilities.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {event.my_time_availabilities.map((item) => (
                <span
                  key={item.id}
                  className="inline-flex items-center gap-1 rounded-full bg-[var(--app-accent)]/15 text-[var(--app-accent)] pl-2.5 pr-1.5 py-1 text-xs font-medium"
                >
                  <span>{formatCompactWindowChip(item.start_at, item.end_at)}</span>
                  <button
                    type="button"
                    disabled={busy}
                    aria-label="Удалить интервал"
                    onClick={() => handleDeleteAvailability(item.id)}
                    className="p-0.5 rounded-full hover:bg-[var(--app-accent)]/20 cursor-pointer"
                  >
                    <CloseIcon size="sm" className="w-3.5 h-3.5" />
                  </button>
                </span>
              ))}
            </div>
          )}

          {event.time_overlaps.length === 0 ? (
            <Text variant={TextVariant.MUTED}>Вариантов пока нет.</Text>
          ) : (
            <div className="space-y-2">
              {event.time_overlaps.map((ov, idx) => {
                const pct = Math.min(100, Math.round((ov.available_count / totalParticipants) * 100));
                const isBest = idx === 0 && ov.available_count === event.participants.length;

                return (
                  <div
                    key={`${ov.start_at}-${ov.end_at}`}
                    className={`rounded-xl border p-3 space-y-1.5 ${
                      isBest
                        ? 'border-[var(--app-success)]/50 bg-green-500/10'
                        : 'border-[var(--app-border)] bg-[var(--app-bg)]'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Text className="font-medium">
                        {formatTimeRangeLabel(ov.start_at, ov.end_at)}
                      </Text>
                      <Badge tone={isBest ? BadgeTone.SUCCESS : BadgeTone.ACCENT}>
                        {ov.available_count} / {event.participants.length}
                      </Badge>
                    </div>
                    <div className="h-1.5 w-full rounded-full bg-black/10 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all ${
                          isBest ? 'bg-[var(--app-success)]' : 'bg-[var(--app-accent)]'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <div className="flex items-center justify-between gap-2">
                      <Text variant={TextVariant.CAPTION} className="truncate">
                        {ov.available_user_names.join(', ')}
                      </Text>
                      {isAdmin && (
                        <Button
                          variant={isBest ? ButtonVariant.PRIMARY : ButtonVariant.SECONDARY}
                          size={ButtonSize.SM}
                          onClick={() => openScheduleModal(ov.start_at)}
                        >
                          Выбрать
                        </Button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {isAdmin && (
            <div className="grid grid-cols-2 gap-2 pt-1">
              <Button
                variant={ButtonVariant.SECONDARY}
                size={ButtonSize.SM}
                disabled={busy || event.time_overlaps.length === 0}
                onClick={() => handleToggleVoting(TimeSelectionStatus.VOTING)}
              >
                Голосование
              </Button>
              <Button
                variant={ButtonVariant.SECONDARY}
                size={ButtonSize.SM}
                onClick={() => openScheduleModal(event.scheduled_at)}
              >
                Назначить
              </Button>
            </div>
          )}
        </Card>
      )}

      <Card className="space-y-2">
        <div className="flex items-center gap-2">
          <UsersIcon size="sm" className="text-[var(--app-hint)]" />
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Участники ({event.participants.length})
          </Text>
        </div>
        <div className="divide-y divide-[var(--app-border)]">
          {event.participants.map((p) => {
            const done = isVoting ? p.has_voted_time : p.has_submitted_time;
            return (
              <div key={p.user_id} className="py-2 flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 min-w-0">
                  <Text as="span" className="truncate">
                    {p.first_name} {p.last_name ?? ''}
                  </Text>
                  {p.role === RoomRole.ADMIN && (
                    <CrownIcon size="sm" className="text-[var(--app-accent)]" />
                  )}
                </div>
                {done && (
                  <Badge tone={BadgeTone.SUCCESS} iconOnly label="Готово">
                    <CheckIcon size="sm" />
                  </Badge>
                )}
              </div>
            );
          })}
        </div>
      </Card>

      <TimeAvailabilityModal
        open={availabilityOpen}
        onClose={() => setAvailabilityOpen(false)}
        minDate={event.time_window_start_date}
        maxDate={event.time_window_end_date}
        availabilities={event.my_time_availabilities}
        onAdd={onAddAvailability}
        onDelete={onDeleteAvailability}
      />

      <TimePeriodModal
        open={periodOpen}
        onClose={() => setPeriodOpen(false)}
        currentStartDate={event.time_window_start_date}
        currentEndDate={event.time_window_end_date}
        currentReminderMinutes={event.start_reminder_minutes}
        onSave={({ startDate, endDate, startReminderMinutes }) =>
          onUpdateConfig({
            start_date: startDate,
            end_date: endDate,
            start_reminder_minutes: startReminderMinutes,
            notify: true,
          })
        }
      />

      <RescheduleModal
        open={rescheduleOpen}
        onClose={() => setRescheduleOpen(false)}
        currentScheduledAt={event.scheduled_at}
        initialScheduledAt={presetAssignIso}
        currentReminderMinutes={event.start_reminder_minutes}
        onSubmit={({ scheduledAt, timezone, startReminderMinutes, rescheduleMessage }) =>
          onScheduleTime({
            scheduled_at: scheduledAt,
            timezone,
            start_reminder_minutes: startReminderMinutes,
            reschedule_message: rescheduleMessage,
          })
        }
      />
    </div>
  );
}
