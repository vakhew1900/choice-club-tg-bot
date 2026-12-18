import { TIME_SLOT_STEP_MINUTES, TimePeriodPreset } from '../constants/domain';

export interface CalendarDayCell {
  readonly isoDate: string;
  readonly dayNumber: number;
  readonly inCurrentMonth: boolean;
}

const RU_MONTHS_SHORT = [
  'янв',
  'фев',
  'мар',
  'апр',
  'мая',
  'июн',
  'июл',
  'авг',
  'сен',
  'окт',
  'ноя',
  'дек',
] as const;

const RU_MONTHS_TITLE = [
  'Январь',
  'Февраль',
  'Март',
  'Апрель',
  'Май',
  'Июнь',
  'Июль',
  'Август',
  'Сентябрь',
  'Октябрь',
  'Ноябрь',
  'Декабрь',
] as const;

const RU_WEEKDAYS_SHORT = ['Вс', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб'] as const;

export const CALENDAR_WEEKDAY_HEADERS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'] as const;

function pad2(value: number): string {
  return String(value).padStart(2, '0');
}

export function toIsoDate(date: Date): string {
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`;
}

export function parseIsoDate(isoDate: string): Date {
  const [y, m, d] = isoDate.split('-').map((part) => Number.parseInt(part, 10));
  return new Date(y, (m || 1) - 1, d || 1, 0, 0, 0, 0);
}

export function addDays(date: Date, days: number): Date {
  const next = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  next.setDate(next.getDate() + days);
  return next;
}

export function getPeriodPresetRange(
  preset: TimePeriodPreset,
  baseDate: Date = new Date(),
): { startDate: string; endDate: string } {
  const today = new Date(baseDate.getFullYear(), baseDate.getMonth(), baseDate.getDate());
  if (preset === TimePeriodPreset.WEEK) {
    return { startDate: toIsoDate(today), endDate: toIsoDate(addDays(today, 6)) };
  }
  if (preset === TimePeriodPreset.NEXT_WEEK) {
    const start = addDays(today, 7);
    return { startDate: toIsoDate(start), endDate: toIsoDate(addDays(start, 6)) };
  }
  return { startDate: toIsoDate(today), endDate: toIsoDate(addDays(today, 13)) };
}

export function formatMonthTitle(year: number, monthIndex: number): string {
  return `${RU_MONTHS_TITLE[monthIndex]} ${year}`;
}

export function buildMonthCalendarDays(year: number, monthIndex: number): CalendarDayCell[] {
  const firstOfMonth = new Date(year, monthIndex, 1);
  const daysInMonth = new Date(year, monthIndex + 1, 0).getDate();
  // Monday = 0 .. Sunday = 6
  const startOffset = (firstOfMonth.getDay() + 6) % 7;
  const totalCells = Math.ceil((startOffset + daysInMonth) / 7) * 7;

  const cells: CalendarDayCell[] = [];
  for (let idx = 0; idx < totalCells; idx += 1) {
    const cellDate = new Date(year, monthIndex, 1 - startOffset + idx);
    cells.push({
      isoDate: toIsoDate(cellDate),
      dayNumber: cellDate.getDate(),
      inCurrentMonth: cellDate.getMonth() === monthIndex,
    });
  }
  return cells;
}

export function buildHalfHourTimeOptions(): string[] {
  const options: string[] = [];
  for (let minutes = 0; minutes < 24 * 60; minutes += TIME_SLOT_STEP_MINUTES) {
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    options.push(`${pad2(h)}:${pad2(m)}`);
  }
  return options;
}

export function combineLocalDateAndTimeToIso(isoDate: string, hhmm: string): string {
  const [y, m, d] = isoDate.split('-').map((part) => Number.parseInt(part, 10));
  const [hours, minutes] = hhmm.split(':').map((part) => Number.parseInt(part, 10));
  const local = new Date(y, (m || 1) - 1, d || 1, hours || 0, minutes || 0, 0, 0);
  return local.toISOString();
}

export function listStartPointsInRange(startIso: string, endIso: string): string[] {
  const startMs = new Date(startIso).getTime();
  const endMs = new Date(endIso).getTime();
  if (Number.isNaN(startMs) || Number.isNaN(endMs) || endMs < startMs) {
    return [];
  }
  const stepMs = TIME_SLOT_STEP_MINUTES * 60 * 1000;
  const points: string[] = [];
  for (let t = startMs; t <= endMs; t += stepMs) {
    points.push(new Date(t).toISOString());
  }
  return points;
}

export function formatDayLabel(isoDate: string): string {
  const date = parseIsoDate(isoDate);
  return `${RU_WEEKDAYS_SHORT[date.getDay()]}, ${date.getDate()} ${RU_MONTHS_SHORT[date.getMonth()]}`;
}

export function formatClockTime(date: Date): string {
  return `${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
}

export function formatTimeRangeLabel(startIso: string, endIso: string): string {
  const start = new Date(startIso);
  const end = new Date(endIso);
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
    return '';
  }
  const dayPrefix = `${RU_WEEKDAYS_SHORT[start.getDay()]}, ${start.getDate()} ${RU_MONTHS_SHORT[start.getMonth()]}`;
  const startClock = formatClockTime(start);
  const endClock = formatClockTime(end);
  if (start.getTime() === end.getTime()) {
    return `${dayPrefix} · ${startClock}`;
  }
  return `${dayPrefix} · ${startClock}–${endClock}`;
}

export function formatCompactWindowChip(startIso: string, endIso: string): string {
  const start = new Date(startIso);
  const end = new Date(endIso);
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
    return '';
  }
  const dayPart = `${RU_WEEKDAYS_SHORT[start.getDay()]} ${start.getDate()}`;
  const startClock = formatClockTime(start);
  const endClock = formatClockTime(end);
  if (start.getTime() === end.getTime()) {
    return `${dayPart} · ${startClock}`;
  }
  return `${dayPart} · ${startClock}–${endClock}`;
}

export function formatPeriodShort(startDate: string, endDate: string): string {
  const start = parseIsoDate(startDate);
  const end = parseIsoDate(endDate);
  const startMonth = RU_MONTHS_SHORT[start.getMonth()];
  const endMonth = RU_MONTHS_SHORT[end.getMonth()];
  if (start.getMonth() === end.getMonth() && start.getFullYear() === end.getFullYear()) {
    return `${start.getDate()}–${end.getDate()} ${startMonth}`;
  }
  return `${start.getDate()} ${startMonth} – ${end.getDate()} ${endMonth}`;
}

export function formatReminderLabel(minutes: number): string {
  if (minutes <= 0) {
    return 'В начале';
  }
  if (minutes % 60 === 0 && minutes >= 60) {
    return `${minutes / 60} ч`;
  }
  return `${minutes} мин`;
}
