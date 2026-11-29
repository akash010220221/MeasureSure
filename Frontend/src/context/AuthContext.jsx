import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api, { tokenStore, SESSION_EXPIRED_EVENT } from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // true until we know whether a stored session is still valid
  const [initializing, setInitializing] = useState(() => Boolean(tokenStore.refresh));

  // Restore session on first load
  useEffect(() => {
    if (!tokenStore.refresh) return;
    api
      .get("auth/profile/")
      .then(({ data }) => setUser(data))
      .catch(() => tokenStore.clear())
      .finally(() => setInitializing(false));
  }, []);

  // api.js fires this when the refresh token is rejected
  useEffect(() => {
    const onExpired = () => setUser(null);
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  const login = useCallback(async (email, password) => {
    const { data } = await api.post("auth/login/", { email, password });
    tokenStore.set(data);
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (payload) => {
    const { data } = await api.post("auth/register/", payload);
    return data;
  }, []);

  const logout = useCallback(async () => {
    const refresh = tokenStore.refresh;
    try {
      if (refresh) await api.post("auth/logout/", { refresh });
    } catch {
      // Server-side blacklist failed (e.g. token already expired) —
      // clearing local tokens below still logs the user out here.
    } finally {
      tokenStore.clear();
      setUser(null);
    }
  }, []);

  // After a password change the server revokes old tokens and returns new ones
  const replaceTokens = useCallback((tokens) => tokenStore.set(tokens), []);

  const value = useMemo(
    () => ({
      user, initializing, isAuthenticated: Boolean(user),
      login, register, logout, setUser, replaceTokens,
    }),
    [user, initializing, login, register, logout, replaceTokens]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
