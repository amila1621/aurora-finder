import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import HomePage from './HomePage';

// Leaflet doesn't run in jsdom, and the widgets are covered elsewhere — this is about layout order.
jest.mock('../ui/TonightCard', () => () => <div data-testid="card">tonight</div>);
jest.mock('../ui/KpGaugeWidget', () => () => <div data-testid="card">kp</div>);
jest.mock('../ui/DarkSkyWidget', () => () => <div data-testid="card">dark-sky</div>);
jest.mock('../ui/AuroraScoreWidget', () => () => <div data-testid="card">score</div>);
jest.mock('../ui/RegionalAuroraMap', () => ({ lockDrag, initialOffset }) => (
  <div data-testid="card">map lockDrag={String(lockDrag)} offset={initialOffset}</div>
));

// Gated renders a react-router Link for its locked CTA (tier="free" below).
function renderHomePage(props) {
  return render(
    <MemoryRouter>
      <HomePage {...props} />
    </MemoryRouter>
  );
}

test('stacks the Tonight card, Kp, dark sky, aurora score, then the map', () => {
  renderHomePage({ snapshot: {}, tier: 'free' });
  const order = screen.getAllByTestId('card').map((el) => el.textContent.split(' ')[0]);
  expect(order).toEqual(['tonight', 'kp', 'dark-sky', 'score', 'map']);
});

test('the home map is a non-panning preview and keeps a shared-link offset', () => {
  renderHomePage({ snapshot: {}, tier: 'free', mapInitialOffset: 6 });
  expect(screen.getByText('map lockDrag=true offset=6')).toBeInTheDocument();
});

test('gates the Bz/Kp trend card behind premium like the desktop layout', () => {
  renderHomePage({ snapshot: {}, tier: 'free' });
  expect(screen.getByText('Bz & Kp trend feature')).toBeInTheDocument();
});

test('shows both the Bz and Kp trend charts unlocked for premium', () => {
  renderHomePage({ snapshot: {}, tier: 'premium' });
  expect(screen.getByText('Bz Trend')).toBeInTheDocument();
  expect(screen.getByText('Kp Trend')).toBeInTheDocument();
});
