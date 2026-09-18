import { useEffect, useMemo, useState } from 'react';
import { getRegionalAurora } from '../services/apiClient';

const POLL_INTERVAL_MS = 50_000; // matches backend SNAPSHOT_INTERVAL_SECONDS default

/**
 * Polls `/api/regional-aurora/latest` for the GeoNames-derived town map (see
 * backend/scripts/build_regional_places.py for how that list is curated).
 *
 * @returns {{ points: object[], bestSpot: object|null, loading: boolean, error: string|null }}
 */
export function useRegionalAurora() {
  const [points, setPoints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;

    function load() {
      getRegionalAurora()
        .then((result) => {
          if (cancelled) return;
          setPoints(result?.points ?? []);
          setError(null);
        })
        .catch((err) => {
          if (cancelled) return;
          setError(err.message || 'Could not load the regional aurora map.');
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
  }, []);

  // Derived, not AI-generated: the highest-scoring point among the ones
  // we already fetched. No separate call, no extra state to keep in sync.
  const bestSpot = useMemo(
    () => (points.length > 0 ? points.reduce((best, p) => (p.score > best.score ? p : best), points[0]) : null),
    [points]
  );

  return { points, bestSpot, loading, error };
}

export default useRegionalAurora;
