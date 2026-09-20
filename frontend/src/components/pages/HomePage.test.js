import { render, screen } from '@testing-library/react';
import HomePage from './HomePage';

// Leaflet doesn't run in jsdom, and the widgets are covered elsewhere — this is about layout order.
jest.mock('../ui/KpGaugeWidget', () => () => <div data-testid="card">kp</div>);
jest.mock('../ui/DarkSkyWidget', () => () => <div data-testid="card">dark-sky</div>);
jest.mock('../ui/AuroraScoreWidget', () => () => <div data-testid="card">score</div>);
jest.mock('../ui/RegionalAuroraMap', () => ({ lockDrag, initialOffset }) => (
  <div data-testid="card">map lockDrag={String(lockDrag)} offset={initialOffset}</div>
));

test('stacks Kp, dark sky, aurora score, then the map', () => {
  render(<HomePage snapshot={{}} tier="free" />);
  const order = screen.getAllByTestId('card').map((el) => el.textContent.split(' ')[0]);
  expect(order).toEqual(['kp', 'dark-sky', 'score', 'map']);
});

test('the home map is a non-panning preview and keeps a shared-link offset', () => {
  render(<HomePage snapshot={{}} tier="free" mapInitialOffset={6} />);
  expect(screen.getByText('map lockDrag=true offset=6')).toBeInTheDocument();
});
