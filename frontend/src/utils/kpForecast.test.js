import { forecastSummary, nights, upcomingSlots } from './kpForecast';

const FI = 'Europe/Helsinki';
// Finnish time is UTC+2 here, so 15:00Z is 17:00. Tuesday 22 December 2026.
const NOW = Date.parse('2026-12-22T19:30:00Z');
const slot = (time_tag, kp) => ({ time_tag, kp });
const title = (forecast, zone = FI, now = NOW) => forecastSummary(upcomingSlots(forecast, zone, now), zone, now).title;

test('starts at the slot under way and reads NOAA times as UTC', () => {
  const slots = upcomingSlots([slot('2026-12-22T15:00:00', 1), slot('2026-12-22T18:00:00', 2), slot('2026-12-22T21:00:00', 3)], FI, NOW);
  expect(slots.map((s) => [s.time, s.day, s.kp])).toEqual([['20:00', 'Tuesday', 2], ['23:00', 'Tuesday', 3]]);
});

test('hours, day names and nights all use the same zone', () => {
  const [first] = upcomingSlots([slot('2026-12-22T21:00:00', 3)], 'America/New_York', NOW);
  expect([first.time, first.day]).toEqual(['16:00', 'Tuesday']);
});

test('the small hours belong to the evening before, and daytime to no night', () => {
  const slots = upcomingSlots([slot('2026-12-22T21:00:00', 2), slot('2026-12-23T00:00:00', 4), slot('2026-12-23T09:00:00', 8)], FI, NOW);
  expect(nights(slots, FI).map((n) => [n.name, n.kp])).toEqual([['Tuesday', 4]]);
});

test('points to a clearly better later night', () => {
  const forecast = [slot('2026-12-22T21:00:00', 1), slot('2026-12-23T21:00:00', 4)];
  expect(title(forecast)).toBe('Activity picks up on Wednesday night');
});

test('talks about tonight when no later night is clearly better', () => {
  const forecast = [slot('2026-12-22T21:00:00', 5), slot('2026-12-23T21:00:00', 5.3)];
  expect(title(forecast)).toBe('Tonight peaks from 23:00 to 02:00');
});

test('after midnight the night under way is still tonight', () => {
  const now = Date.parse('2026-12-22T23:30:00Z'); // 01:30 on Wednesday
  expect(title([slot('2026-12-23T00:00:00', 5)], FI, now)).toBe('Tonight peaks from 02:00 to 05:00');
});

test('quiet or missing forecasts make no promise', () => {
  expect(title([slot('2026-12-22T21:00:00', 1), slot('2026-12-23T21:00:00', 2.6)])).toBe('Quiet nights ahead');
  expect(forecastSummary([], FI, NOW)).toEqual({ title: 'Solar activity forecast', better: null });
  expect(upcomingSlots(undefined, FI, NOW)).toEqual([]);
});
