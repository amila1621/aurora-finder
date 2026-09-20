import { useEffect, useState } from 'react';
import { getPlaces } from '../services/apiClient';

/**
 * The curated places the viewer can switch to. Loaded once; on failure the list stays empty and
 * the picker just shows the current location (the default location still works without it).
 *
 * @returns {{ id: string, name: string, city: string, lat: number, lon: number }[]}
 */
export function usePlaces() {
  const [places, setPlaces] = useState([]);

  useEffect(() => {
    let cancelled = false;
    getPlaces()
      .then((result) => {
        if (!cancelled && Array.isArray(result)) setPlaces(result);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  return places;
}

export default usePlaces;
