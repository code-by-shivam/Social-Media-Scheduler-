import api from "@/services/api";

export const postService = {
  listPosts: (orgId) => api.get(`/organizations/${orgId}/posts`).then((r) => r.data),
  getPost: (orgId, postId) => api.get(`/organizations/${orgId}/posts/${postId}`).then((r) => r.data),
  createPost: (orgId, payload) => api.post(`/organizations/${orgId}/posts`, payload).then((r) => r.data),
  updatePost: (orgId, postId, payload) =>
    api.put(`/organizations/${orgId}/posts/${postId}`, payload).then((r) => r.data),
  submitForApproval: (orgId, postId) =>
    api.post(`/organizations/${orgId}/posts/${postId}/submit-approval`).then((r) => r.data),
  approvePost: (orgId, postId) =>
    api.post(`/organizations/${orgId}/posts/${postId}/approve`).then((r) => r.data),
  rejectPost: (orgId, postId, reason) =>
    api.post(`/organizations/${orgId}/posts/${postId}/reject`, { reason }).then((r) => r.data),
  listMedia: (orgId) => api.get(`/organizations/${orgId}/media`).then((r) => r.data),
  uploadMedia: (orgId, file) => {
    const formData = new FormData();
    formData.append("file", file);
    return api.post(`/organizations/${orgId}/media`, formData).then((r) => r.data);
  },
  getApprovalPolicy: (orgId) =>
    api.get(`/organizations/${orgId}/approval-policy`).then((r) => r.data),
};
