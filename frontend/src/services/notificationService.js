import api from "@/services/api";

export const notificationService = {
  async listNotifications({
    organizationId = null,
    status = "all",
    category = null,
    search = "",
    dateFrom = null,
    dateTo = null,
    limit = 25,
    offset = 0,
  } = {}) {
    const params = { status, limit, offset };
    if (organizationId) params.organization_id = organizationId;
    if (category) params.category = category;
    if (search && search.trim()) params.search = search.trim();
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    const { data } = await api.get("/notifications", { params });
    return data;
  },

  async getNotificationDetail(notificationId, organizationId = null) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.get(`/notifications/${notificationId}`, { params });
    return data;
  },

  async getUnreadCount(organizationId = null) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.get("/notifications/unread-count", { params });
    return data;
  },

  async markAsRead(notificationId, organizationId = null) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.post(`/notifications/${notificationId}/read`, null, { params });
    return data;
  },

  async markAsUnread(notificationId, organizationId = null) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.post(`/notifications/${notificationId}/unread`, null, { params });
    return data;
  },

  async bulkUpdateReadState({ notificationIds, isRead, organizationId = null }) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.post(
      "/notifications/bulk-read",
      { notification_ids: notificationIds, is_read: isRead },
      { params }
    );
    return data;
  },

  async markAllAsRead(organizationId = null) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.post("/notifications/mark-all-read", null, { params });
    return data;
  },

  async getPreferences(organizationId = null) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.get("/notifications/preferences", { params });
    return data;
  },

  async updatePreferences({
    organizationId = null,
    preferences = [],
    soundEnabled = null,
    restoreDefaults = false,
  }) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.put(
      "/notifications/preferences",
      {
        organization_id: organizationId,
        preferences,
        sound_enabled: soundEnabled,
        restore_defaults: restoreDefaults,
      },
      { params }
    );
    return data;
  },

  async getReminderPreferences(organizationId = null) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.get("/notifications/reminders/preferences", { params });
    return data;
  },

  async updateReminderPreferences({ organizationId = null, ...payload }) {
    const params = organizationId ? { organization_id: organizationId } : {};
    const { data } = await api.put(
      "/notifications/reminders/preferences",
      { organization_id: organizationId, ...payload },
      { params }
    );
    return data;
  },
};
