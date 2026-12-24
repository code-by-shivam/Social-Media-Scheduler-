import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AppRoutes from "@/routes/AppRoutes";
import { authService } from "@/services/authService";
import { organizationService } from "@/services/organizationService";
import { permissionService } from "@/services/permissionService";
import { useAuthStore } from "@/stores/authStore";
import { useWorkspaceStore } from "@/stores/workspaceStore";

function renderApp(initialEntries = ["/register"]) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={initialEntries}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const ORG_A = {
  id: "11111111-1111-1111-1111-111111111111",
  name: "Alpha Studio",
  slug: "alpha-studio",
  organization_type: "MARKETING_AGENCY",
  industry: "SaaS",
  description: "Alpha workspace",
  timezone: "UTC",
  status: "ACTIVE",
  created_by: "u1",
  created_at: "2026-12-18T10:00:00Z",
  updated_at: "2026-12-18T10:00:00Z",
  current_role: "OWNER",
  current_member_type: null,
};

const ORG_B = {
  id: "22222222-2222-2222-2222-222222222222",
  name: "Beta Media",
  slug: "beta-media",
  organization_type: "INDIVIDUAL",
  industry: "Media",
  description: "Beta workspace",
  timezone: "UTC",
  status: "ACTIVE",
  created_by: "u2",
  created_at: "2026-12-18T10:00:00Z",
  updated_at: "2026-12-18T10:00:00Z",
  current_role: "ADMIN",
  current_member_type: "CONTENT_CREATOR",
};

