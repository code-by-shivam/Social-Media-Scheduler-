import api, { API_BASE_URL } from "@/services/api";

export const authService = {
  async getProviders() {
    const { data } = await api.get("/auth/providers");
    return data;
  },

  async register(payload) {
    const { data } = await api.post("/auth/register", payload);
    return data;
  },

  async login(payload) {
    const { data } = await api.post("/auth/login", payload);
    return data;
  },

  async refresh() {
    const { data } = await api.post("/auth/refresh", null, { _skipAuthRefresh: true });
    return data;
  },

  async logout() {
    const { data } = await api.post("/auth/logout", null, { _skipAuthRefresh: true });
    return data;
  },

  async logoutAll() {
    const { data } = await api.post("/auth/logout-all");
    return data;
  },

  async getMe() {
    const { data } = await api.get("/auth/me");
    return data;
  },

  async getSessions() {
    const { data } = await api.get("/auth/sessions");
    return data;
  },

  async revokeSession(sessionId) {
    const { data } = await api.delete(`/auth/sessions/${sessionId}`);
    return data;
  },

  async changePassword(payload) {
    const { data } = await api.post("/auth/change-password", payload);
    return data;
  },

  async getGooglePendingInfo() {
    const { data } = await api.get("/auth/google/pending");
    return data;
  },

  async completeGoogleRegistration(payload) {
    if (payload?.logo instanceof File) {
      const formData = new FormData();
      Object.entries(payload).forEach(([key, value]) => {
        if (value !== null && value !== undefined) {
          formData.append(key, value);
        }
      });
      const { data } = await api.post("/auth/google/complete-registration", formData);
      return data;
    }
    const { data } = await api.post("/auth/google/complete-registration", payload);
    return data;
  },

  getGoogleLoginUrl() {
    return `${API_BASE_URL}/auth/google`;
  },
};
