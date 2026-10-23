// Thin fetch wrapper — the ONLY place in the frontend allowed to call `fetch()`
// directly against the Aurora Finder backend (besides websocketClient.js, which
// wraps native WebSocket instead). No component or hook should ever call
// fetch() on its own — go through the functions exported here.

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Set by AuthContext on login/logout/app-load — attached to every request below.
let authToken = null;

export function setAuthToken(token) {
  authToken = token;
}

// Set by usePremiumPreview while a free viewer's 50s preview is running — lets the
// premium-gated reads (snapshot, history, map forecast) through until it expires server-side.
let previewTicket = null;

export function setPreviewTicket(ticket) {
  previewTicket = ticket;
}

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      // Needed so the browser stores/sends the httpOnly checkout-nonce cookie the backend
      // sets on POST /api/billing/checkout and reads back on GET /api/billing/session-status
      // (frontend/backend are different origins even in dev — different ports).
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
        ...(previewTicket ? { 'X-Aurora-Preview': previewTicket } : {}),
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (err) {
    // Network-level failure (backend down, CORS, offline, etc.)
    throw new Error(`Could not reach the server (${path}).`);
  }

  if (!res.ok) {
    let detail = '';
    try {
      const body = await res.json();
      detail = body?.detail || body?.message || '';
    } catch (_) {
      // response wasn't JSON — ignore, fall back to generic message
    }
    const error = new Error(detail || `Request to ${path} failed (${res.status}).`);
    error.status = res.status;
    throw error;
  }

  if (res.status === 204) return null;

  try {
    return await res.json();
  } catch (_) {
    return null;
  }
}

/** GET /api/dashboard/latest — current DashboardSnapshot (minus `type`). */
export function getLatestSnapshot() {
  return request('/api/dashboard/latest');
}

/** GET /api/places — [{ id, name, city, lat, lon }] the viewer can pick from, sorted by name. */
export function getPlaces() {
  return request('/api/places');
}

/**
 * GET /api/dashboard/at — DashboardSnapshot for a curated place (`{ place: id }`) or a
 * browser-supplied location (`{ lat, lon }`). Kp/solar wind/webcams are still the global values.
 */
export function getSnapshotAt({ place, lat, lon }) {
  const params = new URLSearchParams();
  if (place) {
    params.set('place', place);
  } else {
    params.set('lat', lat);
    params.set('lon', lon);
  }
  return request(`/api/dashboard/at?${params}`);
}

/** GET /api/history/range?from=&to= — persisted snapshots/rollups in range. */
export function getHistoryRange(from, to) {
  const params = new URLSearchParams();
  if (from) params.set('from', from);
  if (to) params.set('to', to);
  const qs = params.toString();
  return request(`/api/history/range${qs ? `?${qs}` : ''}`);
}

/** GET /api/regional-aurora/latest — live aurora score per curated Lapland town. */
export function getRegionalAurora() {
  return request('/api/regional-aurora/latest');
}

/** GET /api/regional-aurora/forecast — premium, gated. Full 0-24h forecast set for the map's time-slider. */
export function getRegionalAuroraForecast() {
  return request('/api/regional-aurora/forecast');
}

/**
 * POST /api/ai/chat — { message } in, { reply } out. Server-side Claude proxy. `location` is the
 * `{ place }` or `{ lat, lon }` the dashboard is showing (omit for the default), so the reply is
 * about those conditions.
 */
export function postChatMessage(message, location = null) {
  return request('/api/ai/chat', {
    method: 'POST',
    body: JSON.stringify({ message, ...(location || {}) }),
  });
}

/** GET /api/health — { status: "ok", service: "aurora-int-api" } */
export function getHealth() {
  return request('/api/health');
}

/**
 * POST /api/billing/checkout — { plan, start_date } in, { checkout_url } out (redirect the browser there).
 * `startDate` is a 'YYYY-MM-DD' Finnish date up to 12 months ahead; null or today = start right away.
 */
export function postCheckout(plan, startDate = null) {
  return request('/api/billing/checkout', {
    method: 'POST',
    body: JSON.stringify(startDate ? { plan, start_date: startDate } : { plan }),
  });
}

/** POST /api/billing/passes/:id/start-date — moves a bought pass that hasn't started yet. */
export function postChangePassStartDate(passId, startDate) {
  return request(`/api/billing/passes/${passId}/start-date`, {
    method: 'POST',
    body: JSON.stringify({ start_date: startDate }),
  });
}

/** GET /api/billing/session-status?session_id= — polled after a Stripe Checkout redirect. */
export function getSessionStatus(sessionId) {
  return request(`/api/billing/session-status?session_id=${encodeURIComponent(sessionId)}`);
}

/** POST /api/auth/login — { email, password } in, { access_token, token_type } out. */
export function postLogin(email, password) {
  return request('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

/** POST /api/auth/set-password — { token, password } in, { access_token, token_type } out. */
export function postSetPassword(token, password) {
  return request('/api/auth/set-password', {
    method: 'POST',
    body: JSON.stringify({ token, password }),
  });
}

/** GET /api/auth/me — { email, tier, entitlement_expires_at }. Requires the auth token to be set. */
export function getMe() {
  return request('/api/auth/me');
}

/**
 * POST /api/auth/ws-ticket — { ws_ticket } out. Exchanges the real access token (sent as the
 * usual Authorization header) for a 60-second single-purpose ticket safe to put in the
 * WebSocket connect URL — see backend `auth/security.py`'s WS_TICKET docstring for why the
 * real token must never travel in a URL.
 */
export function getWsTicket() {
  return request('/api/auth/ws-ticket', { method: 'POST' });
}

/** POST /api/auth/preview-ticket — anonymous; `{ preview_ticket, expires_in }` (seconds). */
export function getPreviewTicket() {
  return request('/api/auth/preview-ticket', { method: 'POST' });
}

export { API_BASE };
