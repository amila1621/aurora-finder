import { act, renderHook, waitFor } from '@testing-library/react';
import { usePremiumPreview, resetPremiumPreviewForTests } from './usePremiumPreview';
import { getPreviewTicket, setPreviewTicket } from '../services/apiClient';

jest.mock('../services/apiClient', () => ({
  getPreviewTicket: jest.fn(),
  setPreviewTicket: jest.fn(),
}));

beforeEach(() => {
  resetPremiumPreviewForTests();
  getPreviewTicket.mockResolvedValue({ preview_ticket: 'pv', expires_in: 50 });
});
afterEach(() => {
  jest.clearAllMocks();
  jest.useRealTimers();
});

test('unlocks for a free viewer, then locks when the window ends', async () => {
  jest.useFakeTimers();
  const { result } = renderHook(() => usePremiumPreview('free', false));
  await waitFor(() => expect(result.current.active).toBe(true));
  expect(result.current.ticket).toBe('pv');
  expect(setPreviewTicket).toHaveBeenCalledWith('pv');

  act(() => jest.advanceTimersByTime(51000));
  expect(result.current.active).toBe(false);
  expect(result.current.ticket).toBe('pv'); // kept so the socket isn't reopened again
  expect(setPreviewTicket).toHaveBeenLastCalledWith(null);
});

test('waits for the auth check and never mints for premium', async () => {
  const { rerender } = renderHook(({ tier, init }) => usePremiumPreview(tier, init), {
    initialProps: { tier: 'free', init: true },
  });
  rerender({ tier: 'premium', init: false });
  await act(async () => {});
  expect(getPreviewTicket).not.toHaveBeenCalled();
});

test('only runs once per page load, even if the dashboard remounts', async () => {
  const first = renderHook(() => usePremiumPreview('free', false));
  await waitFor(() => expect(first.result.current.active).toBe(true));
  first.unmount();

  const second = renderHook(() => usePremiumPreview('free', false));
  await act(async () => {});
  expect(getPreviewTicket).toHaveBeenCalledTimes(1);
  expect(second.result.current.active).toBe(false);
});
