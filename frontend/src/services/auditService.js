import api from "@/services/api";

function cleanParams(params = {}) {
  const cleaned = {};
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      cleaned[key] = value;
    }
  });
  return cleaned;
}

export const auditService = {
  async listAuditLogs(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/audit-logs`, {
      params: cleanParams(params),
    });
    return data;
  },

  async listMyAuditLogs(organizationId, params = {}) {
    const { data } = await api.get(`/organizations/${organizationId}/audit-logs/me`, {
      params: cleanParams(params),
    });
    return data;
  },

  async getAuditLogDetail(organizationId, logId) {
    const { data } = await api.get(`/organizations/${organizationId}/audit-logs/${logId}`);
    return data;
  },

  async exportAuditLogsCsv(organizationId, params = {}) {
    const response = await api.get(`/organizations/${organizationId}/audit-logs/export`, {
      params: cleanParams(params),
      responseType: "blob",
    });
    return response.data;
  },
};
