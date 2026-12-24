import api from "@/services/api";

export const permissionService = {
  async getCatalog() {
    const { data } = await api.get("/permissions/catalog");
    return data;
  },

  async listTemplates(params = {}) {
    const { data } = await api.get("/permissions/templates", { params });
    return data;
  },

  async getMyEffectivePermissions(organizationId) {
    const { data } = await api.get(`/organizations/${organizationId}/permissions/me`);
    return data;
  },

  async getMemberPermissions(organizationId, membershipId) {
    const { data } = await api.get(
      `/organizations/${organizationId}/members/${membershipId}/permissions`
    );
    return data;
  },

  async updateMemberPermissions(organizationId, membershipId, payload) {
    const { data } = await api.put(
      `/organizations/${organizationId}/members/${membershipId}/permissions`,
      payload
    );
    return data;
  },
};
