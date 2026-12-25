import { tonightOutlook, verdict } from './conditions';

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
});

test('a browser location has no place name to print', () => {
  const snapshot = { ...night(50, 20, 4), location: { city: 'Your location' } };
  expect(verdict(snapshot).sentence).toBe('The sky is mostly clear and solar activity is moderate.');
});

describe('tonightOutlook', () => {
  const day = (tonight, isNight = false) => ({ astronomy: { is_astronomical_night: isNight }, tonight });

  test('says what to expect before dark', () => {
    expect(tonightOutlook(day({ outlook: 'low_chance', kp_max: 3, cloud_cover_pct: 60 }))).toEqual({
      headline: 'Low chance tonight',
      reason: null,
      details: 'Kp should reach about 3.0, and the sky is forecast to be mostly cloudy.',
    });
  });

  test('gives way to live conditions after dark, or without a forecast', () => {
    expect(tonightOutlook(day({ outlook: 'go_out' }, true))).toBeNull();
    expect(tonightOutlook(day(null))).toBeNull();
    expect(tonightOutlook(undefined)).toBeNull();
  });

  test('has no details when the numbers are withheld', () => {
    expect(tonightOutlook(day({ outlook: 'go_out', kp_max: null, cloud_cover_pct: null })).details).toBeNull();
  });

  test('explains nights without darkness to everyone', () => {
    expect(tonightOutlook(day({ outlook: 'no_dark_hours' })).reason).toMatch(/dark enough/);
  });
});
