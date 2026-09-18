import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { getMe, postLogin, postSetPassword, setAuthToken as setApiAuthToken } from '../services/apiClient';

const AuthContext = createContext(null);
const TOKEN_STORAGE_KEY = 'auroraint_token';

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
  const [initializing, setInitializing] = useState(true);

  const applySession = useCallback((newToken, me) => {
    setToken(newToken);
    setApiAuthToken(newToken);
    writeStoredToken(newToken);
    setEmail(me?.email ?? null);
    setTier(me?.tier ?? 'free');
  }, []);

  const clearSession = useCallback(() => {
    setToken(null);
    setApiAuthToken(null);
    writeStoredToken(null);
    setEmail(null);
    setTier('free');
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

  const value = { token, email, tier, initializing, login, logout, setPasswordAndLogin };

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
