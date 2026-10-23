// Small, framework-agnostic wrapper around native WebSocket. Deliberately not
// a React hook — `useDashboardSocket` owns the React lifecycle/reconnect
// policy, this class just owns the socket itself so it's independently
// testable/reusable.

const WS_BASE = process.env.REACT_APP_WS_URL || 'ws://localhost:8000';

export default class DashboardSocket {
  constructor(path = '/ws/dashboard', token = null, preview = null) {
    // Browser WebSocket can't set custom headers, so *something* has to travel as a query
    // param — but `token` here must be a short-lived ws_ticket (see apiClient.getWsTicket),
    // never the real long-lived access token: URLs end up in browser history and
    // proxy/access logs, so a durable bearer credential must never be placed here.
    // `preview` is a premium preview ticket (see usePremiumPreview) — anonymous and 50s-lived, so
    // the same URL rule applies.
    this.path = path;
    this.preview = preview;
    this.setToken(token);
    this.ws = null;
    this._messageHandlers = new Set();
    this._statusHandlers = new Set();
    this._manuallyClosed = false;
  }

  /** Swaps the ticket used by the next connect() — tickets expire after 60s, so reconnects need a fresh one. */
  setToken(token) {
    const params = new URLSearchParams();
    if (token) params.set('token', token);
    if (this.preview) params.set('preview', this.preview);
    const query = params.toString();
    this.url = query ? `${WS_BASE}${this.path}?${query}` : `${WS_BASE}${this.path}`;
  }

  /** Opens the connection. Safe to call again after disconnect(). */
  connect() {
    this._manuallyClosed = false;

    try {
      this.ws = new WebSocket(this.url);
    } catch (err) {
      this._emitStatus('error', err);
      return;
    }

    this.ws.onopen = () => this._emitStatus('open');

    this.ws.onclose = (event) => {
      if (this._manuallyClosed) return;
      this._emitStatus('closed', event);
    };

    this.ws.onerror = (event) => {
      this._emitStatus('error', event);
    };

    this.ws.onmessage = (event) => {
      let data;
      try {
        data = JSON.parse(event.data);
      } catch (err) {
        return; // malformed frame — ignore rather than crash the UI
      }
      this._messageHandlers.forEach((handler) => handler(data));
    };
  }

  /** Closes the connection and suppresses further status events from it. */
  disconnect() {
    this._manuallyClosed = true;
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  /** Subscribe to parsed JSON messages. Returns an unsubscribe function. */
  onMessage(handler) {
    this._messageHandlers.add(handler);
    return () => this._messageHandlers.delete(handler);
  }

  /**
   * Subscribe to connection status changes: 'open' | 'closed' | 'error'.
   * Returns an unsubscribe function.
   */
  onStatusChange(handler) {
    this._statusHandlers.add(handler);
    return () => this._statusHandlers.delete(handler);
  }

  get readyState() {
    return this.ws ? this.ws.readyState : WebSocket.CLOSED;
  }

  _emitStatus(status, detail) {
    this._statusHandlers.forEach((handler) => handler(status, detail));
  }
}

export { WS_BASE };
