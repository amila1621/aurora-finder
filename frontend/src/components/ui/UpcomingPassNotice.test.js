import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import UpcomingPassNotice from './UpcomingPassNotice';
import { useAuth } from '../../context/AuthContext';
import { postChangePassStartDate } from '../../services/apiClient';

jest.mock('../../context/AuthContext', () => ({ useAuth: jest.fn() }));
jest.mock('../../services/apiClient', () => ({ postChangePassStartDate: jest.fn() }));

const bought = { id: 7, plan: '3day', starts_at: '2026-12-12T10:00:00Z', expires_at: '2026-12-15T10:00:00Z', can_change_date: true };
const granted = { ...bought, id: 8, can_change_date: false };
const refreshAccount = jest.fn();

afterEach(() => jest.clearAllMocks());

test('renders nothing without upcoming passes', () => {
  useAuth.mockReturnValue({ upcomingPasses: [], refreshAccount });
  const { container } = render(<UpcomingPassNotice />);
  expect(container).toBeEmptyDOMElement();
});

test('shows when the pass starts, in Finnish time', () => {
  useAuth.mockReturnValue({ upcomingPasses: [bought], refreshAccount });
  render(<UpcomingPassNotice />);
  expect(screen.getByText(/12 Dec 2026, 12:00/)).toBeInTheDocument();
});

test('moves a bought pass and refreshes the account', async () => {
  useAuth.mockReturnValue({ upcomingPasses: [bought], refreshAccount });
  postChangePassStartDate.mockResolvedValue({});
  render(<UpcomingPassNotice />);

  fireEvent.click(screen.getByRole('button', { name: 'Change date' }));
  fireEvent.change(screen.getByLabelText('New start date'), { target: { value: '2027-01-20' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save' }));

  await waitFor(() => expect(postChangePassStartDate).toHaveBeenCalledWith(7, '2027-01-20'));
  expect(refreshAccount).toHaveBeenCalled();
});

test('an admin-granted pass has no change button', () => {
  useAuth.mockReturnValue({ upcomingPasses: [granted], refreshAccount });
  render(<UpcomingPassNotice />);
  expect(screen.queryByRole('button', { name: 'Change date' })).not.toBeInTheDocument();
});

test('shows the server error if the change is refused', async () => {
  useAuth.mockReturnValue({ upcomingPasses: [bought], refreshAccount });
  postChangePassStartDate.mockRejectedValue(new Error("This pass has already started, so its date can't be changed"));
  render(<UpcomingPassNotice />);

  fireEvent.click(screen.getByRole('button', { name: 'Change date' }));
  fireEvent.click(screen.getByRole('button', { name: 'Save' }));
  expect(await screen.findByText(/already started/)).toBeInTheDocument();
});
