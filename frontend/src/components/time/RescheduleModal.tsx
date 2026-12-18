import { useEffect, useState, type FormEvent } from 'react';
import { FieldLimit, MAX_START_REMINDER_MINUTES } from '../../constants/domain';
import { formatLocalDateTime, getBrowserTimezone, toDateTimeLocalValue } from '../../lib/telegram';
import { Button, ButtonVariant } from '../ui/Button';
import { Modal } from '../ui/Modal';
import { Text, TextVariant } from '../ui/Text';

interface RescheduleModalProps {
  open: boolean;
  onClose: () => void;
  currentScheduledAt: string | null;
  initialScheduledAt?: string | null;
  currentReminderMinutes: number;
  onSubmit: (payload: {
    scheduledAt: string | null;
    timezone: string;
    startReminderMinutes: number;
    rescheduleMessage: string | null;
  }) => Promise<void>;
}

export function RescheduleModal({
  open,
  onClose,
  currentScheduledAt,
  initialScheduledAt,
  currentReminderMinutes,
  onSubmit,
}: RescheduleModalProps) {
  const isReschedule = Boolean(currentScheduledAt);
  const [dateTimeLocal, setDateTimeLocal] = useState('');
  const [comment, setComment] = useState('');
  const [reminderMinutes, setReminderMinutes] = useState(currentReminderMinutes);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setDateTimeLocal(toDateTimeLocalValue(initialScheduledAt ?? currentScheduledAt));
    setComment('');
    setReminderMinutes(currentReminderMinutes);
    setError(null);
  }, [open, currentScheduledAt, initialScheduledAt, currentReminderMinutes]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!dateTimeLocal) return;
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        scheduledAt: new Date(dateTimeLocal).toISOString(),
        timezone: getBrowserTimezone(),
        startReminderMinutes: Math.max(0, Math.min(MAX_START_REMINDER_MINUTES, reminderMinutes)),
        rescheduleMessage: comment.trim() || null,
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось сохранить дату');
    } finally {
      setSubmitting(false);
    }
  };

  const handleClear = async () => {
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        scheduledAt: null,
        timezone: getBrowserTimezone(),
        startReminderMinutes: reminderMinutes,
        rescheduleMessage: null,
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось убрать дату');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} title={isReschedule ? 'Перенос' : 'Назначить'} onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-3">
        {currentScheduledAt && (
          <Text variant={TextVariant.CAPTION}>{formatLocalDateTime(currentScheduledAt)}</Text>
        )}

        <input
          type="datetime-local"
          required
          value={dateTimeLocal}
          onChange={(e) => setDateTimeLocal(e.target.value)}
          className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
        />

        {isReschedule && (
          <textarea
            rows={2}
            maxLength={FieldLimit.RESCHEDULE_MESSAGE}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Комментарий"
            className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
          />
        )}

        <div className="flex items-center justify-between gap-3">
          <label className="text-xs text-[var(--app-hint)]">Напоминание (мин)</label>
          <input
            type="number"
            min={0}
            max={MAX_START_REMINDER_MINUTES}
            value={reminderMinutes}
            onChange={(e) => setReminderMinutes(Number(e.target.value))}
            className="w-24 rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-1.5 text-sm"
          />
        </div>

        {error && <Text className="text-[var(--app-danger)]">{error}</Text>}

        <div className="space-y-2 pt-1">
          <Button type="submit" fullWidth disabled={submitting || !dateTimeLocal}>
            {isReschedule ? 'Перенести' : 'Назначить'}
          </Button>
          {isReschedule && (
            <Button
              variant={ButtonVariant.DANGER}
              fullWidth
              disabled={submitting}
              onClick={handleClear}
            >
              Убрать дату
            </Button>
          )}
        </div>
      </form>
    </Modal>
  );
}
