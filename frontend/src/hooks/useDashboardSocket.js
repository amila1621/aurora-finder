import { useCallback, useEffect, useRef, useState } from 'react';
import DashboardSocket from '../services/websocketClient';
import { getLatestSnapshot, getWsTicket } from '../services/apiClient';

// Reconnect backoff: 1s -> 2s -> 4s -> 8s -> ... capped at 30s.
const INITIAL_BACKOFF_MS = 1000;
const MAX_BACKOFF_MS = 30000;
// While disconnected, poll REST as a fallback so the UI keeps getting data.
const FALLBACK_POLL_MS = 15000;

// Couldn't mint a ticket (e.g. token just expired) — returns null so the caller connects
// anonymously rather than not loading the dashboard at all; the tier badge/REST calls
// reflect the real (logged-out) state on their own.
async function mintWsTicket() {
  try {
    const result = await getWsTicket();
    return result.ws_ticket;
  } catch (err) {
    return null;
  }
}

/**
 * THE single source of live data for the whole dashboard. Opens the
 * dashboard WebSocket on mount, updates state on every message, and
 * reconnects with exponential backoff on close/error — while also polling
 * GET /api/dashboard/latest every 15s as a fallback until the socket comes
 * back. No page or widget should fetch anything itself; call this once at
 * the top of the app and pass `data` down as props.
 *
 * @param {string|null} token — auth token (or null for anonymous/free). Passing a new
 *   token (e.g. right after login or a purchase) tears down and reopens the connection
 *   so the client starts receiving the unlocked payload without a manual page refresh.
 * @param {string} tier — the account's current tier. The server trims the payload per connection, so a
 *   tier change on the same token (a pass bought or granted while the tab is open) also reopens the
 *   connection; it is otherwise unused here.
 * @param {string|null} previewTicket — premium preview ticket for a free viewer (see usePremiumPreview). Its
 *   arrival reopens the connection once; the server stops honouring it when it expires, with no reconnect.
 * @returns {{ data: object|null, connected: boolean, usingFallback: boolean, lastUpdated: Date|null }}
 */
export function useDashboardSocket(token = null, tier = 'free', previewTicket = null) {
  const [data, setData] = useState(null);
  const [connected, setConnected] = useState(false);
  const [usingFallback, setUsingFallback] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);

  const socketRef = useRef(null);
  const reconnectTimerRef = useRef(null);
  const backoffRef = useRef(INITIAL_BACKOFF_MS);
  const pollTimerRef = useRef(null);
  const mountedRef = useRef(true);
  const tokenRef = useRef(token);
  tokenRef.current = token;

  const applySnapshot = useCallback((snapshot) => {
    if (!mountedRef.current || !snapshot) return;
    setData(snapshot);
    setLastUpdated(new Date());
  }, []);

  const stopFallbackPolling = useCallback(() => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    setUsingFallback(false);
  }, []);

  const startFallbackPolling = useCallback(() => {
    if (pollTimerRef.current) return; // already polling
    setUsingFallback(true);

    const poll = async () => {
      try {
        const snapshot = await getLatestSnapshot();
        applySnapshot(snapshot);
      } catch (err) {
        // Backend REST also unreachable — the WS reconnect loop keeps
        // trying independently, and we'll retry this poll on the next tick.
      }
    };

    poll(); // fetch immediately so the UI isn't stale while the socket is down
    pollTimerRef.current = setInterval(poll, FALLBACK_POLL_MS);
  }, [applySnapshot]);

  const scheduleReconnect = useCallback(() => {
    if (reconnectTimerRef.current) return; // already scheduled
    const delay = backoffRef.current;
    reconnectTimerRef.current = setTimeout(async () => {
      reconnectTimerRef.current = null;
      backoffRef.current = Math.min(backoffRef.current * 2, MAX_BACKOFF_MS);
      const socket = socketRef.current;
      if (!socket) return;
      // The ticket the socket was built with has likely expired (60s) — reusing it would
      // silently reconnect as free tier, so mint a fresh one first.
      if (tokenRef.current) {
        const ticket = await mintWsTicket();
        if (!mountedRef.current || socketRef.current !== socket) return; // torn down meanwhile
        socket.setToken(ticket);
      }
      socket.connect();
    }, delay);
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    let cancelled = false;
    let socket = null;
    let unsubscribeMessage = () => {};
    let unsubscribeStatus = () => {};

    const start = async () => {
      // The real access token never goes in the WS URL (URLs end up in browser history and
      // proxy/access logs) — exchange it for a 60s single-purpose ticket first. Anonymous
      // (token === null) connections skip this and connect straight through as free tier.
      const wsTicket = token ? await mintWsTicket() : null;
      if (cancelled) return;

      socket = new DashboardSocket('/ws/dashboard', wsTicket, previewTicket);
      socketRef.current = socket;

      unsubscribeMessage = socket.onMessage((snapshot) => {
        applySnapshot(snapshot);
      });

      unsubscribeStatus = socket.onStatusChange((status) => {
        if (!mountedRef.current) return;

        if (status === 'open') {
          setConnected(true);
          backoffRef.current = INITIAL_BACKOFF_MS;
          if (reconnectTimerRef.current) {
            clearTimeout(reconnectTimerRef.current);
            reconnectTimerRef.current = null;
          }
          stopFallbackPolling();
        } else if (status === 'closed' || status === 'error') {
          setConnected(false);
          startFallbackPolling();
          scheduleReconnect(); // mints a fresh ticket before reconnecting
        }
      });

      socket.connect();
    };

    start();

    return () => {
      mountedRef.current = false;
      cancelled = true;
      unsubscribeMessage();
      unsubscribeStatus();
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
      stopFallbackPolling();
      socket?.disconnect();
    };
    // Deliberately re-runs on `token` or `tier` change (login/logout/purchase/grant) so the connection
    // reopens with the new tier — otherwise a just-purchased user would stay on the
    // free payload until a manual refresh. `applySnapshot`/`startFallbackPolling`/
    // `stopFallbackPolling`/`scheduleReconnect` are stable via useCallback.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, tier, previewTicket]);

  return { data, connected, usingFallback, lastUpdated };
}

export default useDashboardSocket;
