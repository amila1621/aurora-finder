import { normalizeRow } from './HistoricalPage';

test('reads Kp and score from the columns /api/history/range returns', () => {
  const row = { captured_at: '2026-12-22T16:03:00Z', kp_index: 0, aurora_score: 35, cloud_cover_pct: 10 };
  expect(normalizeRow(row)).toEqual({ time: '2026-12-22T16:03:00Z', kp: 0, score: 35, cloudCover: 10 });
});
