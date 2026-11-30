import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api, { tokenStore, refreshAccessToken, SESSION_EXPIRED_EVENT } from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // true until we know whether this browser still has a valid session cookie
  const [initializing, setInitializing] = useState(() => tokenStore.hasSession);

  // Restore session on first load: the access token is only kept in memory,
  // so get a new one from the httpOnly refresh cookie, then load the profile.
  useEffect(() => {
    if (!tokenStore.hasSession) return;
    refreshAccessToken()
      .then(() => api.get("auth/profile/"))
      .then(({ data }) => setUser(data))
      .catch(() => tokenStore.clear())
      .finally(() => setInitializing(false));
  }, []);

  // api.js fires this when the refresh cookie is rejected
  useEffect(() => {
    const onExpired = () => setUser(null);
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  // A finished sign-in: keep the access token in memory (the refresh token
  // arrives as an httpOnly cookie) and load the user.
  const startSession = useCallback((data) => {
    tokenStore.setAccess(data.access);
    setUser(data.user);
    return data.user;
  }, []);

  /**
   * Step 1 of sign-in. Returns { otp } when the server emailed a one-time code
   * (finish with verifyOtp), or { user } when no code is needed.
   */
  const login = useCallback(async (email, password) => {
    const { data } = await api.post("auth/login/", { email, password });
    if (data.otp_required) return { otp: data };
    return { user: startSession(data) };
  }, [startSession]);

  /** Creates the account; the response carries the email-verification code challenge. */
  const register = useCallback(async (payload) => {
    const { data } = await api.post("auth/register/", payload);
    return data;
  }, []);

  /** Step 2: the emailed code. Signs the user in and returns them. */
  const verifyOtp = useCallback(async (challenge, code) => {
    const { data } = await api.post("auth/otp/verify/", { challenge, code });
    return startSession(data);
  }, [startSession]);

  const resendOtp = useCallback(async (challenge) => {
    const { data } = await api.post("auth/otp/resend/", { challenge });
    return data;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("auth/logout/");    // blacklists the cookie's token and clears the cookie
    } catch {
      // Even if the server call fails, forget the session in this browser
    } finally {
      tokenStore.clear();
      setUser(null);
    }
  }, []);

  // After a password change the server revokes old sessions and issues a new one
  const replaceTokens = useCallback((data) => tokenStore.setAccess(data.access), []);

  const value = useMemo(
    () => ({
      user, initializing, isAuthenticated: Boolean(user),
      login, register, verifyOtp, resendOtp, logout, setUser, replaceTokens,
    }),
    [user, initializing, login, register, verifyOtp, resendOtp, logout, replaceTokens]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
