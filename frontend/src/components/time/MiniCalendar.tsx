import { useMemo, useState } from 'react';
import {
  buildMonthCalendarDays,
  CALENDAR_WEEKDAY_HEADERS,
  formatMonthTitle,
  parseIsoDate,
} from '../../lib/calendar';
import { ChevronLeftIcon, ChevronRightIcon } from '../icons/Icons';
import { IconButton } from '../ui/IconButton';
import { Text, TextVariant } from '../ui/Text';

interface MiniCalendarProps {
  selectedDate: string;
  onSelectDate: (isoDate: string) => void;
  minDate?: string | null;
  maxDate?: string | null;
  markedDates: ReadonlySet<string>;
}

export function MiniCalendar({
  selectedDate,
  onSelectDate,
  minDate,
  maxDate,
  markedDates,
}: MiniCalendarProps) {
  const initial = parseIsoDate(selectedDate);
  const [viewYear, setViewYear] = useState(initial.getFullYear());
  const [viewMonth, setViewMonth] = useState(initial.getMonth());

  const cells = useMemo(
    () => buildMonthCalendarDays(viewYear, viewMonth),
    [viewYear, viewMonth],
  );

  const handlePrevMonth = () => {
    if (viewMonth === 0) {
      setViewYear((y) => y - 1);
      setViewMonth(11);
    } else {
      setViewMonth((m) => m - 1);
    }
  };

  const handleNextMonth = () => {
    if (viewMonth === 11) {
      setViewYear((y) => y + 1);
      setViewMonth(0);
    } else {
      setViewMonth((m) => m + 1);
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <IconButton label="Предыдущий месяц" onClick={handlePrevMonth}>
          <ChevronLeftIcon size="sm" />
        </IconButton>
        <Text as="span" className="text-sm font-semibold">
          {formatMonthTitle(viewYear, viewMonth)}
        </Text>
        <IconButton label="Следующий месяц" onClick={handleNextMonth}>
          <ChevronRightIcon size="sm" />
        </IconButton>
      </div>

      <div className="grid grid-cols-7 gap-1 text-center">
        {CALENDAR_WEEKDAY_HEADERS.map((dow) => (
          <Text key={dow} as="span" variant={TextVariant.CAPTION} className="font-semibold py-0.5">
            {dow}
          </Text>
        ))}

        {cells.map((cell) => {
          const outOfRange =
            (minDate != null && cell.isoDate < minDate) ||
            (maxDate != null && cell.isoDate > maxDate);
          const isSelected = cell.isoDate === selectedDate;
          const isMarked = markedDates.has(cell.isoDate);

          let cellClass =
            'bg-[var(--app-bg)] text-[var(--app-text)] border border-[var(--app-border)] hover:border-[var(--app-accent)]';
          if (outOfRange) {
            cellClass = 'text-[var(--app-hint)]/40 cursor-not-allowed';
          } else if (isSelected) {
            cellClass =
              'bg-[var(--app-accent)] text-[var(--app-accent-text)] font-semibold border border-[var(--app-accent)]';
          } else if (isMarked) {
            cellClass =
              'bg-green-500/15 text-[var(--app-success)] font-semibold border border-[var(--app-success)]/40';
          } else if (!cell.inCurrentMonth) {
            cellClass =
              'bg-[var(--app-bg)]/50 text-[var(--app-hint)] border border-transparent hover:border-[var(--app-border)]';
          }

          return (
            <button
              key={cell.isoDate}
              type="button"
              disabled={outOfRange}
              onClick={() => onSelectDate(cell.isoDate)}
              className={`h-9 rounded-lg text-xs flex flex-col items-center justify-center transition ${
                outOfRange ? '' : 'cursor-pointer'
              } ${cellClass}`}
            >
              <span>{cell.dayNumber}</span>
              {isMarked && !outOfRange && (
                <span className="w-1 h-1 rounded-full bg-current mt-0.5" />
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
