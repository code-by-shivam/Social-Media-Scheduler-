import api from "@/services/api";

export const organizationService = {
  async listOrganizations() {
    const { data } = await api.get("/organizations");
    return data;
  },

  async createOrganization(payload) {
    if (payload?.logo instanceof File) {
      const formData = new FormData();
      Object.entries(payload).forEach(([key, value]) => {
        if (value !== null && value !== undefined) {
          formData.append(key, value);
        }
      });
      const { data } = await api.post("/organizations", formData);
      return data;
    }
    const { data } = await api.post("/organizations", payload);
    return data;
  },

  async uploadLogo(organizationId, file) {
    const formData = new FormData();
    formData.append("logo", file);
    const { data } = await api.post(`/organizations/${organizationId}/logo`, formData);
    return data;
  },

  async removeLogo(organizationId) {
    const { data } = await api.delete(`/organizations/${organizationId}/logo`);
    return data;
  },

  async getOrganization(organizationId) {
    const { data } = await api.get(`/organizations/${organizationId}`);
    return data;
  },

  async updateOrganization(organizationId, payload) {
    const { data } = await api.patch(`/organizations/${organizationId}`, payload);
    return data;
  },

  async getMyMembership(organizationId) {
    const { data } = await api.get(`/organizations/${organizationId}/membership`);
    return data;
  },

  async listMembers(organizationId) {
    const { data } = await api.get(`/organizations/${organizationId}/members`);
    return data;
  },

  async listMembersPaginated(organizationId, params = {}) {
    const cleaned = { paginated: true };
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        cleaned[key] = value;
      }
    });
    const { data } = await api.get(`/organizations/${organizationId}/members`, {
      params: cleaned,
    });
    return data;
  },

  async getMemberDetail(organizationId, membershipId) {
    const { data } = await api.get(`/organizations/${organizationId}/members/${membershipId}`);
    return data;
  },

  async updateMember(organizationId, membershipId, payload) {
    const { data } = await api.patch(
      `/organizations/${organizationId}/members/${membershipId}`,
      payload
    );
    return data;
  },

  async updateMemberStatus(organizationId, membershipId, status) {
    const { data } = await api.patch(
      `/organizations/${organizationId}/members/${membershipId}/status`,
      { status }
    );
    return data;
  },

  async createMember(organizationId, payload) {
    const { data } = await api.post(`/organizations/${organizationId}/members`, payload);
    return data;
  },

  async removeMember(organizationId, membershipId) {
    const { data } = await api.delete(`/organizations/${organizationId}/members/${membershipId}`);
    return data;
  },
};
