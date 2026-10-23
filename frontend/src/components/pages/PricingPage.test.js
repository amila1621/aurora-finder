import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import PricingPage from './PricingPage';
import { postCheckout } from '../../services/apiClient';
import { latestStartDate, todayInFinland } from '../../utils/passDates';

jest.mock('../../services/apiClient', () => ({ postCheckout: jest.fn() }));
jest.mock('../../utils/analytics', () => ({ trackBeginCheckout: jest.fn() }));
jest.mock('../ui/Footer', () => () => null);

const originalLocation = window.location;
beforeEach(() => {
  postCheckout.mockReturnValue(new Promise(() => {})); // never resolves — no redirect needed
  delete window.location;
  window.location = { href: '' };
});
afterEach(() => {
  window.location = originalLocation;
  jest.clearAllMocks();
});

const renderPage = () =>
  render(
    <MemoryRouter>
      <PricingPage />
    </MemoryRouter>
  );

test('defaults to starting right away', async () => {
  renderPage();
  fireEvent.click(screen.getByRole('button', { name: /Get 3-Day Pass/ }));
  await waitFor(() => expect(postCheckout).toHaveBeenCalledWith('3day', null));
});

test('sends a later trip date and limits the picker to 12 months', async () => {
  renderPage();
  const input = screen.getByLabelText(/When does your trip start/);
  expect(input).toHaveAttribute('min', todayInFinland());
  expect(input).toHaveAttribute('max', latestStartDate());

  const later = latestStartDate();
  fireEvent.change(input, { target: { value: later } });
  expect(screen.getByText(/starts at 12:00 \(Finnish time\) on this date/)).toBeInTheDocument();

  fireEvent.click(screen.getByRole('button', { name: /Get Week Pass/ }));
  await waitFor(() => expect(postCheckout).toHaveBeenCalledWith('week', later));
});
