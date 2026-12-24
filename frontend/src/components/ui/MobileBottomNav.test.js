import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import MobileBottomNav from './MobileBottomNav';

function setup(currentPage = 'home') {
  const onNavigate = jest.fn();
  render(<MobileBottomNav currentPage={currentPage} onNavigate={onNavigate} tier="free" />);
  return onNavigate;
}

const primaryLabels = () =>
  within(screen.getByRole('navigation', { name: /primary navigation/i }))
    .getAllByRole('button')
    .map((b) => b.textContent);

test('Map is the tab right after Home in the main bar', () => {
  setup();
  expect(primaryLabels()).toEqual(['Home', 'Map', 'Aurora', 'Weather', 'AI', 'More']);
});

test('tapping Map navigates to it', async () => {
  const onNavigate = setup();
  await userEvent.click(within(screen.getByRole('navigation')).getByRole('button', { name: 'Map' }));
  expect(onNavigate).toHaveBeenCalledWith('map');
});

test('Map is no longer duplicated inside the More menu', async () => {
  setup();
  await userEvent.click(screen.getByRole('button', { name: /more navigation options/i }));
  const more = screen.getByRole('button', { name: /close more menu/i }).closest('div').parentElement;
  expect(within(more).queryByRole('button', { name: 'Map' })).not.toBeInTheDocument();
  expect(within(more).getByRole('button', { name: 'Webcams' })).toBeInTheDocument();
});

test('the Map tab is marked current when the map page is open (e.g. a shared ?view=map link)', () => {
  setup('map');
  const nav = screen.getByRole('navigation', { name: /primary navigation/i });
  expect(within(nav).getByRole('button', { name: 'Map' })).toHaveAttribute('aria-current', 'page');
});
