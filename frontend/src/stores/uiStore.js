import { create } from "zustand";

const THEME_STORAGE_KEY = "socialpilot_theme";
const SIDEBAR_STORAGE_KEY = "socialpilot_sidebar_collapsed";

export function getSystemTheme() {
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  return "light";
}

function resolveThemeFromMode(mode) {
  if (mode === "light" || mode === "dark") return mode;
  return getSystemTheme();
}

function readStoredThemeMode() {
  try {
    const stored = localStorage.getItem(THEME_STORAGE_KEY);
    if (stored === "light" || stored === "dark" || stored === "system") {
      return stored;
    }
  } catch {
    // Ignore storage errors
  }
  return "system";
}

function readStoredSidebarCollapsed() {
  try {
    return localStorage.getItem(SIDEBAR_STORAGE_KEY) === "true";
  } catch {
    return false;
  }
}

const initialThemeMode = readStoredThemeMode();

export const useUiStore = create((set) => ({
  themeMode: initialThemeMode,
  theme: resolveThemeFromMode(initialThemeMode),
  hasExplicitTheme: initialThemeMode !== "system",
  sidebarCollapsed: readStoredSidebarCollapsed(),
  mobileDrawerOpen: false,

  setThemeMode: (mode) => {
    const validMode = mode === "light" || mode === "dark" || mode === "system" ? mode : "system";
    try {
      localStorage.setItem(THEME_STORAGE_KEY, validMode);
    } catch {
      // Ignore storage errors
    }
    set({
      themeMode: validMode,
      theme: resolveThemeFromMode(validMode),
      hasExplicitTheme: validMode !== "system",
    });
  },

  setTheme: (nextTheme, { persist = true } = {}) => {
    const resolved = nextTheme === "dark" ? "dark" : "light";
    if (persist) {
      try {
        localStorage.setItem(THEME_STORAGE_KEY, resolved);
      } catch {
        // Ignore storage errors
      }
      set({ themeMode: resolved, theme: resolved, hasExplicitTheme: true });
    } else {
      set({ theme: resolved });
    }
  },

  toggleTheme: () =>
    set((state) => {
      const next = state.theme === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(THEME_STORAGE_KEY, next);
      } catch {
        // Ignore storage errors
      }
      return { themeMode: next, theme: next, hasExplicitTheme: true };
    }),

  setSidebarCollapsed: (collapsed) => {
    try {
      localStorage.setItem(SIDEBAR_STORAGE_KEY, String(Boolean(collapsed)));
    } catch {
      // Ignore storage errors
    }
    set({ sidebarCollapsed: Boolean(collapsed) });
  },

  toggleSidebarCollapsed: () =>
    set((state) => {
      const next = !state.sidebarCollapsed;
      try {
        localStorage.setItem(SIDEBAR_STORAGE_KEY, String(next));
      } catch {
        // Ignore storage errors
      }
      return { sidebarCollapsed: next };
    }),

  setMobileDrawerOpen: (open) => set({ mobileDrawerOpen: Boolean(open) }),
}));
