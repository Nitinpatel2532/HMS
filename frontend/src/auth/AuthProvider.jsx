import { useCallback, useEffect, useMemo, useState } from 'react';
import { authApi } from '../api/endpoints';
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

  // Step 2 of login: the OTP is correct, so the backend sends tokens.
  const completeLogin = useCallback(async (email, otp) => {
    const { data } = await authApi.verifyOtp(email, otp);
    tokenStorage.setTokens(data);
    tokenStorage.setUser(data.user);
    setUser(data.user);
    return data.user;
  }, []);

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
    () => ({ user, checking, isAuthenticated: Boolean(user), completeLogin, updateUser, logout }),
    [user, checking, completeLogin, updateUser, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
