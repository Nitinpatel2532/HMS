import axios from 'axios';
import { SESSION_EXPIRED_EVENT, tokenStorage } from '../auth/tokenStorage';

// The one place that knows where the backend lives.
export const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '');

const api = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Several requests can fail with 401 at once; refresh the token only once for all of them.
let refreshPromise = null;

function refreshAccessToken() {
  if (!refreshPromise) {
    const refresh = tokenStorage.getRefresh();
    refreshPromise = (
      refresh
        ? axios.post(`${API_BASE_URL}/api/auth/token/refresh/`, { refresh })
        : Promise.reject(new Error('No refresh token'))
    )
      .then(({ data }) => {
        tokenStorage.setTokens(data);
        return data.access;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

const NO_REFRESH_PATHS = ['/auth/login/', '/auth/verify-otp/', '/auth/register/', '/auth/token/refresh/'];

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const isAuthCall = NO_REFRESH_PATHS.some((path) => original?.url?.includes(path));

    if (error.response?.status === 401 && original && !original._retry && !isAuthCall && tokenStorage.getRefresh()) {
      original._retry = true;
      try {
        const access = await refreshAccessToken();
        original.headers.Authorization = `Bearer ${access}`;
        return api(original);
      } catch {
        tokenStorage.clear();
        window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
      }
    }
    return Promise.reject(error);
  },
);

export default api;
