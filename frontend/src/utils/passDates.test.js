import { finnishDateOf, latestStartDate, todayInFinland } from './passDates';

test('today is the Finnish date, not the UTC one', () => {
  // 22:30 UTC on 31 Dec is already 1 Jan in Helsinki (UTC+2)
  expect(todayInFinland(new Date('2026-12-31T22:30:00Z'))).toBe('2027-01-01');
});

test('latest start date is 12 months ahead, with the leap-day fallback', () => {
  expect(latestStartDate('2026-10-23')).toBe('2027-10-23');
  expect(latestStartDate('2028-02-29')).toBe('2029-02-28');
});

test('a noon start reads as that Finnish date', () => {
  expect(finnishDateOf('2026-12-12T10:00:00Z')).toBe('2026-12-12');
});
