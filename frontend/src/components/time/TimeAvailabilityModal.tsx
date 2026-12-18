import { useMemo, useState } from 'react';
import type { TimeAvailabilityResponse } from '../../api/client';
import {
  buildHalfHourTimeOptions,
  combineLocalDateAndTimeToIso,
  formatCompactWindowChip,
  formatDayLabel,
  toIsoDate,
} from '../../lib/calendar';
import { CloseIcon, PlusIcon } from '../icons/Icons';
import { Button, ButtonSize } from '../ui/Button';
import { Modal } from '../ui/Modal';
import { Text, TextVariant } from '../ui/Text';
import { MiniCalendar } from './MiniCalendar';

interface TimeAvailabilityModalProps {
  open: boolean;
  onClose: () => void;
  minDate?: string | null;
  maxDate?: string | null;
  availabilities: readonly TimeAvailabilityResponse[];
  onAdd: (startAt: string, endAt: string) => Promise<void>;
  onDelete: (availabilityId: string) => Promise<void>;
}

const TIME_OPTIONS = buildHalfHourTimeOptions();
const DEFAULT_START_TIME = '18:00';
const DEFAULT_END_TIME = '21:00';

export function TimeAvailabilityModal({
  open,
  onClose,
  minDate,
  maxDate,
  availabilities,
  onAdd,
  onDelete,
}: TimeAvailabilityModalProps) {
  const defaultDate = useMemo(() => {
    const today = toIsoDate(new Date());
    if (minDate && today < minDate) return minDate;
    if (maxDate && today > maxDate) return minDate ?? maxDate;
    return today;
  }, [minDate, maxDate]);

  const [selectedDate, setSelectedDate] = useState(defaultDate);
  const [startTime, setStartTime] = useState(DEFAULT_START_TIME);
  const [endTime, setEndTime] = useState(DEFAULT_END_TIME);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const effectiveSelectedDate = useMemo(() => {
    if (minDate && selectedDate < minDate) return minDate;
    if (maxDate && selectedDate > maxDate) return maxDate;
    return selectedDate;
  }, [selectedDate, minDate, maxDate]);

  const markedDates = useMemo(() => {
    const set = new Set<string>();
    for (const item of availabilities) {
      set.add(toIsoDate(new Date(item.start_at)));
    }
    return set;
  }, [availabilities]);

  const handleStartChange = (nextStart: string) => {
    setStartTime(nextStart);
    if (endTime < nextStart) {
      setEndTime(nextStart);
    }
  };

  const handleAdd = async () => {
    setBusy(true);
    setError(null);
    try {
      const startIso = combineLocalDateAndTimeToIso(effectiveSelectedDate, startTime);
      const endIso = combineLocalDateAndTimeToIso(effectiveSelectedDate, endTime);
      await onAdd(startIso, endIso);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось добавить время');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (availabilityId: string) => {
    setBusy(true);
    setError(null);
    try {
      await onDelete(availabilityId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось удалить');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} title="Время начала" onClose={onClose}>
      <div className="space-y-4">
        <MiniCalendar
          selectedDate={effectiveSelectedDate}
          onSelectDate={setSelectedDate}
          minDate={minDate}
          maxDate={maxDate}
          markedDates={markedDates}
        />

        <div className="pt-3 border-t border-[var(--app-border)] space-y-2">
          <Text variant={TextVariant.CAPTION}>{formatDayLabel(effectiveSelectedDate)}</Text>
          <div className="grid grid-cols-[1fr_1fr_auto] gap-2 items-center">
            <select
              aria-label="Время с"
              value={startTime}
              onChange={(e) => handleStartChange(e.target.value)}
              className="rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-2.5 py-2 text-sm"
            >
              {TIME_OPTIONS.map((t) => (
                <option key={t} value={t}>
                  с {t}
                </option>
              ))}
            </select>
            <select
              aria-label="Время до"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              className="rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-2.5 py-2 text-sm"
            >
              {TIME_OPTIONS.filter((t) => t >= startTime).map((t) => (
                <option key={t} value={t}>
                  до {t}
                </option>
              ))}
            </select>
            <Button
              size={ButtonSize.SM}
              aria-label="Добавить интервал"
              disabled={busy}
              onClick={handleAdd}
            >
              <PlusIcon size="sm" />
            </Button>
          </div>
        </div>

        {availabilities.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {availabilities.map((item) => (
              <span
                key={item.id}
                className="inline-flex items-center gap-1 rounded-full bg-[var(--app-accent)]/15 text-[var(--app-accent)] pl-2.5 pr-1.5 py-1 text-xs font-medium"
              >
                <span>{formatCompactWindowChip(item.start_at, item.end_at)}</span>
                <button
                  type="button"
                  disabled={busy}
                  aria-label="Удалить интервал"
                  onClick={() => handleDelete(item.id)}
                  className="p-0.5 rounded-full hover:bg-[var(--app-accent)]/20 cursor-pointer"
                >
                  <CloseIcon size="sm" className="w-3.5 h-3.5" />
                </button>
              </span>
            ))}
          </div>
        )}

        {error && <Text className="text-[var(--app-danger)]">{error}</Text>}

        <Button fullWidth onClick={onClose}>
          Сохранить
        </Button>
      </div>
    </Modal>
  );
}
