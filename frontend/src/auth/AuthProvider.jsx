import { useCallback, useEffect, useMemo, useState } from 'react';
import { authApi, demoApi } from '../api/endpoints';
import { SESSION_EXPIRED_EVENT, tokenStorage } from './tokenStorage';
import { AuthContext } from './useAuth';

export default function AuthProvider({ children }) {
  const [user, setUser] = useState(() => (tokenStorage.getAccess() ? tokenStorage.getUser() : null));
  const [checking, setChecking] = useState(() => Boolean(tokenStorage.getAccess()));

  // On first load, confirm the stored session is still valid and get fresh user data.
  useEffect(() => {
    if (!tokenStorage.getAccess()) return;
    authApi
      .me()
      .then(({ data }) => {
        tokenStorage.setUser(data);
        setUser(data);
      })
      .catch(() => {
        tokenStorage.clear();
        setUser(null);
      })
      .finally(() => setChecking(false));
  }, []);

  useEffect(() => {
    const onExpired = () => setUser(null);
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  const startSession = useCallback((data) => {
    tokenStorage.setTokens(data);
    tokenStorage.setUser(data.user);
    setUser(data.user);
    return data.user;
  }, []);

  // Step 2 of login: the OTP is correct, so the backend sends tokens.
  const completeLogin = useCallback(
    async (email, otp) => startSession((await authApi.verifyOtp(email, otp)).data),
    [startSession],
  );

  // Live demo: sign in as the demo account for a role (no password or OTP).
  const demoLogin = useCallback(async (role) => startSession((await demoApi.login(role)).data), [startSession]);

  const updateUser = useCallback((data) => {
    tokenStorage.setUser(data);
    setUser(data);
  }, []);

  const logout = useCallback(async () => {
    const refresh = tokenStorage.getRefresh();
    try {
      if (refresh) await authApi.logout(refresh);
    } catch {
      // The token may already be expired; signing out locally is enough.
    }
    tokenStorage.clear();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, checking, isAuthenticated: Boolean(user), completeLogin, demoLogin, updateUser, logout }),
    [user, checking, completeLogin, demoLogin, updateUser, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
