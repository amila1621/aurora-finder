import { useEffect, useState } from 'react';
import { getSnapshotAt } from '../services/apiClient';
import { locationQuery } from './useLocationSelection';

// Matches the backend tick; weather behind it is cached for longer, so this is cheap.
const POLL_MS = 50000;

function keyOf(selection) {
  if (selection.kind === 'place') return `place:${selection.id}`;
  if (selection.kind === 'device') return `device:${selection.lat},${selection.lon}`;
  return null;
}

/**
 * Snapshot for a non-default location, from GET /api/dashboard/at, refreshed every 50s while the
 * tab is visible. The default location isn't handled here — that comes over the WebSocket — so for
 * `{ kind: 'default' }` this does nothing and returns `{ data: null }`.
 *
 * `data` is only ever the snapshot for the *current* selection (never a previous one's), so callers
 * can tell "still loading this location" (`loading`) from "have it". `token` is re-read on change so
 * the response matches the viewer's tier right after login/purchase; `previewTicket` likewise, so a
 * free viewer's premium preview applies straight away rather than at the next 50s poll.
 *
 * @returns {{ data: object|null, loading: boolean, error: Error|null }}
 */
export function useLocationSnapshot(selection, token = null, previewTicket = null) {
  const key = keyOf(selection);
  const [result, setResult] = useState({ key: null, data: null });
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!key) {
      setError(null);
      return undefined;
    }

    setError(null);
    let cancelled = false;
    const query = locationQuery(selection);

    const load = async () => {
      try {
        const snapshot = await getSnapshotAt(query);
        if (cancelled) return;
        setResult({ key, data: snapshot });
        setError(null);
      } catch (err) {
        if (!cancelled) setError(err);
      }
    };

    load();
    const timer = setInterval(() => {
      if (!document.hidden) load();
    }, POLL_MS);

    return () => {
      cancelled = true;
      clearInterval(timer);
    };
    // `selection` is captured via `key`, which changes exactly when its meaningful parts do.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, token, previewTicket]);

  const data = key && result.key === key ? result.data : null;
  return { data, loading: Boolean(key) && !data && !error, error };
}

export default useLocationSnapshot;
