import { useEffect } from "react";
import { Send, X } from "lucide-react";
import { Link } from "react-router-dom";
import ThemeSwitcher from "@/components/theme/ThemeSwitcher";

export default function MobileNavigation({
  open,
  onClose,
  navItems,
  isAuthenticated,
  onSectionLinkClick,
  isActiveItem,
}) {
  useEffect(() => {
    if (!open) return undefined;
    const handleEsc = (event) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleEsc);
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", handleEsc);
      document.body.style.overflow = originalOverflow;
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 md:hidden"
      role="dialog"
      aria-modal="true"
      aria-label="Mobile navigation"
    >
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/45 backdrop-blur-[1px] transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Drawer panel */}
      <div className="fixed inset-y-0 right-0 flex w-full max-w-xs flex-col border-l border-border bg-card text-card-foreground shadow-xl">
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <Link
            to="/"
            onClick={onClose}
            className="flex items-center gap-2.5"
            aria-label="SocialPilot Home"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <Send className="h-4 w-4" />
            </span>
            <span className="text-[15px] font-semibold tracking-tight text-foreground">
              SocialPilot
            </span>
          </Link>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation menu"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav aria-label="Mobile primary navigation" className="flex-1 overflow-y-auto px-5 py-5">
          <ul className="space-y-1">
            {navItems.map((item) => {
              const active = isActiveItem(item);
              if (item.hash) {
                return (
                  <li key={item.label}>
                    <a
                      href={`/${item.hash}`}
                      onClick={(e) => {
                        onSectionLinkClick(e, item.hash);
                        onClose();
                      }}
                      className={`block rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                        active
                          ? "bg-accent text-accent-foreground font-semibold"
                          : "text-foreground hover:bg-muted"
                      }`}
                    >
                      {item.label}
                    </a>
                  </li>
                );
              }

              return (
                <li key={item.label}>
                  <Link
                    to={item.to}
                    onClick={onClose}
                    className={`block rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                      active
                        ? "bg-accent text-accent-foreground font-semibold"
                        : "text-foreground hover:bg-muted"
                    }`}
                  >
                    {item.label}
                  </Link>
                </li>
              );
            })}
          </ul>

          <div className="mt-6 border-t border-border pt-5">
            <p className="mb-2.5 text-xs font-medium text-muted-foreground">Appearance</p>
            <ThemeSwitcher variant="segmented" />
          </div>

          <div className="mt-6 flex flex-col gap-2.5 border-t border-border pt-5">
            {isAuthenticated ? (
              <Link
                to="/workspaces"
                onClick={onClose}
                className="inline-flex h-10 items-center justify-center rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover"
              >
                Go to Workspace
              </Link>
            ) : (
              <>
                <Link
                  to="/register"
                  onClick={onClose}
                  className="inline-flex h-10 items-center justify-center rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary-hover"
                >
                  Get Started
                </Link>
                <Link
                  to="/login"
                  onClick={onClose}
                  className="inline-flex h-10 items-center justify-center rounded-lg border border-border bg-secondary px-4 text-sm font-medium text-secondary-foreground transition-colors hover:bg-muted"
                >
                  Sign In
                </Link>
              </>
            )}
          </div>
        </nav>
      </div>
    </div>
  );
}
