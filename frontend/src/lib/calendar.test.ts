import { describe, expect, it } from 'vitest';
import { TimePeriodPreset } from '../constants/domain';
import {
  buildHalfHourTimeOptions,
  buildMonthCalendarDays,
  combineLocalDateAndTimeToIso,
  formatPeriodShort,
  formatReminderLabel,
  formatTimeRangeLabel,
  getPeriodPresetRange,
  listStartPointsInRange,
} from './calendar';

describe('calendar helpers', () => {
  it('computes period preset ranges accurately', () => {
    const base = new Date(2026, 11, 18); // 2026-12-18
    expect(getPeriodPresetRange(TimePeriodPreset.WEEK, base)).toEqual({
      startDate: '2026-12-18',
      endDate: '2026-12-24',
    });
    expect(getPeriodPresetRange(TimePeriodPreset.NEXT_WEEK, base)).toEqual({
      startDate: '2026-12-25',
      endDate: '2026-12-31',
    });
    expect(getPeriodPresetRange(TimePeriodPreset.TWO_WEEKS, base)).toEqual({
      startDate: '2026-12-18',
      endDate: '2026-12-31',
    });
  });

  it('builds a Monday-first month grid divisible by 7', () => {
    // December 2026 starts on Tuesday -> 1 leading day from Nov (Mon Nov 30)
    const cells = buildMonthCalendarDays(2026, 11);
    expect(cells.length % 7).toBe(0);
    expect(cells[0]).toEqual({ isoDate: '2026-11-30', dayNumber: 30, inCurrentMonth: false });
    expect(cells[1]).toEqual({ isoDate: '2026-12-01', dayNumber: 1, inCurrentMonth: true });
    expect(cells.some((c) => c.isoDate === '2026-12-31' && c.inCurrentMonth)).toBe(true);
  });

  it('generates 48 half-hour time options and enumerates start points in range', () => {
    const opts = buildHalfHourTimeOptions();
    expect(opts).toHaveLength(48);
    expect(opts[0]).toBe('00:00');
    expect(opts[47]).toBe('23:30');

    const start = combineLocalDateAndTimeToIso('2026-12-25', '19:00');
    const end = combineLocalDateAndTimeToIso('2026-12-25', '20:30');
    const points = listStartPointsInRange(start, end);
    expect(points).toHaveLength(4);
    expect(points[0]).toBe(start);
    expect(points[3]).toBe(end);

    expect(listStartPointsInRange(start, start)).toHaveLength(1);
    expect(listStartPointsInRange(end, start)).toEqual([]);
  });

  it('formats periods, ranges, and reminder labels cleanly', () => {
    expect(formatPeriodShort('2026-12-21', '2026-12-27')).toBe('21–27 дек');
    expect(formatPeriodShort('2026-12-28', '2027-01-03')).toBe('28 дек – 3 янв');

    expect(formatReminderLabel(0)).toBe('В начале');
    expect(formatReminderLabel(15)).toBe('15 мин');
    expect(formatReminderLabel(60)).toBe('1 ч');
    expect(formatReminderLabel(90)).toBe('90 мин');

    const start = combineLocalDateAndTimeToIso('2026-12-25', '19:00');
    const end = combineLocalDateAndTimeToIso('2026-12-25', '21:00');
    expect(formatTimeRangeLabel(start, end)).toBe('Пт, 25 дек · 19:00–21:00');
    expect(formatTimeRangeLabel(start, start)).toBe('Пт, 25 дек · 19:00');
  });
});
