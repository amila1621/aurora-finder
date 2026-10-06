import { useEffect, useState } from 'react';
import { getHistoryRange } from '../services/apiClient';

// App.js keeps the desktop and mobile layouts both mounted at once (CSS `hidden md:block` /
// `md:hidden` picks which one's visible, not conditional rendering) — so two widgets asking
// for the same range at the same moment is normal, not a caller bug. Share the in-flight
// promise instead of firing the request twice; dropped once settled, so it's not a cache.
const inFlightRequests = new Map();

function fetchRangeDeduped(from, to) {
  const key = `${from}|${to}`;
  let promise = inFlightRequests.get(key);
  if (!promise) {
    promise = getHistoryRange(from, to).finally(() => inFlightRequests.delete(key));
    inFlightRequests.set(key, promise);
  }
  return promise;
}

/**
 * Fetches persisted history for the Historical page. `from`/`to` are ISO
 * datetime strings; pass `null`/`undefined` to omit either bound.
 *
 * `enabled` (default true) — pass `false` to skip fetching entirely, e.g. when the
 * caller isn't entitled to this endpoint (it's premium-gated server-side and would
 * just 402); avoids firing a doomed request.
 *
 * @returns {{ data: object[], loading: boolean, error: string|null }}
 */
export function useHistory(from, to, enabled = true) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(enabled);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!enabled) {
      setLoading(false);
      setData([]);
      setError(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    fetchRangeDeduped(from, to)
      .then((result) => {
        if (cancelled) return;
        // Backend may return a bare array or a { data: [...] } envelope —
        // accept either without assuming which.
        const rows = Array.isArray(result) ? result : result?.data ?? [];
        setData(rows);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err.message || 'Could not load historical data.');
        setData([]);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [from, to, enabled]);

  return { data, loading, error };
}

export default useHistory;
