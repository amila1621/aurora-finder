import { useCallback, useState } from 'react';

const PLACE_STORAGE_KEY = 'aurorafinder_place';

/** `{ kind: 'default' }` (the tick's location, served over the WebSocket), `{ kind: 'place', id }`
 * or `{ kind: 'device', lat, lon }`. */
export const DEFAULT_SELECTION = { kind: 'default' };

/** The `{ place }` / `{ lat, lon }` shape the API takes for a selection, or `null` for the default. */
export function locationQuery(selection) {
  if (selection.kind === 'place') return { place: selection.id };
  if (selection.kind === 'device') return { lat: selection.lat, lon: selection.lon };
  return null;
}

function readStoredPlace() {
  try {
    return localStorage.getItem(PLACE_STORAGE_KEY);
  } catch (_) {
    return null; // private-browsing/blocked storage — just start on the default
  }
}

function writeStoredPlace(id) {
  try {
    if (id) {
      localStorage.setItem(PLACE_STORAGE_KEY, id);
    } else {
      localStorage.removeItem(PLACE_STORAGE_KEY);
    }
  } catch (_) {
    // ignore — the choice just won't survive a refresh
  }
}

/**
 * Resolves with `{ lat, lon }` from the browser, or rejects with an Error whose message is safe to
 * show. Asking is always the result of a click, so the permission prompt is never a surprise.
 */
export function requestDevicePosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('This browser cannot share its location.'));
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      (err) =>
        reject(
          new Error(
            err.code === 1
              ? 'Location permission was denied. You can allow it in your browser settings.'
              : 'Could not determine your location.'
          )
        ),
      { timeout: 10000, maximumAge: 10 * 60 * 1000 }
    );
  });
}

/**
 * Which location the dashboard shows. A chosen place is remembered across visits. A device
 * location is deliberately not stored (or even kept past the tab): it takes one click per visit,
 * so the browser's permission prompt only ever follows a click.
 *
 * @returns {{ selection: object, locating: boolean, error: string|null,
 *   selectDefault: () => void, selectPlace: (id: string) => void, selectDevice: () => Promise<void> }}
 */
export function useLocationSelection() {
  const [selection, setSelection] = useState(() => {
    const id = readStoredPlace();
    return id ? { kind: 'place', id } : DEFAULT_SELECTION;
  });
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState(null);

  const selectDefault = useCallback(() => {
    writeStoredPlace(null);
    setError(null);
    setSelection(DEFAULT_SELECTION);
  }, []);

  const selectPlace = useCallback((id) => {
    writeStoredPlace(id);
    setError(null);
    setSelection({ kind: 'place', id });
  }, []);

  const selectDevice = useCallback(async () => {
    setLocating(true);
    setError(null);
    try {
      const { lat, lon } = await requestDevicePosition();
      writeStoredPlace(null);
      setSelection({ kind: 'device', lat, lon });
    } catch (err) {
      setError(err.message);
    } finally {
      setLocating(false);
    }
  }, []);

  return { selection, locating, error, selectDefault, selectPlace, selectDevice };
}

export default useLocationSelection;
