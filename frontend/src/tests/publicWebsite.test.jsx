import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";
import ThemeProvider from "@/components/theme/ThemeProvider";
import AboutPage from "@/pages/public/AboutPage";
import FAQPage from "@/pages/public/FAQPage";
import LandingPage from "@/pages/public/LandingPage";
import { useAuthStore } from "@/stores/authStore";
import { useUiStore } from "@/stores/uiStore";

function renderWithProviders(ui, initialEntries = ["/"]) {
  return render(
    <ThemeProvider>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </ThemeProvider>
  );
}

describe("Public Website", () => {
  beforeEach(() => {
    localStorage.clear();
    useUiStore.getState().setThemeMode("light");
    useAuthStore.setState({
      isAuthenticated: false,
      isInitialized: true,
      accessToken: null,
      user: null,
    });
  });

  it("renders LandingPage sections, showcase tabs, and FAQ accordion", () => {
    renderWithProviders(<LandingPage />, ["/"]);

    expect(
      screen.getByRole("heading", { name: /Your social media\. One powerful workspace\./i })
    ).toBeInTheDocument();
    expect(screen.getAllByText("LinkedIn").length).toBeGreaterThan(0);
    expect(screen.getByText("Pinterest")).toBeInTheDocument();
    expect(screen.getByText("Organization Owner")).toBeInTheDocument();
    expect(screen.getByText("Architectural safeguards by design")).toBeInTheDocument();

    // Product showcase tab switching
    const calendarTab = screen.getByRole("tab", { name: "Content Calendar" });
    fireEvent.click(calendarTab);
    expect(calendarTab).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText(/Content Calendar — Workspace Preview/i)).toBeInTheDocument();

    // FAQ accordion toggle
    const platformsBtn = screen.getByRole("button", {
      name: /Which social platforms are supported\?/i,
    });
    expect(platformsBtn).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(platformsBtn);
    expect(platformsBtn).toHaveAttribute("aria-expanded", "true");
  });

  it("renders AboutPage with architecture and technology stack", () => {
    renderWithProviders(<AboutPage />, ["/about"]);

    expect(
      screen.getByRole("heading", {
        name: /A centralized workspace for multi-tenant social publishing/i,
      })
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /System Architecture/i })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Technology Stack/i })).toBeInTheDocument();
    expect(screen.getByText("FastAPI")).toBeInTheDocument();
    expect(screen.getByText("Celery")).toBeInTheDocument();
  });

  it("supports FAQ search, category filters, no-results state, and clear search", () => {
    renderWithProviders(<FAQPage />, ["/faq"]);

    const searchInput = screen.getByLabelText(/Search frequently asked questions/i);
    fireEvent.change(searchInput, { target: { value: "Composio" } });
    expect(screen.getByText(/How are accounts authorized\?/i)).toBeInTheDocument();

    // Category filter + search together
    const publishingFilter = screen.getByRole("button", { name: "Publishing" });
    fireEvent.click(publishingFilter);
    expect(screen.getByText(/No matching questions found/i)).toBeInTheDocument();

    // Clear search resets both search and category
    fireEvent.click(screen.getAllByRole("button", { name: /Clear search/i })[0]);
    expect(screen.getByText(/What is SocialPilot\?/i)).toBeInTheDocument();
  });

  it("switches theme and shows Go to Workspace when authenticated", () => {
    useAuthStore.setState({ isAuthenticated: true });
    renderWithProviders(<LandingPage />, ["/"]);

    expect(screen.getAllByRole("link", { name: /Go to Workspace/i }).length).toBeGreaterThan(0);

    fireEvent.click(screen.getAllByRole("radio", { name: /Dark/i })[0]);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(localStorage.getItem("socialpilot_theme")).toBe("dark");
  });
});
