import { beforeEach, describe, expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import ThemeSwitcher from "@/components/theme/ThemeSwitcher";
import { useUiStore } from "@/stores/uiStore";

describe("Theme System (Warm Ivory Light / Warm Charcoal Dark)", () => {
  beforeEach(() => {
    localStorage.clear();
    useUiStore.getState().setThemeMode("system");
  });

  it("supports Light, Dark, and System modes and persists selection", () => {
    render(<ThemeSwitcher variant="segmented" />);

    fireEvent.click(screen.getByRole("radio", { name: "Dark" }));
    expect(useUiStore.getState().themeMode).toBe("dark");
    expect(useUiStore.getState().theme).toBe("dark");
    expect(localStorage.getItem("socialpilot_theme")).toBe("dark");

    fireEvent.click(screen.getByRole("radio", { name: "Light" }));
    expect(useUiStore.getState().themeMode).toBe("light");
    expect(useUiStore.getState().theme).toBe("light");
    expect(localStorage.getItem("socialpilot_theme")).toBe("light");

    fireEvent.click(screen.getByRole("radio", { name: "System" }));
    expect(useUiStore.getState().themeMode).toBe("system");
    expect(localStorage.getItem("socialpilot_theme")).toBe("system");
  });
});
