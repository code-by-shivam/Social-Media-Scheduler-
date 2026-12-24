import api from "@/services/api";

export const campaignService = {
  listCampaigns: (orgId, params = {}) =>
    api.get(`/organizations/${orgId}/campaigns`, { params }).then((r) => r.data),
  getCampaign: (orgId, campaignId) =>
    api.get(`/organizations/${orgId}/campaigns/${campaignId}`).then((r) => r.data),
  createCampaign: (orgId, payload) =>
    api.post(`/organizations/${orgId}/campaigns`, payload).then((r) => r.data),
  updateCampaign: (orgId, campaignId, payload) =>
    api.put(`/organizations/${orgId}/campaigns/${campaignId}`, payload).then((r) => r.data),
  getPendingImpact: (orgId, campaignId) =>
    api.get(`/organizations/${orgId}/campaigns/${campaignId}/pending-impact`).then((r) => r.data),
  pauseCampaign: (orgId, campaignId) =>
    api.post(`/organizations/${orgId}/campaigns/${campaignId}/pause`).then((r) => r.data),
  resumeCampaign: (orgId, campaignId, missedPolicy) =>
    api
      .post(`/organizations/${orgId}/campaigns/${campaignId}/resume`, {
        missed_policy: missedPolicy,
      })
      .then((r) => r.data),
  archiveCampaign: (orgId, campaignId) =>
    api.post(`/organizations/${orgId}/campaigns/${campaignId}/archive`).then((r) => r.data),
  assignMembers: (orgId, campaignId, membershipIds) =>
    api
      .post(`/organizations/${orgId}/campaigns/${campaignId}/members`, {
        membership_ids: membershipIds,
      })
      .then((r) => r.data),
  removeMember: (orgId, campaignId, membershipId) =>
    api
      .delete(`/organizations/${orgId}/campaigns/${campaignId}/members/${membershipId}`)
      .then((r) => r.data),
  updateAccounts: (orgId, campaignId, socialAccountIds) =>
    api
      .put(`/organizations/${orgId}/campaigns/${campaignId}/accounts`, {
        social_account_ids: socialAccountIds,
      })
      .then((r) => r.data),
  listCampaignPosts: (orgId, campaignId, params = {}) =>
    api
      .get(`/organizations/${orgId}/campaigns/${campaignId}/posts`, { params })
      .then((r) => r.data),
  associatePosts: (orgId, campaignId, postIds) =>
    api
      .post(`/organizations/${orgId}/campaigns/${campaignId}/posts`, { post_ids: postIds })
      .then((r) => r.data),
  removePost: (orgId, campaignId, postId) =>
    api
      .delete(`/organizations/${orgId}/campaigns/${campaignId}/posts/${postId}`)
      .then((r) => r.data),
  listActivity: (orgId, campaignId) =>
    api.get(`/organizations/${orgId}/campaigns/${campaignId}/activity`).then((r) => r.data),
};
