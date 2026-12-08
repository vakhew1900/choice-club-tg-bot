import { describe, expect, it } from 'vitest';
import { toDateTimeLocalValue } from './telegram';

describe('toDateTimeLocalValue', () => {
  it('formats a Date into local YYYY-MM-DDTHH:mm matching local clock components', () => {
    const localDate = new Date(2026, 11, 18, 19, 5, 0);
    expect(toDateTimeLocalValue(localDate.toISOString())).toBe('2026-12-18T19:05');
  });

  it('returns empty string for null or invalid input', () => {
    expect(toDateTimeLocalValue(null)).toBe('');
    expect(toDateTimeLocalValue('not-a-date')).toBe('');
  });
});
