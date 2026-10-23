import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { getMe, postLogin, postSetPassword, setAuthToken as setApiAuthToken } from '../services/apiClient';

const AuthContext = createContext(null);
const TOKEN_STORAGE_KEY = 'auroraint_token';
// The tier is re-derived from the server at load and login. This also re-checks it while a tab stays open, so a
// pass that is bought or granted (or ends) elsewhere shows up without a manual refresh.
const TIER_REFRESH_MS = 5 * 60 * 1000;
const MIN_REFRESH_GAP_MS = 15 * 1000;

function readStoredToken() {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch (_) {
    return null; // private-browsing/blocked storage — treat as logged out
  }
}

function writeStoredToken(token) {
  try {
    if (token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch (_) {
    // ignore — session just won't survive a refresh in this browser
  }
}

/**
 * Owns login state for the whole app: the JWT (identity), and `tier` (free/premium,
 * always re-derived server-side from `/api/auth/me` — never trust a cached value for
 * whether premium content should render).
 */
export function AuthProvider({ children }) {
  const [token, setToken] = useState(null);
  const [email, setEmail] = useState(null);
  const [tier, setTier] = useState('free');
  const [upcomingPasses, setUpcomingPasses] = useState([]);
  const [initializing, setInitializing] = useState(true);

  const applySession = useCallback((newToken, me) => {
    setToken(newToken);
    setApiAuthToken(newToken);
    writeStoredToken(newToken);
    setEmail(me?.email ?? null);
    setTier(me?.tier ?? 'free');
    setUpcomingPasses(me?.upcoming_passes ?? []);
  }, []);

  const clearSession = useCallback(() => {
    setToken(null);
    setApiAuthToken(null);
    writeStoredToken(null);
    setEmail(null);
    setTier('free');
    setUpcomingPasses([]);
  }, []);

  useEffect(() => {
    const stored = readStoredToken();
    if (!stored) {
      setInitializing(false);
      return;
    }
    setApiAuthToken(stored);
    getMe()
      .then((me) => applySession(stored, me))
      .catch(() => clearSession())
      .finally(() => setInitializing(false));
    // Runs once on mount to validate any token already in storage.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!token) return undefined;
    let cancelled = false;
    let lastCheck = Date.now();

    const refresh = async () => {
      lastCheck = Date.now();
      try {
        const me = await getMe();
        if (cancelled) return;
        setEmail(me?.email ?? null);
        setTier(me?.tier ?? 'free');
        setUpcomingPasses(me?.upcoming_passes ?? []);
      } catch (err) {
        // A rejected token means the session is over; any other failure (offline, 5xx) keeps what we have.
        if (!cancelled && err?.status === 401) clearSession();
      }
    };
    const refreshIfDue = () => {
      if (Date.now() - lastCheck >= MIN_REFRESH_GAP_MS) refresh();
    };
    const onVisibilityChange = () => {
      if (document.visibilityState === 'visible') refreshIfDue();
    };

    const timer = setInterval(refresh, TIER_REFRESH_MS);
    window.addEventListener('focus', refreshIfDue);
    document.addEventListener('visibilitychange', onVisibilityChange);
    return () => {
      cancelled = true;
      clearInterval(timer);
      window.removeEventListener('focus', refreshIfDue);
      document.removeEventListener('visibilitychange', onVisibilityChange);
    };
  }, [token, clearSession]);

  const login = useCallback(
    async (loginEmail, password) => {
      const { access_token } = await postLogin(loginEmail, password);
      setApiAuthToken(access_token);
      const me = await getMe();
      applySession(access_token, me);
    },
    [applySession]
  );

  const setPasswordAndLogin = useCallback(
    async (signupToken, password) => {
      const { access_token } = await postSetPassword(signupToken, password);
      setApiAuthToken(access_token);
      const me = await getMe();
      applySession(access_token, me);
    },
    [applySession]
  );

  const logout = useCallback(() => {
    clearSession();
  }, [clearSession]);

  // After a change that only the server knows about (e.g. moving a pass's start date).
  const refreshAccount = useCallback(async () => {
    const me = await getMe();
    setTier(me?.tier ?? 'free');
    setUpcomingPasses(me?.upcoming_passes ?? []);
  }, []);

  const value = { token, email, tier, upcomingPasses, initializing, login, logout, setPasswordAndLogin, refreshAccount };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}

export default AuthContext;
