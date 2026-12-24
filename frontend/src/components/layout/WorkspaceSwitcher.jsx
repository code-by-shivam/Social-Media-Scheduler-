import { useEffect, useRef, useState } from "react";
import { Check, ChevronsUpDown, Plus } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import OrganizationLogoAvatar from "@/components/common/OrganizationLogoAvatar";
import { ROLE_LABELS } from "@/constants/organization";
import { useOrganizations } from "@/hooks/useOrganizations";
import { useWorkspaceStore } from "@/stores/workspaceStore";

export default function WorkspaceSwitcher({
  organizationId,
  currentOrg,
  collapsed = false,
  onNavigate,
}) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);
  const { data: organizations = [] } = useOrganizations();
  const setSelectedOrganizationId = useWorkspaceStore((state) => state.setSelectedOrganizationId);

  useEffect(() => {
    if (!open) return undefined;
    const handleOutside = (event) => {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, [open]);

  const activeOrg =
    currentOrg || organizations.find((org) => org.id === organizationId) || organizations[0];
  const canCreateWorkspace =
    organizations.length === 0 || organizations.some((org) => org.current_role === "OWNER");

  const handleSelect = (orgId) => {
    setOpen(false);
    setSelectedOrganizationId(orgId);
    onNavigate?.();
    navigate(`/workspace/${orgId}`);
  };

  if (!activeOrg) {
    return (
      <Link
        to="/workspaces/new"
        onClick={onNavigate}
        className={`flex items-center justify-center gap-2 rounded-lg border border-sidebar-border bg-sidebar-hover px-2.5 py-2 text-xs font-medium text-sidebar-foreground transition-colors hover:border-sidebar-active ${
          collapsed ? "h-10 w-10 p-0" : "w-full"
        }`}
        title="Create Workspace"
      >
        <Plus className="h-4 w-4 shrink-0" />
        {!collapsed && <span>Create Workspace</span>}
      </Link>
    );
  }

  return (
    <div ref={containerRef} className="relative">
      {collapsed ? (
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-label={`Switch Workspace (${activeOrg.name})`}
          title={`${activeOrg.name} — Switch Workspace`}
          className="flex h-10 w-10 items-center justify-center rounded-lg border border-sidebar-border bg-sidebar-hover text-sidebar-foreground transition-colors hover:border-sidebar-active"
        >
          <OrganizationLogoAvatar
            organization={activeOrg}
            className="h-7 w-7 rounded-md"
            iconClassName="h-3.5 w-3.5"
          />
        </button>
      ) : (
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-label="Switch Workspace"
          className="flex w-full items-center justify-between gap-2 rounded-lg border border-sidebar-border bg-sidebar-hover px-2.5 py-2 text-left transition-colors hover:border-sidebar-active"
        >
          <div className="flex min-w-0 items-center gap-2.5">
            <OrganizationLogoAvatar
              organization={activeOrg}
              className="h-7 w-7 shrink-0 rounded-md"
              iconClassName="h-3.5 w-3.5"
            />
            <div className="min-w-0">
              <p className="truncate text-[13px] font-medium leading-tight text-sidebar-foreground">
                {activeOrg.name}
              </p>
              <p className="truncate text-[11px] font-medium text-sidebar-muted">
                {ROLE_LABELS[activeOrg.current_role] || activeOrg.current_role || "Member"}
              </p>
            </div>
          </div>
          <ChevronsUpDown className="h-4 w-4 shrink-0 text-sidebar-muted" />
        </button>
      )}

      {open && (
        <div
          role="menu"
          className={`z-40 rounded-lg border border-sidebar-border bg-sidebar py-1 shadow-xl ${
            collapsed ? "absolute top-0 left-12 w-56" : "absolute right-0 left-0 mt-1.5"
          }`}
        >
          <div className="px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-sidebar-muted">
            Workspaces
          </div>
          <div className="max-h-56 overflow-y-auto">
            {organizations.map((org) => {
              const isSelected = org.id === activeOrg.id;
              return (
                <button
                  key={org.id}
                  type="button"
                  role="menuitem"
                  onClick={() => handleSelect(org.id)}
                  className={`flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs transition-colors hover:bg-sidebar-hover ${
                    isSelected ? "font-medium text-sidebar-foreground" : "text-sidebar-muted"
                  }`}
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <OrganizationLogoAvatar
                      organization={org}
                      className="h-5 w-5 shrink-0 rounded-sm"
                      iconClassName="h-3 w-3"
                    />
                    <div className="min-w-0">
                      <p className="truncate">{org.name}</p>
                      <p className="text-[10px] text-sidebar-muted">
                        {ROLE_LABELS[org.current_role] || org.current_role}
                      </p>
                    </div>
                  </div>
                  {isSelected && <Check className="h-3.5 w-3.5 shrink-0 text-[#D0AC80]" />}
                </button>
              );
            })}
          </div>
          {canCreateWorkspace && (
            <>
              <div className="my-1 border-t border-sidebar-border" />
              <Link
                to="/workspaces/new"
                onClick={() => {
                  setOpen(false);
                  onNavigate?.();
                }}
                className="flex items-center gap-2 px-3 py-2 text-xs font-medium text-[#D0AC80] transition-colors hover:bg-sidebar-hover hover:text-[#DEC09A]"
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Create Workspace</span>
              </Link>
            </>
          )}
        </div>
      )}
    </div>
  );
}
