import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AppRoutes from "@/routes/AppRoutes";
import api from "@/services/api";
import { authService } from "@/services/authService";
import { useAuthStore } from "@/stores/authStore";

function renderWithRouter(initialEntries = ["/login"]) {
  const testQueryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return render(
    <QueryClientProvider client={testQueryClient}>
      <MemoryRouter initialEntries={initialEntries}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Authentication UI and State", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isAuthenticated: false,
      isInitialized: true,
    });
    vi.spyOn(authService, "getProviders").mockResolvedValue({ google_enabled: false });
  });

  it("validates login form fields and displays loading and error states", async () => {
    const user = userEvent.setup();
    let rejectLogin;
    vi.spyOn(authService, "login").mockImplementation(
      () =>
        new Promise((_, reject) => {
          rejectLogin = reject;
        })
    );

    renderWithRouter(["/login"]);

    await user.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByText(/please enter a valid email address/i)).toBeInTheDocument();
    expect(screen.getByText(/password is required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/email address/i), "alex@example.com");
    await user.type(screen.getByLabelText(/^password$/i), "StrongPassword123!");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(screen.getByRole("button", { name: /signing in/i })).toBeDisabled();

    rejectLogin({
      response: { data: { detail: "Invalid email or password." } },
    });

    expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();
  });

  it("validates registration form fields and password confirmation", async () => {
    const user = userEvent.setup();
    renderWithRouter(["/register"]);

    await user.click(screen.getByRole("button", { name: /create owner account & continue/i }));
    expect(await screen.findByText(/full name must be at least 2 characters/i)).toBeInTheDocument();
    expect(screen.getByText(/please enter a valid email address/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/full name/i), "Alex Morgan");
    await user.type(screen.getByLabelText(/email address/i), "alex@example.com");
    await user.type(screen.getByLabelText(/^password$/i), "StrongPass123");
    await user.type(screen.getByLabelText(/^confirm password$/i), "Mismatch123");
    await user.click(screen.getByRole("button", { name: /create owner account & continue/i }));

    expect(await screen.findByText(/passwords do not match/i)).toBeInTheDocument();
  });

  it("redirects unauthenticated users from protected route to login", async () => {
    renderWithRouter(["/onboarding"]);
    expect(await screen.findByRole("heading", { name: /welcome back/i })).toBeInTheDocument();
  });

  it("restores authenticated session on reload and renders onboarding", async () => {
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isAuthenticated: false,
      isInitialized: false,
    });

    vi.spyOn(api, "post").mockResolvedValueOnce({
      data: {
        access_token: "restored-token",
        user: { id: "u1", full_name: "Alex Morgan", email: "alex@example.com" },
      },
    });
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "u1",
      full_name: "Alex Morgan",
      email: "alex@example.com",
    });

    renderWithRouter(["/onboarding"]);

    expect(await screen.findByRole("heading", { name: /welcome, alex morgan/i })).toBeInTheDocument();
    expect(screen.getByText(/logged in/i)).toBeInTheDocument();
    expect(useAuthStore.getState().accessToken).toBe("restored-token");
  });

  it("clears auth state on session expiration (failed refresh)", async () => {
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isAuthenticated: false,
      isInitialized: false,
    });

    vi.spyOn(api, "post").mockRejectedValueOnce(new Error("Refresh expired"));

    renderWithRouter(["/onboarding"]);

    expect(await screen.findByRole("heading", { name: /welcome back/i })).toBeInTheDocument();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(useAuthStore.getState().accessToken).toBeNull();
  });

  it("logs out and redirects to login while clearing auth state", async () => {
    const user = userEvent.setup();
    useAuthStore.setState({
      accessToken: "active-token",
      user: { id: "u1", full_name: "Alex Morgan", email: "alex@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });

    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "u1",
      full_name: "Alex Morgan",
      email: "alex@example.com",
    });
    vi.spyOn(authService, "logout").mockResolvedValue({ detail: "Logged out successfully." });

    renderWithRouter(["/onboarding"]);

    const logoutBtn = await screen.findByRole("button", { name: /logout/i });
    await user.click(logoutBtn);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /welcome back/i })).toBeInTheDocument();
    });
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(useAuthStore.getState().accessToken).toBeNull();
  });

  it("renders responsive split-screen layout structure on login and register", async () => {
    const { container } = renderWithRouter(["/login"]);
    expect(container.querySelector("aside")).toHaveClass("hidden", "lg:flex", "lg:w-[42%]");
    expect(container.querySelector("header")).toHaveClass("lg:hidden");
    expect(container.querySelector("main")).toHaveClass("lg:w-[58%]");
  });

  it("renders organization hierarchy diagram and updated promotional copy on register", async () => {
    renderWithRouter(["/register"]);

    expect(screen.queryByText(/weekly reach/i)).not.toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /create your organization\. build your team\./i })
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /register as an owner, create your organization, appoint administrators, and manage content creators, marketing teams, and business users with customizable permissions\./i
      )
    ).toBeInTheDocument();

    const diagram = screen.getByLabelText(/organization hierarchy diagram/i);
    expect(diagram).toBeInTheDocument();
    expect(within(diagram).getByText("Owner")).toBeInTheDocument();
    expect(within(diagram).getByText("Organization")).toBeInTheDocument();
    expect(within(diagram).getByText("Admin")).toBeInTheDocument();
    expect(within(diagram).getByText("Content Creator")).toBeInTheDocument();
    expect(within(diagram).getByText("Marketing Team")).toBeInTheDocument();
    expect(within(diagram).getByText("Business User")).toBeInTheDocument();
  });

  it("renders publishing workflow diagram and promotional copy on login", async () => {
    renderWithRouter(["/login"]);

    expect(screen.queryByText(/weekly reach/i)).not.toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /create once\. publish everywhere\./i })
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /manage your social accounts, automate content publishing, and track campaign performance from one workspace\./i
      )
    ).toBeInTheDocument();

    expect(screen.getByLabelText(/publishing workflow diagram/i)).toBeInTheDocument();
    expect(screen.getByText("Create Content")).toBeInTheDocument();
    expect(screen.getByText("Select Accounts")).toBeInTheDocument();
    expect(screen.getByText("Schedule or Publish Now")).toBeInTheDocument();
    expect(screen.getByText("Automated Publishing")).toBeInTheDocument();
    expect(screen.getByText("LinkedIn")).toBeInTheDocument();
    expect(screen.getByText("Facebook")).toBeInTheDocument();
    expect(screen.getByText("Instagram")).toBeInTheDocument();
    expect(screen.getByText("YouTube")).toBeInTheDocument();
    expect(screen.getByText("X / Twitter")).toBeInTheDocument();
  });
});
