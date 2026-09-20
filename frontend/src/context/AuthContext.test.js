import { act, render, screen, waitFor } from '@testing-library/react';
import { AuthProvider, useAuth } from './AuthContext';
import { getMe } from '../services/apiClient';

jest.mock('../services/apiClient', () => ({
  getMe: jest.fn(),
  postLogin: jest.fn(),
  postSetPassword: jest.fn(),
  setAuthToken: jest.fn(),
}));

function Probe() {
  const { token, tier, email } = useAuth();
  return <div data-testid="state">{`${token ? 'in' : 'out'}|${tier}|${email}`}</div>;
}

let clock;
beforeEach(() => {
  localStorage.clear();
  clock = Date.now();
  jest.spyOn(Date, 'now').mockImplementation(() => clock);
});
afterEach(() => {
  jest.restoreAllMocks();
  jest.clearAllMocks();
});

const renderLoggedIn = () => {
  localStorage.setItem('auroraint_token', 'stored-token');
  return render(
    <AuthProvider>
      <Probe />
    </AuthProvider>
  );
};
const state = () => screen.getByTestId('state').textContent;
const refocus = () => act(async () => { window.dispatchEvent(new Event('focus')); });

test('picks up a premium grant made while the tab was open', async () => {
  getMe
    .mockResolvedValueOnce({ email: 'a@b.c', tier: 'free' })
    .mockResolvedValueOnce({ email: 'a@b.c', tier: 'premium' });
  renderLoggedIn();
  await waitFor(() => expect(state()).toBe('in|free|a@b.c'));

  clock += 16000;
  await refocus();

  await waitFor(() => expect(state()).toBe('in|premium|a@b.c'));
  expect(getMe).toHaveBeenCalledTimes(2);
});

test('does not re-check again within the throttle window', async () => {
  getMe.mockResolvedValue({ email: 'a@b.c', tier: 'free' });
  renderLoggedIn();
  await waitFor(() => expect(state()).toBe('in|free|a@b.c'));

  clock += 5000;
  await refocus();
  expect(getMe).toHaveBeenCalledTimes(1);
});

test('a pass ending elsewhere drops the tab back to free', async () => {
  getMe
    .mockResolvedValueOnce({ email: 'a@b.c', tier: 'premium' })
    .mockResolvedValueOnce({ email: 'a@b.c', tier: 'free' });
  renderLoggedIn();
  await waitFor(() => expect(state()).toBe('in|premium|a@b.c'));

  clock += 16000;
  await refocus();
  await waitFor(() => expect(state()).toBe('in|free|a@b.c'));
});

test('a rejected token logs the tab out', async () => {
  getMe
    .mockResolvedValueOnce({ email: 'a@b.c', tier: 'premium' })
    .mockRejectedValueOnce(Object.assign(new Error('expired'), { status: 401 }));
  renderLoggedIn();
  await waitFor(() => expect(state()).toBe('in|premium|a@b.c'));

  clock += 16000;
  await refocus();
  await waitFor(() => expect(state()).toBe('out|free|null'));
  expect(localStorage.getItem('auroraint_token')).toBeNull();
});

test('a network failure keeps the current tier', async () => {
  getMe
    .mockResolvedValueOnce({ email: 'a@b.c', tier: 'premium' })
    .mockRejectedValueOnce(new Error('offline'));
  renderLoggedIn();
  await waitFor(() => expect(state()).toBe('in|premium|a@b.c'));

  clock += 16000;
  await refocus();
  expect(getMe).toHaveBeenCalledTimes(2);
  expect(state()).toBe('in|premium|a@b.c');
});

test('makes no requests when logged out', async () => {
  render(
    <AuthProvider>
      <Probe />
    </AuthProvider>
  );
  await waitFor(() => expect(state()).toBe('out|free|null'));
  clock += 16000;
  await refocus();
  expect(getMe).not.toHaveBeenCalled();
});
