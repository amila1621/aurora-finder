import { useEffect, useState } from 'react';

const DEFAULT_REFRESH_MS = 60000;

/**
 * An image URL with a changing `_` query value, so the browser refetches a "latest frame" file that keeps the
 * same address. Returns null when there is no url (embed cameras). A new value means a new `src`, so a caller
 * that remembers which src failed retries automatically on the next refresh.
 */
export default function useRefreshingSrc(url, intervalMs = DEFAULT_REFRESH_MS) {
  const [tick, setTick] = useState(() => Date.now());

  useEffect(() => {
    if (!url) return undefined;
    const timer = setInterval(() => setTick(Date.now()), intervalMs);
    return () => clearInterval(timer);
  }, [url, intervalMs]);

  if (!url) return null;
  return `${url}${url.includes('?') ? '&' : '?'}_=${tick}`;
}
