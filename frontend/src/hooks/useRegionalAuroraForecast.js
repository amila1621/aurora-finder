import { useEffect, useState } from 'react';
import { getRegionalAuroraForecast } from '../services/apiClient';

const POLL_INTERVAL_MS = 50_000; // matches backend SNAPSHOT_INTERVAL_SECONDS default

/**
 * Polls `/api/regional-aurora/forecast` — a separate hook from `useRegionalAurora` rather
 * than an extension of it, since this call is premium-gated (a 402 for free users is
 * expected/normal, not an error) while the "now" map is always free. Mirrors the
 * `useHistory(from, to, enabled)` pattern: pass `false` and it fetches nothing at all, a
 * client-side courtesy on top of the server-side 402 gate — a free user never fires this
 * request.
 *
 * @param {boolean} enabled — pass `tier === 'premium'`.
 * @returns {{ snapshots: object[], loading: boolean, error: string|null }}
 */
export function useRegionalAuroraForecast(enabled = false) {
  const [snapshots, setSnapshots] = useState([]);
  const [loading, setLoading] = useState(enabled);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!enabled) {
      setLoading(false);
      setSnapshots([]);
      setError(null);
      return;
    }

    let cancelled = false;

    function load() {
      getRegionalAuroraForecast()
        .then((result) => {
          if (cancelled) return;
          const sorted = [...(result?.snapshots ?? [])].sort((a, b) => a.hours_ahead - b.hours_ahead);
          setSnapshots(sorted);
          setError(null);
        })
        .catch((err) => {
          if (cancelled) return;
          setError(err.message || 'Could not load the aurora forecast.');
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }

    load();
    const id = setInterval(load, POLL_INTERVAL_MS);

    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [enabled]);

  return { snapshots, loading, error };
}

export default useRegionalAuroraForecast;
