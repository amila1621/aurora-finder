import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import MobileBottomNav from './MobileBottomNav';

test('shows the five tabs and marks the open one', () => {
  render(<MobileBottomNav currentPage="map" onNavigate={() => {}} />);
  expect(screen.getAllByRole('button').map((b) => b.textContent)).toEqual(['Tonight', 'Map', 'Weather', 'Cameras', 'Ask']);
  expect(screen.getByRole('button', { name: 'Map' })).toHaveAttribute('aria-current', 'page');
  expect(screen.getByRole('button', { name: 'Tonight' })).not.toHaveAttribute('aria-current');
});

test('tapping a tab navigates to it', async () => {
  const onNavigate = jest.fn();
  render(<MobileBottomNav currentPage="home" onNavigate={onNavigate} />);
  await userEvent.click(screen.getByRole('button', { name: 'Cameras' }));
  expect(onNavigate).toHaveBeenCalledWith('webcams');
});
