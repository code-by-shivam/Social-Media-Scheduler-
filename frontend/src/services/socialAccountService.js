import api from "@/services/api";

export async function listSocialAccounts(organizationId, params = {}) {
  const response = await api.get(`/organizations/${organizationId}/social-accounts`, { params });
  return response.data;
}

export async function getSocialAccountsSummary(organizationId) {
  const response = await api.get(`/organizations/${organizationId}/social-accounts/summary`);
  return response.data;
}

export async function listSupportedPlatforms(organizationId) {
  const response = await api.get(`/organizations/${organizationId}/social-accounts/platforms`);
  return response.data;
}

export async function initiateConnectAccount(organizationId, platform) {
  const response = await api.post(`/organizations/${organizationId}/social-accounts/connect`, {
    platform,
  });
  return response.data;
}

export async function getConnectionAttempt(organizationId, attemptId) {
  const response = await api.get(
    `/organizations/${organizationId}/social-accounts/connection-attempts/${attemptId}`
  );
  return response.data;
}

export async function completeComposioCallback(params) {
  const response = await api.get("/integrations/composio/callback", { params });
  return response.data;
}

export async function getSocialAccountDetail(organizationId, accountId) {
  const response = await api.get(`/organizations/${organizationId}/social-accounts/${accountId}`);
  return response.data;
}

export async function syncSocialAccount(organizationId, accountId) {
  const response = await api.post(
    `/organizations/${organizationId}/social-accounts/${accountId}/sync`
  );
  return response.data;
}

export async function reconnectSocialAccount(organizationId, accountId) {
  const response = await api.post(
    `/organizations/${organizationId}/social-accounts/${accountId}/reconnect`
  );
  return response.data;
}

export async function disconnectSocialAccount(organizationId, accountId) {
  const response = await api.post(
    `/organizations/${organizationId}/social-accounts/${accountId}/disconnect`
  );
  return response.data;
}

export async function getAccountAssignments(organizationId, accountId) {
  const response = await api.get(
    `/organizations/${organizationId}/social-accounts/${accountId}/assignments`
  );
  return response.data;
}

export async function updateAccountAssignments(organizationId, accountId, membershipIds) {
  const response = await api.put(
    `/organizations/${organizationId}/social-accounts/${accountId}/assignments`,
    { membership_ids: membershipIds }
  );
  return response.data;
}

export async function getMemberSocialAccounts(organizationId, membershipId) {
  const response = await api.get(
    `/organizations/${organizationId}/members/${membershipId}/social-accounts`
  );
  return response.data;
}

export async function updateMemberSocialAccounts(organizationId, membershipId, socialAccountIds) {
  const response = await api.put(
    `/organizations/${organizationId}/members/${membershipId}/social-accounts`,
    { social_account_ids: socialAccountIds }
  );
  return response.data;
}
