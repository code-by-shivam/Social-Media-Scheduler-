import { create } from "zustand";

const DEFAULT_FILTERS = {
  platforms: [],
  socialAccountIds: [],
  statuses: [],
  authorIds: [],
  recurringOnly: false,
  search: "",
};

export const useCalendarStore = create((set, get) => ({
  activeOrganizationId: null,
  viewMode: "dayGridMonth", // dayGridMonth | timeGridWeek | timeGridDay | listWeek
  filterPanelOpen: false,
  draftsPanelOpen: false,
  filters: { ...DEFAULT_FILTERS },

  syncOrganization: (organizationId) => {
    if (get().activeOrganizationId !== organizationId) {
      set({
        activeOrganizationId: organizationId,
        filters: { ...DEFAULT_FILTERS },
      });
    }
  },

  setViewMode: (viewMode) => set({ viewMode }),
  toggleFilterPanel: () => set((s) => ({ filterPanelOpen: !s.filterPanelOpen })),
  setFilterPanelOpen: (open) => set({ filterPanelOpen: open }),
  toggleDraftsPanel: () => set((s) => ({ draftsPanelOpen: !s.draftsPanelOpen })),
  setDraftsPanelOpen: (open) => set({ draftsPanelOpen: open }),

  setFilters: (patch) =>
    set((s) => ({
      filters: { ...s.filters, ...patch },
    })),

  clearFilters: () => set({ filters: { ...DEFAULT_FILTERS } }),
}));
