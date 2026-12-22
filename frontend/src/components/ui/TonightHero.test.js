import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import TonightHero from './TonightHero';

// Four evenings from now is always in the future, whatever day the test runs.
const inHours = (h) => new Date(Math.floor(Date.now() / 3600_000) * 3600_000 + h * 3600_000).toISOString().slice(0, 19);
const forecast = Array.from({ length: 20 }, (_, i) => ({ time_tag: inHours(i * 3), kp: i > 9 ? 6 : 1 }));
const snapshot = {
  aurora: { score: 5 },
  weather: { cloud_cover_pct: 100 },
  space_weather: { kp: { value: 0 }, kp_forecast: forecast },
  astronomy: {
    is_astronomical_night: true,
    optimal_viewing_window: { start: '2026-12-22T19:30:00+00:00', end: '2026-12-22T23:30:00+00:00' },
  },
  location: { city: 'Rovaniemi, Finland', lat: 66.5, lon: 25.7 },
};
const show = (props) =>
  render(
    <MemoryRouter>
      <TonightHero snapshot={snapshot} tier="premium" {...props} />
    </MemoryRouter>
  );

test('premium: best hours and the better night', () => {
  show();
  expect(screen.getByText(/Best hours if it clears/)).toHaveTextContent('21:30 to 01:30');
  expect(screen.getByText(/Activity picks up on/)).toBeInTheDocument();
});

test('free: gives away neither, even if the snapshot still carries them', () => {
  show({ tier: 'free' });
  expect(screen.queryByText(/21:30/)).not.toBeInTheDocument();
  expect(screen.queryByText(/picks up/)).not.toBeInTheDocument();
  expect(screen.getByRole('link', { name: /best hours tonight/i })).toHaveAttribute('href', '/pricing');
});

test('premium with a trimmed snapshot does not claim there are no dark hours', () => {
  show({
    snapshot: {
      ...snapshot,
      space_weather: { kp: { value: 0 }, kp_forecast: [] },
      astronomy: { is_astronomical_night: true, optimal_viewing_window: { start: null, end: null } },
    },
  });
  expect(screen.queryByText(/No dark hours/)).not.toBeInTheDocument();
});

test('drops the photo and its credit when the camera fails', () => {
  const { container } = show();
  expect(screen.getByText(/Camera: Starlapland/)).toBeInTheDocument();
  fireEvent.error(container.querySelector('img'));
  expect(container.querySelector('img')).toBeNull();
  expect(screen.queryByText(/Camera: Starlapland/)).not.toBeInTheDocument();
});
