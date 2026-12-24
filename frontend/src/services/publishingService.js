import api from "@/services/api";

export const publishingService = {
  publishNow: (orgId, payload) =>
    api.post(`/organizations/${orgId}/publishing/publish-now`, payload).then((r) => r.data),
  schedulePost: (orgId, payload) =>
    api.post(`/organizations/${orgId}/publishing/schedule`, payload).then((r) => r.data),
  listJobs: (orgId, params = {}) =>
    api.get(`/organizations/${orgId}/publishing/jobs`, { params }).then((r) => r.data),
  listHistory: (orgId, params = {}) =>
    api.get(`/organizations/${orgId}/publishing/history`, { params }).then((r) => r.data),
  getJob: (orgId, jobId) =>
    api.get(`/organizations/${orgId}/publishing/jobs/${jobId}`).then((r) => r.data),
  rescheduleJob: (orgId, jobId, payload) =>
    api.post(`/organizations/${orgId}/publishing/jobs/${jobId}/reschedule`, payload).then((r) => r.data),
  cancelJob: (orgId, jobId) =>
    api.post(`/organizations/${orgId}/publishing/jobs/${jobId}/cancel`).then((r) => r.data),
  retryTargets: (orgId, jobId, targetIds = null) =>
    api
      .post(`/organizations/${orgId}/publishing/jobs/${jobId}/retry`, { target_ids: targetIds })
      .then((r) => r.data),
  getTargetAttempts: (orgId, targetId) =>
    api.get(`/organizations/${orgId}/publishing/targets/${targetId}/attempts`).then((r) => r.data),
  listRecurrences: (orgId) =>
    api.get(`/organizations/${orgId}/publishing/recurrences`).then((r) => r.data),
  createRecurrence: (orgId, payload) =>
    api.post(`/organizations/${orgId}/publishing/recurrences`, payload).then((r) => r.data),
  updateRecurrence: (orgId, ruleId, payload) =>
    api.put(`/organizations/${orgId}/publishing/recurrences/${ruleId}`, payload).then((r) => r.data),
  pauseRecurrence: (orgId, ruleId) =>
    api.post(`/organizations/${orgId}/publishing/recurrences/${ruleId}/pause`).then((r) => r.data),
  resumeRecurrence: (orgId, ruleId) =>
    api.post(`/organizations/${orgId}/publishing/recurrences/${ruleId}/resume`).then((r) => r.data),
  cancelRecurrence: (orgId, ruleId) =>
    api.post(`/organizations/${orgId}/publishing/recurrences/${ruleId}/cancel`).then((r) => r.data),
  previewRecurrence: (orgId, payload) =>
    api.post(`/organizations/${orgId}/publishing/recurrences/preview`, payload).then((r) => r.data),
  getHealth: (orgId) =>
    api.get(`/organizations/${orgId}/publishing/health`).then((r) => r.data),
};
