import api from "@/services/api";

export const analyticsService = {
  async getOverview(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/overview`, { params });
    return data;
  },

  async getPlatformAnalytics(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/platforms`, {
      params,
    });
    return data;
  },

  async getAccountAnalyticsList(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/accounts`, { params });
    return data;
  },

  async getAccountAnalyticsDetail(organizationId, accountId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/accounts/${accountId}`, {
      params,
    });
    return data;
  },

  async getPostAnalyticsList(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/posts`, { params });
    return data;
  },

  async getPostAnalyticsDetail(organizationId, postId) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/posts/${postId}`);
    return data;
  },

  async getCampaignAnalytics(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/campaigns`, { params });
    return data;
  },

  async getPublishingPerformance(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/publishing`, { params });
    return data;
  },

  async comparePerformance(organizationId, payload) {
    const { data } = await api.post(`/organizations/${organizationId}/analytics/compare`, payload);
    return data;
  },

  async getCapabilities(organizationId) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/capabilities`);
    return data;
  },

  async getSyncStatus(organizationId) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/sync-status`);
    return data;
  },

  async requestManualRefresh(organizationId, payload = {}) {
    const { data } = await api.post(`/organizations/${organizationId}/analytics/sync/refresh`, payload);
    return data;
  },

  async getHistoricalCoverage(organizationId, days = 90) {
    const { data } = await api.get(`/organizations/${organizationId}/analytics/historical-coverage`, {
      params: { days },
    });
    return data;
  },

  async listReports(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/reports`, { params });
    return data;
  },

  async getReportDetails(organizationId, reportId) {
    const { data } = await api.get(`/organizations/${organizationId}/reports/${reportId}`);
    return data;
  },

  async createReport(organizationId, payload) {
    const { data } = await api.post(`/organizations/${organizationId}/reports`, payload);
    return data;
  },

  async retryReport(organizationId, reportId) {
    const { data } = await api.post(`/organizations/${organizationId}/reports/${reportId}/retry`);
    return data;
  },

  async downloadReport(organizationId, reportId, filename) {
    const response = await api.get(`/organizations/${organizationId}/reports/${reportId}/download`, {
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  async deleteReport(organizationId, reportId) {
    await api.delete(`/organizations/${organizationId}/reports/${reportId}`);
  },
};
