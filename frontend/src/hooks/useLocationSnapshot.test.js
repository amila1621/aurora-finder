import { renderHook, waitFor } from '@testing-library/react';
import { useLocationSnapshot } from './useLocationSnapshot';
import { getSnapshotAt } from '../services/apiClient';

jest.mock('../services/apiClient', () => ({
  getSnapshotAt: jest.fn(),
}));

afterEach(() => jest.clearAllMocks());

test('does nothing for the default location', () => {
  const { result } = renderHook(() => useLocationSnapshot({ kind: 'default' }));
  expect(getSnapshotAt).not.toHaveBeenCalled();
  expect(result.current).toEqual({ data: null, loading: false, error: null });
});

test('fetches a place by id and reports loading until it lands', async () => {
  getSnapshotAt.mockResolvedValue({ location: { city: 'Kemi, Finland' } });
  const { result } = renderHook(() => useLocationSnapshot({ kind: 'place', id: 'kemi' }));

  expect(result.current.loading).toBe(true);
  await waitFor(() => expect(result.current.data).toEqual({ location: { city: 'Kemi, Finland' } }));
  expect(result.current.loading).toBe(false);
  expect(getSnapshotAt).toHaveBeenCalledWith({ place: 'kemi' });
});

test('fetches a device location by coordinates', async () => {
  getSnapshotAt.mockResolvedValue({ location: { city: 'Your location' } });
  renderHook(() => useLocationSnapshot({ kind: 'device', lat: 48.2, lon: 16.4 }));
  await waitFor(() => expect(getSnapshotAt).toHaveBeenCalledWith({ lat: 48.2, lon: 16.4 }));
});

test('never returns the previous location\'s snapshot for a new selection', async () => {
  getSnapshotAt.mockImplementation(({ place }) =>
    place === 'kemi' ? Promise.resolve({ id: 'kemi' }) : new Promise(() => {})
  );
  const { result, rerender } = renderHook(({ sel }) => useLocationSnapshot(sel), {
    initialProps: { sel: { kind: 'place', id: 'kemi' } },
  });
  await waitFor(() => expect(result.current.data).toEqual({ id: 'kemi' }));

  rerender({ sel: { kind: 'place', id: 'tornio' } });
  expect(result.current.data).toBeNull();
  expect(result.current.loading).toBe(true);
});

test('surfaces an error, and clears it when the selection changes', async () => {
  const failure = Object.assign(new Error('busy'), { status: 429 });
  getSnapshotAt.mockRejectedValueOnce(failure).mockReturnValue(new Promise(() => {}));
  const { result, rerender } = renderHook(({ sel }) => useLocationSnapshot(sel), {
    initialProps: { sel: { kind: 'place', id: 'kemi' } },
  });
  await waitFor(() => expect(result.current.error).toBe(failure));
  expect(result.current.loading).toBe(false);

  rerender({ sel: { kind: 'place', id: 'tornio' } });
  expect(result.current.error).toBeNull();
});
