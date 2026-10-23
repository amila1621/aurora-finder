import { useEffect, useState } from 'react';
import { getPreviewTicket, setPreviewTicket } from '../services/apiClient';

// Once per page load, not per mount: Dashboard remounts when the viewer visits /pricing and comes
// back, and that shouldn't hand out another preview.
let previewStarted = false;

/**
 * Free viewers get the premium widgets unlocked for a short while (PREMIUM_PREVIEW_SECONDS on the
 * server, 50s by default) after the page loads, then they lock. The server enforces the window via
 * the ticket's expiry; this hook only mirrors it so the UI locks at the same moment.
 *
 * Waits for the auth check (`initializing`) so a premium account never mints one. The server also
 * refuses a new ticket (429) for 10 min after a preview ends, so a refresh stays locked; any error
 * just leaves the viewer on the free tier.
 *
 * @returns {{ ticket: string|null, active: boolean, secondsLeft: number }} — `ticket` stays set after
 *   the preview ends (the server ignores it by then), so the socket isn't reopened a second time.
 */
export function usePremiumPreview(tier, initializing) {
  const [ticket, setTicket] = useState(null);
  const [endsAt, setEndsAt] = useState(null);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (initializing || tier === 'premium' || previewStarted) return;
    previewStarted = true;
    getPreviewTicket()
      .then((res) => {
        if (!res?.preview_ticket) return;
        setPreviewTicket(res.preview_ticket);
        setTicket(res.preview_ticket);
        setEndsAt(Date.now() + res.expires_in * 1000);
      })
      .catch(() => {
        // Preview disabled (404) or backend unreachable — the dashboard just stays on the free tier.
      });
  }, [tier, initializing]);

  const active = endsAt !== null && now < endsAt;

  useEffect(() => {
    if (!active) return undefined;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [active]);

  useEffect(() => {
    if (endsAt !== null && !active) setPreviewTicket(null);
  }, [endsAt, active]);

  return { ticket, active, secondsLeft: active ? Math.ceil((endsAt - now) / 1000) : 0 };
}

/** Test-only: lets each test start from a fresh page load. */
export function resetPremiumPreviewForTests() {
  previewStarted = false;
}

export default usePremiumPreview;
