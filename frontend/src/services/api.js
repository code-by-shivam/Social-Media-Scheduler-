import axios from "axios";
import { queryClient } from "@/lib/queryClient";
import { useAuthStore } from "@/stores/authStore";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

let refreshPromise = null;

const SKIP_REFRESH_PATHS = ["/auth/login", "/auth/register", "/auth/refresh"];

export async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = api
      .post("/auth/refresh", null, { _skipAuthRefresh: true })
      .then((response) => {
        const { access_token, user } = response.data;
        useAuthStore.getState().setAuth(access_token, user);
        return access_token;
      })
      .catch((error) => {
        useAuthStore.getState().clearAuth();
        queryClient.removeQueries({ queryKey: ["auth"] });
        throw error;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (config.data instanceof FormData) {
    delete config.headers["Content-Type"];
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;
    const requestUrl = originalRequest?.url || "";

    const shouldSkip =
      !originalRequest ||
      originalRequest._retry ||
      originalRequest._skipAuthRefresh ||
      SKIP_REFRESH_PATHS.some((path) => requestUrl.includes(path));

    if (status === 401 && !shouldSkip) {
      originalRequest._retry = true;
      try {
        const newToken = await refreshAccessToken();
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return api(originalRequest);
      } catch (refreshError) {
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export function getApiErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  const errors = error?.response?.data?.errors;
  if (Array.isArray(errors) && errors.length > 0 && errors[0]?.msg) {
    return errors[0].msg;
  }
  if (error?.message) {
    return error.message;
  }
  return fallback;
}

export default api;
export { API_BASE_URL };
