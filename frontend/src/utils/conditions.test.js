import { bzTone, bzWord, kpWord, placeName, scoreTone, scoreWord, verdict } from './conditions';

const night = (score, cloud, kp, extra = {}) => ({
  aurora: { score, ...extra.aurora },
  weather: { cloud_cover_pct: cloud },
  space_weather: { kp: { value: kp } },
  astronomy: { is_astronomical_night: true, dark_sky: { is_visible: true }, ...extra.astronomy },
  location: { city: 'Rovaniemi, Finland' },
});

test.each([
  [5, 100, 0, 'Stay in tonight'],
  [30, 40, 3, 'Low chance tonight'],
  [50, 20, 4, 'Worth a look tonight'],
  [78, 5, 6, 'Go out tonight'],
  [60, 100, 7, 'Hidden by cloud'],
])('score %i with %i%% cloud and Kp %i reads "%s"', (score, cloud, kp, headline) => {
  expect(verdict(night(score, cloud, kp)).headline).toBe(headline);
});

test('explains itself in one sentence', () => {
  expect(verdict(night(5, 100, 0)).sentence).toBe('Cloud covers the whole sky over Rovaniemi and there is almost no solar activity.');
});

test('never sends anyone out before it is dark, however high the score', () => {
  expect(verdict(night(90, 0, 8, { astronomy: { is_astronomical_night: false } })).headline).toBe('Too light right now');
});

test('sends people away from the city only when its lights are the problem', () => {
  expect(verdict(night(78, 5, 6)).sentence).not.toMatch(/city lights/);
  expect(verdict(night(78, 5, 6, { astronomy: { dark_sky: { is_visible: false } } })).sentence).toMatch(/city lights/);
});

test('does not promise aurora far south of the oval', () => {
  const aurora = { key_factors: [{ name: 'Far from the aurora oval' }] };
  expect(verdict(night(60, 0, 4, { aurora })).headline).toBe('Unlikely this far south');
});

test('missing readings are named as missing, never as bad', () => {
  expect(verdict(undefined).headline).toBe('No score right now');
  expect(verdict(night(null, null, null)).sentence).toBe('Some readings are missing right now.');
  expect(verdict(night(30, null, 3)).sentence).toBe('Solar activity is moderate.');
  expect([scoreTone(null), bzTone(undefined)]).toEqual(['none', 'none']);
  expect([scoreWord(null), kpWord(null), bzWord(null)]).toEqual(['not available', 'No reading', 'No reading']);
});

test('Bz tone follows direction', () => {
  expect([8, 1, -1, -6, -12].map(bzTone)).toEqual(['poor', 'poor', 'fair', 'good', 'good']);
});

test('a browser location has no place name to print', () => {
  expect(placeName({ city: 'Your location' })).toBeNull();
  expect(placeName(undefined)).toBeNull();
});
