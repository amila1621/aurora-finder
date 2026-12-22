import { formatClockTime, formatDayTime, timeZoneFor } from './format';

test('shows Finnish 24h time whatever the browser zone, in winter and summer', () => {
  expect(formatClockTime('2026-12-22T19:30:00+00:00')).toBe('21:30');
  expect(formatClockTime('2026-08-22T21:30:00Z')).toBe('00:30');
});

test('reads timestamps without a zone as UTC', () => {
  expect(formatClockTime('2026-12-15T00:00:00')).toBe('02:00');
  expect(formatDayTime('2026-12-22T23:30:00')).toBe('Wed 23 Dec, 01:30');
});

test('passes "HH:MM" through and handles missing or broken values', () => {
  expect(formatClockTime('23:30')).toBe('23:30');
  expect(formatClockTime(null)).toBe('--:--');
  expect(formatClockTime('nonsense')).toBe('--:--');
  expect(formatDayTime(undefined)).toBe('--');
});

test('uses Finnish time in Finland and the browser zone for a device location elsewhere', () => {
  expect(timeZoneFor({ lat: 66.5, lon: 25.7 })).toBe('Europe/Helsinki');
  expect(timeZoneFor(undefined)).toBe('Europe/Helsinki');
  expect(timeZoneFor({ lat: 48.2, lon: 16.4 })).toBe(Intl.DateTimeFormat().resolvedOptions().timeZone);
});
