import { useEffect, useRef, useState } from "react";
import { Building2, ChevronDown, Laptop, LogOut, Settings, User } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { useCurrentUser, useLogoutMutation } from "@/hooks/useAuth";

function getInitials(name = "") {
  return (
    name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join("") || "U"
  );
}

export default function ProfileDropdown() {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);
  const { data: user } = useCurrentUser();
  const logoutMutation = useLogoutMutation();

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

  const handleLogout = async () => {
    setOpen(false);
    try {
      await logoutMutation.mutateAsync();
      toast.success("Signed out.");
    } finally {
      navigate("/login", { replace: true });
    }
  };

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label="Open profile menu"
        className="flex items-center gap-1.5 rounded-lg py-1 pr-2 pl-1 transition-colors hover:bg-muted"
      >
        <div className="flex h-7 w-7 items-center justify-center rounded-full bg-brand text-xs font-semibold text-brand-foreground">
          {getInitials(user?.full_name)}
        </div>
        <ChevronDown className="hidden h-3.5 w-3.5 text-muted-foreground sm:block" />
      </button>

      {open && (
        <div
          role="menu"
          className="absolute right-0 z-30 mt-2 w-56 rounded-xl border border-border bg-popover py-1.5 text-popover-foreground shadow-lg"
        >
          <div className="border-b border-border px-3.5 py-2.5">
            <p className="truncate text-xs font-semibold text-popover-foreground">
              {user?.full_name || "Account"}
            </p>
            <p className="truncate text-[11px] text-muted-foreground">
              {user?.email || ""}
            </p>
          </div>

          <Link
            to="/account/profile"
            role="menuitem"
            onClick={() => setOpen(false)}
            className="flex items-center gap-2.5 px-3.5 py-2 text-xs text-popover-foreground transition-colors hover:bg-muted"
          >
            <User className="h-4 w-4 text-muted-foreground" />
            <span>My Profile</span>
          </Link>

          <Link
            to="/account/settings"
            role="menuitem"
            onClick={() => setOpen(false)}
            className="flex items-center gap-2.5 px-3.5 py-2 text-xs text-popover-foreground transition-colors hover:bg-muted"
          >
            <Settings className="h-4 w-4 text-muted-foreground" />
            <span>Account Settings</span>
          </Link>

          <Link
            to="/account/sessions"
            role="menuitem"
            onClick={() => setOpen(false)}
            className="flex items-center gap-2.5 px-3.5 py-2 text-xs text-popover-foreground transition-colors hover:bg-muted"
          >
            <Laptop className="h-4 w-4 text-muted-foreground" />
            <span>Active Sessions</span>
          </Link>

          <Link
            to="/workspaces"
            role="menuitem"
            onClick={() => setOpen(false)}
            className="flex items-center gap-2.5 px-3.5 py-2 text-xs text-popover-foreground transition-colors hover:bg-muted"
          >
            <Building2 className="h-4 w-4 text-muted-foreground" />
            <span>Switch Workspace</span>
          </Link>

          <div className="my-1 border-t border-border" />

          <button
            type="button"
            role="menuitem"
            disabled={logoutMutation.isPending}
            onClick={handleLogout}
            className="flex w-full items-center gap-2.5 px-3.5 py-2 text-left text-xs font-medium text-destructive transition-colors hover:bg-destructive-bg"
          >
            <LogOut className="h-4 w-4" />
            <span>Logout</span>
          </button>
        </div>
      )}
    </div>
  );
}
