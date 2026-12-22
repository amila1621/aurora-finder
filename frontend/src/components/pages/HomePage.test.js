import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import HomePage from './HomePage';

// Leaflet doesn't run in jsdom.
jest.mock('../ui/RegionalAuroraMap', () => ({ lockDrag, initialOffset }) => (
  <section><h2>map lockDrag={String(lockDrag)} offset={initialOffset}</h2></section>
));
jest.mock('../../services/apiClient', () => ({ getHistoryRange: () => new Promise(() => {}) }));

function renderHomePage(props) {
  return render(
    <MemoryRouter>
      <HomePage snapshot={{}} {...props} />
    </MemoryRouter>
  );
}

test('stacks forecast, reasons, map, Kp, Bz, then cameras, and keeps a shared-link offset', () => {
  renderHomePage({ tier: 'free', mapInitialOffset: 6 });
  expect(screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)).toEqual([
    'Which night looks best?',
    'Conditions right now',
    'map lockDrag=true offset=6',
    'Solar activity (Kp)',
    'Magnetic field (Bz)',
    'The sky right now',
  ]);
});

test('free viewers get pass offers in place of the forecast and the Bz history', () => {
  renderHomePage({ tier: 'free' });
  expect(screen.getByRole('link', { name: 'Get a pass' })).toHaveAttribute('href', '/pricing');
  expect(screen.getByRole('link', { name: 'See with a pass' })).toBeInTheDocument();
});

test('premium viewers get neither offer', () => {
  renderHomePage({ tier: 'premium' });
  expect(screen.queryByRole('link', { name: /pass/i })).not.toBeInTheDocument();
});

test('the last 24 hours can be opened from here', async () => {
  const onOpenHistory = jest.fn();
  renderHomePage({ tier: 'premium', onOpenHistory });
  await userEvent.click(screen.getByRole('button', { name: /last 24 hours/i }));
  expect(onOpenHistory).toHaveBeenCalled();
});
