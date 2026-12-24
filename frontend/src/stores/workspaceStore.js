import { create } from "zustand";

export const useWorkspaceStore = create((set) => ({
  selectedOrganizationId: null,

  setSelectedOrganizationId: (organizationId) =>
    set({ selectedOrganizationId: organizationId || null }),

  clearWorkspace: () => {
    set({
      selectedOrganizationId: null,
    });
  },
}));
