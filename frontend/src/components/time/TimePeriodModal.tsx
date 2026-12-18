import { useEffect, useState, type FormEvent } from 'react';
import {
  MAX_START_REMINDER_MINUTES,
  REMINDER_PRESET_MINUTES,
  TimePeriodPreset,
} from '../../constants/domain';
import { formatReminderLabel, getPeriodPresetRange } from '../../lib/calendar';
import { Button, ButtonSize, ButtonVariant } from '../ui/Button';
import { Modal } from '../ui/Modal';
import { Text, TextVariant } from '../ui/Text';

interface TimePeriodModalProps {
  open: boolean;
  onClose: () => void;
  currentStartDate: string | null;
  currentEndDate: string | null;
  currentReminderMinutes: number;
  onSave: (payload: {
    startDate: string;
    endDate: string;
    startReminderMinutes: number;
  }) => Promise<void>;
}

const PRESET_OPTIONS: ReadonlyArray<{ readonly value: TimePeriodPreset; readonly label: string }> = [
  { value: TimePeriodPreset.WEEK, label: 'Неделя' },
  { value: TimePeriodPreset.NEXT_WEEK, label: 'Через неделю' },
  { value: TimePeriodPreset.TWO_WEEKS, label: '2 недели' },
];

export function TimePeriodModal({
  open,
  onClose,
  currentStartDate,
  currentEndDate,
  currentReminderMinutes,
  onSave,
}: TimePeriodModalProps) {
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [reminderMinutes, setReminderMinutes] = useState(currentReminderMinutes);
  const [customReminder, setCustomReminder] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    if (currentStartDate && currentEndDate) {
      setStartDate(currentStartDate);
      setEndDate(currentEndDate);
    } else {
      const def = getPeriodPresetRange(TimePeriodPreset.WEEK);
      setStartDate(def.startDate);
      setEndDate(def.endDate);
    }
    setReminderMinutes(currentReminderMinutes);
    setCustomReminder(
      !(REMINDER_PRESET_MINUTES as readonly number[]).includes(currentReminderMinutes),
    );
    setError(null);
  }, [open, currentStartDate, currentEndDate, currentReminderMinutes]);

  const applyPreset = (preset: TimePeriodPreset) => {
    const range = getPeriodPresetRange(preset);
    setStartDate(range.startDate);
    setEndDate(range.endDate);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!startDate || !endDate) return;
    setSubmitting(true);
    setError(null);
    try {
      await onSave({
        startDate,
        endDate,
        startReminderMinutes: Math.max(0, Math.min(MAX_START_REMINDER_MINUTES, reminderMinutes)),
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось сохранить период');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} title="Период" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="flex flex-wrap gap-1.5">
          {PRESET_OPTIONS.map((preset) => (
            <Button
              key={preset.value}
              size={ButtonSize.SM}
              variant={ButtonVariant.SECONDARY}
              onClick={() => applyPreset(preset.value)}
            >
              {preset.label}
            </Button>
          ))}
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1">
            <label className="block text-xs font-medium text-[var(--app-hint)]">С</label>
            <input
              type="date"
              required
              value={startDate}
              onChange={(e) => {
                setStartDate(e.target.value);
                if (endDate && e.target.value > endDate) {
                  setEndDate(e.target.value);
                }
              }}
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label className="block text-xs font-medium text-[var(--app-hint)]">По</label>
            <input
              type="date"
              required
              min={startDate}
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="space-y-2">
          <Text variant={TextVariant.CAPTION}>Напоминание</Text>
          <div className="flex flex-wrap gap-1.5">
            {REMINDER_PRESET_MINUTES.map((mins) => {
              const active = !customReminder && reminderMinutes === mins;
              return (
                <Button
                  key={mins}
                  size={ButtonSize.SM}
                  variant={active ? ButtonVariant.PRIMARY : ButtonVariant.SECONDARY}
                  onClick={() => {
                    setCustomReminder(false);
                    setReminderMinutes(mins);
                  }}
                >
                  {formatReminderLabel(mins)}
                </Button>
              );
            })}
            <Button
              size={ButtonSize.SM}
              variant={customReminder ? ButtonVariant.PRIMARY : ButtonVariant.SECONDARY}
              onClick={() => setCustomReminder(true)}
            >
              Своё
            </Button>
          </div>
          {customReminder && (
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={0}
                max={MAX_START_REMINDER_MINUTES}
                value={reminderMinutes}
                onChange={(e) => setReminderMinutes(Number(e.target.value))}
                className="w-28 rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              />
              <Text variant={TextVariant.CAPTION}>минут до старта</Text>
            </div>
          )}
        </div>

        {error && <Text className="text-[var(--app-danger)]">{error}</Text>}

        <Button type="submit" fullWidth disabled={submitting || !startDate || !endDate}>
          Запустить
        </Button>
      </form>
    </Modal>
  );
}
