import { create } from "zustand";

const MAX_SEEN_IDS = 500;

export const useNotificationStore = create((set, get) => ({
  wsStatus: "disconnected", // connected | connecting | reconnecting | disconnected
  unreadCount: 0,
  soundEnabled: false,
  muted: false,
  seenEventIds: new Set(),

  setWsStatus: (wsStatus) => set({ wsStatus }),
  setUnreadCount: (unreadCount) => set({ unreadCount: Math.max(0, Number(unreadCount) || 0) }),
  setSoundEnabled: (soundEnabled) => set({ soundEnabled: Boolean(soundEnabled) }),
  setMuted: (muted) => set({ muted: Boolean(muted) }),

  markEventSeen: (eventId) => {
    if (!eventId) return true;
    const current = get().seenEventIds;
    if (current.has(eventId)) return false;
    const next = new Set(current);
    next.add(eventId);
    if (next.size > MAX_SEEN_IDS) {
      const oldest = next.values().next().value;
      next.delete(oldest);
    }
    set({ seenEventIds: next });
    return true;
  },

  resetNotificationsState: () =>
    set({
      wsStatus: "disconnected",
      unreadCount: 0,
      seenEventIds: new Set(),
    }),
}));
