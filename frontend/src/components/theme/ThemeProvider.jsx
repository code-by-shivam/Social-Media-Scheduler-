import { useEffect } from "react";
import { getSystemTheme, useUiStore } from "@/stores/uiStore";

export default function ThemeProvider({ children }) {
  const theme = useUiStore((state) => state.theme);
  const themeMode = useUiStore((state) => state.themeMode);
  const setTheme = useUiStore((state) => state.setTheme);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle("dark", theme === "dark");
    root.style.colorScheme = theme;
  }, [theme]);

  useEffect(() => {
    if (themeMode !== "system" || typeof window.matchMedia !== "function") {
      return undefined;
    }
    setTheme(getSystemTheme(), { persist: false });
    const mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");
    const handleChange = (event) => {
      setTheme(event.matches ? "dark" : "light", { persist: false });
    };
    mediaQuery.addEventListener?.("change", handleChange);
    return () => mediaQuery.removeEventListener?.("change", handleChange);
  }, [themeMode, setTheme]);

  return children;
}