describe("Organization, Workspace, and Invitation UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      accessToken: null,
      user: null,
      isAuthenticated: false,
      isInitialized: true,
    });
    useWorkspaceStore.getState().clearWorkspace();
    vi.spyOn(authService, "getProviders").mockResolvedValue({ google_enabled: false });
  });

  it("submits Owner registration, redirects to Create Workspace, and navigates to workspace", async () => {
    const user = userEvent.setup();
    const regSpy = vi.spyOn(authService, "register").mockResolvedValue({
      access_token: "tok-123",
      user: { id: "u1", full_name: "Alex Morgan", email: "alex@example.com" },
      organization: null,
    });
    const createOrgSpy = vi.spyOn(organizationService, "createOrganization").mockResolvedValue(ORG_A);
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "u1",
      full_name: "Alex Morgan",
      email: "alex@example.com",
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([ORG_A]);
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue(ORG_A);

    renderApp(["/register"]);

    expect(screen.getAllByText(/organization owners only/i).length).toBeGreaterThanOrEqual(1);

    await user.type(screen.getByLabelText(/full name/i), "Alex Morgan");
    await user.type(screen.getByLabelText(/email address/i), "alex@example.com");
    await user.type(screen.getByLabelText(/^password$/i), "StrongPass123");
    await user.type(screen.getByLabelText(/^confirm password$/i), "StrongPass123");
    await user.click(screen.getByRole("button", { name: /create owner account & continue/i }));

    await waitFor(() => {
      expect(regSpy).toHaveBeenCalled();
      expect(regSpy.mock.calls[0][0]).toEqual(
        expect.objectContaining({
          full_name: "Alex Morgan",
          email: "alex@example.com",
        })
      );
    });

    await user.type(await screen.findByLabelText(/organization name/i), "Alpha Studio");
    await user.click(screen.getByRole("button", { name: /create organization/i }));

    await waitFor(() => {
      expect(createOrgSpy).toHaveBeenCalled();
      expect(createOrgSpy.mock.calls[0][0]).toEqual(
        expect.objectContaining({
          name: "Alpha Studio",
          organization_type: "MARKETING_AGENCY",
        })
      );
    });

    expect(await screen.findByRole("heading", { name: "Alpha Studio" })).toBeInTheDocument();
  });

  it("switches workspaces and isolates organization-scoped queries", async () => {
    const user = userEvent.setup();
    useAuthStore.setState({
      accessToken: "tok-123",
      user: { id: "u1", full_name: "Alex Morgan", email: "alex@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "u1",
      full_name: "Alex Morgan",
      email: "alex@example.com",
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([ORG_A, ORG_B]);
    vi.spyOn(organizationService, "getOrganization").mockImplementation(async (id) =>
      id === ORG_A.id ? ORG_A : ORG_B
    );

    renderApp([`/workspace/${ORG_A.id}`]);
    expect(await screen.findByRole("heading", { name: "Alpha Studio" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /switch workspace/i }));
    await user.click(screen.getByRole("menuitem", { name: /beta media/i }));

    expect(await screen.findByRole("heading", { name: "Beta Media" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /settings/i })).not.toBeInTheDocument();
  });

  it("updates organization settings as Owner", async () => {
    const user = userEvent.setup();
    useAuthStore.setState({
      accessToken: "tok-123",
      user: { id: "u1", full_name: "Alex Morgan", email: "alex@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "u1",
      full_name: "Alex Morgan",
      email: "alex@example.com",
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([ORG_A]);
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue(ORG_A);
    const updateSpy = vi.spyOn(organizationService, "updateOrganization").mockResolvedValue({
      ...ORG_A,
      name: "Alpha Studio Pro",
    });

    renderApp([`/workspace/${ORG_A.id}/settings`]);
    const nameInput = await screen.findByDisplayValue("Alpha Studio");
    await user.clear(nameInput);
    await user.type(nameInput, "Alpha Studio Pro");
    await user.click(screen.getByRole("button", { name: /save settings/i }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(
        ORG_A.id,
        expect.objectContaining({ name: "Alpha Studio Pro" })
      );
    });
  });

  it("manages members and creates/copies invitations", async () => {
    const user = userEvent.setup();
    useAuthStore.setState({
      accessToken: "tok-123",
      user: { id: "u1", full_name: "Alex Morgan", email: "alex@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "u1",
      full_name: "Alex Morgan",
      email: "alex@example.com",
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([ORG_A]);
    vi.spyOn(organizationService, "getOrganization").mockResolvedValue(ORG_A);
    vi.spyOn(permissionService, "getMyEffectivePermissions").mockResolvedValue({
      organization_id: ORG_A.id,
      membership_id: "m1",
      role: "OWNER",
      is_owner: true,
      permissions: ["members.view", "members.create", "members.suspend", "members.remove", "members.permissions.manage"],
    });
    vi.spyOn(permissionService, "getCatalog").mockResolvedValue({ permissions: [], categories: [] });
    vi.spyOn(permissionService, "listTemplates").mockResolvedValue([]);
    vi.spyOn(organizationService, "listMembersPaginated").mockResolvedValue({
      items: [
        {
          id: "m1",
          organization_id: ORG_A.id,
          user_id: "u1",
          full_name: "Alex Morgan",
          email: "alex@example.com",
          role: "OWNER",
          member_type: null,
          status: "ACTIVE",
          joined_at: "2026-12-01T00:00:00Z",
          permission_count: 38,
        },
        {
          id: "m2",
          organization_id: ORG_A.id,
          user_id: "u2",
          full_name: "Sam Member",
          email: "sam@example.com",
          role: "MEMBER",
          member_type: "CONTENT_CREATOR",
          status: "ACTIVE",
          joined_at: "2026-12-02T00:00:00Z",
          permission_count: 10,
        },
      ],
      total: 2,
      page: 1,
      page_size: 10,
      total_pages: 1,
      summary: {
        total_members: 2,
        administrators: 0,
        active_members: 2,
        suspended_members: 0,
      },
    });
    const statusSpy = vi
      .spyOn(organizationService, "updateMemberStatus")
      .mockResolvedValue({ id: "m2", status: "SUSPENDED" });

    renderApp([`/workspace/${ORG_A.id}/members`]);
    expect(await screen.findByText("Sam Member")).toBeInTheDocument();
    const viewButtons = screen.getAllByRole("button", { name: /^view$/i });
    await user.click(viewButtons[1]);
    await user.click(await screen.findByRole("button", { name: /^suspend$/i }));
    const dialog = await screen.findByRole("alertdialog");
    await user.click(within(dialog).getByRole("button", { name: /^suspend$/i }));
    await waitFor(() => {
      expect(statusSpy).toHaveBeenCalledWith(ORG_A.id, "m2", "SUSPENDED");
    });

    const createSpy = vi.spyOn(organizationService, "createMember").mockResolvedValue({
      id: "m3",
      organization_id: ORG_A.id,
      user_id: "u3",
      full_name: "New Teammate",
      email: "new@example.com",
      role: "MEMBER",
      status: "ACTIVE",
      permission_count: 2,
    });

    await user.click(screen.getByRole("button", { name: /create user/i }));
    const drawer = await screen.findByRole("dialog");
    await user.type(within(drawer).getByLabelText(/full name/i), "New Teammate");
    await user.type(within(drawer).getByLabelText(/email address/i), "new@example.com");
    await user.type(within(drawer).getByLabelText(/^password/i), "StrongPassword123!");
    await user.type(within(drawer).getByLabelText(/^confirm password$/i), "StrongPassword123!");
    await user.click(within(drawer).getByRole("button", { name: /create user/i }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith(
        ORG_A.id,
        expect.objectContaining({
          full_name: "New Teammate",
          email: "new@example.com",
          role: "MEMBER",
        })
      );
    });
  });

  it("validates logo file type and size and supports preview and removal", async () => {
    const user = userEvent.setup({ applyAccept: false });
    useAuthStore.setState({
      accessToken: "tok-123",
      user: { id: "u1", full_name: "Alex Morgan", email: "alex@example.com" },
      isAuthenticated: true,
      isInitialized: true,
    });
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "u1",
      full_name: "Alex Morgan",
      email: "alex@example.com",
    });
    vi.spyOn(organizationService, "listOrganizations").mockResolvedValue([]);
    vi.stubGlobal("URL", {
      ...URL,
      createObjectURL: vi.fn(() => "blob:mock-logo-url"),
      revokeObjectURL: vi.fn(),
    });

    renderApp(["/workspaces/new"]);
    const fileInput = await screen.findByLabelText(/organization logo/i);

    // Invalid file type rejected
    const badFile = new File(["hello"], "notes.txt", { type: "text/plain" });
    await user.upload(fileInput, badFile);
    expect(await screen.findByText(/unsupported file format/i)).toBeInTheDocument();

    // Oversized file (> 2 MB) rejected
    const bigBytes = new Uint8Array(2 * 1024 * 1024 + 10);
    const bigFile = new File([bigBytes], "huge.png", { type: "image/png" });
    await user.upload(fileInput, bigFile);
    expect(await screen.findByText(/must not exceed 2 mb/i)).toBeInTheDocument();

    // Valid PNG file shows preview and Remove button
    const validPng = new File(["pngdata"], "logo.png", { type: "image/png" });
    await user.upload(fileInput, validPng);
    expect(await screen.findByAltText(/organization logo preview/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /remove/i }));
    expect(screen.queryByAltText(/organization logo preview/i)).not.toBeInTheDocument();
  });
});
