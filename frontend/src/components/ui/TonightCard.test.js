import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import TonightCard from './TonightCard';

const inHours = (h) => new Date(Math.floor(Date.now() / 3600_000) * 3600_000 + h * 3600_000).toISOString().slice(0, 19);
const forecast = Array.from({ length: 20 }, (_, i) => ({ time_tag: inHours(i * 3), kp: i > 9 ? 6 : 1 }));
const snapshot = {
  aurora: { score: 5 },
  weather: { cloud_cover_pct: 100 },
  space_weather: { kp: { value: 0 }, kp_forecast: forecast },
  astronomy: { is_astronomical_night: true },
  location: { city: 'Rovaniemi, Finland', lat: 66.5, lon: 25.7 },
};
const show = (props) =>
  render(
    <MemoryRouter>
      <TonightCard snapshot={snapshot} tier="premium" {...props} />
    </MemoryRouter>
  );

test('premium: headline, forecast title and one bar per slot', () => {
  show();
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Stay in tonight');
  expect(screen.getByText(/Activity picks up on/)).toBeInTheDocument();
  expect(screen.getAllByRole('listitem')).toHaveLength(20);
});

test('free: keeps the headline but gives away no forecast, even if the snapshot still carries it', () => {
  show({ tier: 'free' });
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Stay in tonight');
  expect(screen.queryByText(/picks up/)).not.toBeInTheDocument();
  expect(screen.queryByRole('listitem')).not.toBeInTheDocument();
  expect(screen.getByRole('link', { name: /get a pass/i })).toHaveAttribute('href', '/pricing');
});

test('premium without a forecast yet says so', () => {
  show({ snapshot: { ...snapshot, space_weather: { kp: { value: 0 }, kp_forecast: [] } } });
  expect(screen.getByText('The forecast has not arrived yet.')).toBeInTheDocument();
});

describe('before dark', () => {
  const day = {
    ...snapshot,
    astronomy: {
      is_astronomical_night: false,
      optimal_viewing_window: { start: '2026-12-22T19:30:00+00:00', end: '2026-12-22T23:30:00+00:00' },
    },
    tonight: { outlook: 'worth_a_look', kp_max: 4.33, cloud_cover_pct: 20 },
  };

  test('premium: the outlook with its numbers and best hours', () => {
    show({ snapshot: day });
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Worth a look tonight');
    expect(screen.getByText(/Kp should reach about 4.3/)).toHaveTextContent('mostly clear. Best hours: 21:30 to 01:30.');
  });

  test('free: the headline only, even if the snapshot still carries the numbers', () => {
    show({ snapshot: day, tier: 'free' });
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Worth a look tonight');
    expect(screen.queryByText(/4\.3|21:30|mostly clear/)).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: /expected Kp, cloud and best hours/i })).toHaveAttribute('href', '/pricing');
  });
});
