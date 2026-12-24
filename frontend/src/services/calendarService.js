import api from "@/services/api";

function buildCalendarParams(params) {
  const sp = new URLSearchParams();
  if (params.start) sp.set("start", params.start);
  if (params.end) sp.set("end", params.end);
  if (params.search) sp.set("search", params.search);
  if (params.recurringOnly) sp.set("recurring_only", "true");
  for (const p of params.platforms || []) sp.append("platforms", p);
  for (const id of params.socialAccountIds || []) sp.append("social_account_ids", id);
  for (const st of params.statuses || []) sp.append("statuses", st);
  for (const aid of params.authorIds || []) sp.append("author_ids", aid);
  return sp;
}

export const calendarService = {
  getEvents: (orgId, params) =>
    api
      .get(`/organizations/${orgId}/calendar/events`, { params: buildCalendarParams(params) })
      .then((r) => r.data),
  getSummary: (orgId, params) =>
    api
      .get(`/organizations/${orgId}/calendar/summary`, { params: buildCalendarParams(params) })
      .then((r) => r.data),
  getUnscheduled: (orgId, params = {}) =>
    api.get(`/organizations/${orgId}/calendar/unscheduled`, { params }).then((r) => r.data),
  checkConflicts: (orgId, payload) =>
    api.post(`/organizations/${orgId}/calendar/check-conflicts`, payload).then((r) => r.data),
  duplicateAsDraft: (orgId, jobId) =>
    api.post(`/organizations/${orgId}/calendar/events/${jobId}/duplicate`).then((r) => r.data),
  acknowledgeConflict: (orgId, payload) =>
    api.post(`/organizations/${orgId}/calendar/audit-conflict-ack`, payload).then((r) => r.data),
};
