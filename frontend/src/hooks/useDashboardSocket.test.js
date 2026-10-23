import { renderHook, waitFor } from '@testing-library/react';
import { useDashboardSocket } from './useDashboardSocket';
import DashboardSocket from '../services/websocketClient';
import { getLatestSnapshot, getWsTicket } from '../services/apiClient';

jest.mock('../services/websocketClient', () => ({ __esModule: true, default: jest.fn() }));
jest.mock('../services/apiClient', () => ({
  getLatestSnapshot: jest.fn(),
  getWsTicket: jest.fn(),
}));

beforeEach(() => {
  // CRA's jest config resets mock implementations between tests, so this can't live in the factory.
  DashboardSocket.mockImplementation(() => ({
    onMessage: jest.fn(() => () => {}),
    onStatusChange: jest.fn(() => () => {}),
    connect: jest.fn(),
    disconnect: jest.fn(),
  }));
  getWsTicket.mockResolvedValue({ ws_ticket: 'ticket' });
  getLatestSnapshot.mockResolvedValue(null);
});
afterEach(() => jest.clearAllMocks());

test('reopens the connection when the tier changes on the same token', async () => {
  const { rerender } = renderHook(({ token, tier }) => useDashboardSocket(token, tier), {
    initialProps: { token: 'tok', tier: 'free' },
  });
  await waitFor(() => expect(DashboardSocket).toHaveBeenCalledTimes(1));

  rerender({ token: 'tok', tier: 'free' });
  expect(DashboardSocket).toHaveBeenCalledTimes(1);

  rerender({ token: 'tok', tier: 'premium' });
  await waitFor(() => expect(DashboardSocket).toHaveBeenCalledTimes(2));
  expect(getWsTicket).toHaveBeenCalledTimes(2);
});

test('still reopens when the token changes', async () => {
  const { rerender } = renderHook(({ token, tier }) => useDashboardSocket(token, tier), {
    initialProps: { token: null, tier: 'free' },
  });
  await waitFor(() => expect(DashboardSocket).toHaveBeenCalledTimes(1));

  rerender({ token: 'tok', tier: 'premium' });
  await waitFor(() => expect(DashboardSocket).toHaveBeenCalledTimes(2));
});

test('mints a fresh ticket before reconnecting, since the original one expires after 60s', async () => {
  let emitStatus;
  const socket = {
    onMessage: jest.fn(() => () => {}),
    onStatusChange: jest.fn((handler) => {
      emitStatus = handler;
      return () => {};
    }),
    connect: jest.fn(),
    disconnect: jest.fn(),
    setToken: jest.fn(),
  };
  DashboardSocket.mockImplementation(() => socket);
  getWsTicket.mockResolvedValueOnce({ ws_ticket: 'first' }).mockResolvedValueOnce({ ws_ticket: 'fresh' });

  renderHook(() => useDashboardSocket('tok', 'premium'));
  await waitFor(() => expect(socket.connect).toHaveBeenCalledTimes(1));
  expect(DashboardSocket).toHaveBeenCalledWith('/ws/dashboard', 'first', null);

  emitStatus('closed');
  await waitFor(() => expect(socket.connect).toHaveBeenCalledTimes(2), { timeout: 3000 });
  expect(socket.setToken).toHaveBeenCalledWith('fresh');
  expect(DashboardSocket).toHaveBeenCalledTimes(1); // same socket, new ticket — not a remount
});
