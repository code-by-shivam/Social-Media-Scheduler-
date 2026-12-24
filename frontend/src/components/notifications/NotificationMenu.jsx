import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  Bell,
  BellOff,
  Check,
  CheckCheck,
  RefreshCw,
  Settings,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import ConnectionStatusPill from "@/components/notifications/ConnectionStatusPill";
import {
  useMarkAllNotificationsRead,
  useMarkNotificationRead,
  useNotificationsList,
} from "@/hooks/useNotifications";
import { useNotificationStore } from "@/stores/notificationStore";
import {
  formatExactOrgTime,
  formatRelativeTime,
  resolveNotificationAction,
  SEVERITY_META,
} from "@/utils/notificationPresentation";

export default function NotificationMenu({
  organizationId = null,
  organizationTimezone = "UTC",
}) {
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState("all");
  const containerRef = useRef(null);
  const navigate = useNavigate();

  const unreadCount = useNotificationStore((state) => state.unreadCount);

  const {
    data,
    isLoading,
    isError,
    refetch,
  } = useNotificationsList(
    {
      organizationId,
      status: tab,
      limit: 8,
      offset: 0,
    },
    { enabled: open }
  );

  const markReadMutation = useMarkNotificationRead(organizationId);
  const markAllMutation = useMarkAllNotificationsRead(organizationId);

  useEffect(() => {
    if (!open) return undefined;
    const handleOutside = (event) => {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setOpen(false);
      }
    };
    const handleEsc = (event) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleEsc);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleEsc);
    };
  }, [open]);

  const badgeLabel = unreadCount > 99 ? "99+" : String(unreadCount);
  const items = data?.items || [];
  const centerPath = organizationId
    ? `/workspace/${organizationId}/notifications`
    : "/notifications";
  const settingsPath = "/account/settings?tab=notifications";

  const handleItemClick = (item) => {
    if (!item.is_read) {
      markReadMutation.mutate(item.id);
    }
    const action = resolveNotificationAction(item, organizationId);
    setOpen(false);
    if (action) {
      navigate(action.to);
    } else {
      navigate(centerPath);
    }
  };

  return (
    <div ref={containerRef} className="relative flex items-center gap-2">
      <div className="hidden sm:block">
        <ConnectionStatusPill compact />
      </div>

      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label={`Notifications (${unreadCount} unread)`}
        title={`Notifications (${unreadCount} unread)`}
        className={`relative inline-flex h-9 w-9 items-center justify-center rounded-lg border transition-colors ${
          open
            ? "border-brand bg-[#EFE9DC] text-brand dark:border-brand dark:bg-[#3E362B] dark:text-[#D0AC80]"
            : "border-slate-200 text-slate-600 hover:bg-slate-100 dark:border-border dark:text-slate-300 dark:hover:bg-muted"
        }`}
      >
        <Bell className="h-4 w-4" />
        {unreadCount > 0 && (
          <span
            aria-hidden="true"
            className="absolute -right-1.5 -top-1.5 inline-flex h-5 min-w-[20px] items-center justify-center rounded-full bg-primary text-primary-foreground px-1 text-[10px] font-bold text-white tabular-nums ring-2 ring-white dark:ring-[#302E28]"
          >
            {badgeLabel}
          </span>
        )}
      </button>

      {open && (
        <section
          role="dialog"
          aria-label="Notifications dropdown"
          className="absolute right-0 top-full z-40 mt-2 w-[calc(100vw-1.5rem)] max-w-[420px] overflow-hidden rounded-xl border border-border bg-card text-card-foreground shadow-xl sm:w-[400px] "
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-border">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-[#F4EFE4]">
                Notifications
              </h2>
              <span className="inline-flex items-center rounded-full bg-[#EFE9DC] px-2 py-0.5 text-[11px] font-semibold text-[#25241E] tabular-nums dark:bg-[#3E362B] dark:text-[#EFE9DC]">
                {unreadCount} unread
              </span>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                disabled={unreadCount === 0 || markAllMutation.isPending}
                onClick={() => markAllMutation.mutate()}
                className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-brand hover:bg-[#EFE9DC] disabled:opacity-40 dark:text-[#D0AC80] dark:hover:bg-muted"
              >
                <CheckCheck className="h-3.5 w-3.5" />
                <span>Mark all read</span>
              </button>
              <Link
                to={settingsPath}
                onClick={() => setOpen(false)}
                aria-label="Notification Settings"
                title="Notification Settings"
                className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-muted dark:hover:text-slate-200"
              >
                <Settings className="h-4 w-4" />
              </Link>
            </div>
          </div>

          {/* Tabs */}
          <div
            role="tablist"
            aria-label="Filter notifications"
            className="flex items-center gap-5 border-b border-slate-200 px-4 dark:border-border"
          >
            <button
              type="button"
              role="tab"
              aria-selected={tab === "all"}
              onClick={() => setTab("all")}
              className={`border-b-2 py-2.5 text-xs font-semibold transition-colors ${
                tab === "all"
                  ? "border-brand text-brand dark:text-[#D0AC80]"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              All
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "unread"}
              onClick={() => setTab("unread")}
              className={`border-b-2 py-2.5 text-xs font-semibold transition-colors ${
                tab === "unread"
                  ? "border-brand text-brand dark:text-[#D0AC80]"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              Unread ({unreadCount})
            </button>
          </div>

          {/* Content */}
          <div className="max-h-[380px] divide-y divide-slate-200 overflow-y-auto dark:divide-[#454139]">
            {isLoading ? (
              <div className="space-y-3 p-4">
                {[0, 1, 2].map((i) => (
                  <div key={i} className="flex animate-pulse items-start gap-3">
                    <div className="h-8 w-8 rounded-lg bg-slate-200 dark:bg-[#3A3730]" />
                    <div className="flex-1 space-y-2">
                      <div className="h-3.5 w-2/3 rounded bg-slate-200 dark:bg-[#3A3730]" />
                      <div className="h-3 w-full rounded bg-slate-100 dark:bg-[#292722]" />
                    </div>
                  </div>
                ))}
              </div>
            ) : isError ? (
              <div className="flex flex-col items-center justify-center px-4 py-8 text-center">
                <AlertCircle className="h-6 w-6 text-red-500" />
                <p className="mt-2 text-xs font-semibold text-foreground">
                  Unable to load notifications
                </p>
                <button
                  type="button"
                  onClick={() => refetch()}
                  className="mt-3 inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-border dark:text-slate-200 dark:hover:bg-muted"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  <span>Retry</span>
                </button>
              </div>
            ) : items.length === 0 ? (
              <div className="flex flex-col items-center justify-center px-4 py-8 text-center">
                <div className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-100 text-slate-500 dark:bg-[#3A3730] dark:text-slate-400">
                  <BellOff className="h-4 w-4" />
                </div>
                <p className="mt-2.5 text-xs font-semibold text-foreground">
                  {tab === "unread" ? "No unread notifications" : "No notifications yet"}
                </p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  {tab === "unread"
                    ? "You are all caught up across your workspace."
                    : "Publishing, approval, campaign, and account alerts will appear here."}
                </p>
              </div>
            ) : (
              items.map((item) => {
                const sev = SEVERITY_META[item.severity] || SEVERITY_META.INFO;
                const Icon = sev.icon;
                const action = resolveNotificationAction(item, organizationId);
                return (
                  <article
                    key={item.id}
                    className={`flex items-start gap-3 px-4 py-3 transition-colors hover:bg-slate-50 dark:hover:bg-[#292722] ${
                      !item.is_read ? "bg-[#EFE9DC]/60 dark:bg-[#292722]/80" : ""
                    }`}
                  >
                    <div
                      className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${sev.containerClass}`}
                    >
                      <Icon className="h-4 w-4" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2">
                        <button
                          type="button"
                          onClick={() => handleItemClick(item)}
                          className="truncate text-left text-xs font-semibold text-slate-900 hover:text-brand dark:text-[#F4EFE4] dark:hover:text-[#D0AC80]"
                        >
                          {item.title}
                        </button>
                        {!item.is_read && (
                          <span
                            aria-label="Unread"
                            className="h-2 w-2 shrink-0 rounded-full bg-primary text-primary-foreground"
                          />
                        )}
                      </div>
                      <p className="mt-0.5 line-clamp-2 text-xs text-slate-600 dark:text-[#B8B0A3]">
                        {item.message}
                      </p>
                      <div className="mt-2 flex items-center justify-between gap-2">
                        <span
                          title={formatExactOrgTime(item.created_at, organizationTimezone)}
                          className="text-[11px] font-medium text-slate-500 tabular-nums dark:text-slate-400"
                        >
                          {formatRelativeTime(item.created_at)}
                        </span>
                        <div className="flex items-center gap-2">
                          {action && (
                            <button
                              type="button"
                              onClick={() => handleItemClick(item)}
                              className="text-[11px] font-semibold text-brand hover:underline dark:text-[#D0AC80]"
                            >
                              {action.label}
                            </button>
                          )}
                          {!item.is_read && (
                            <button
                              type="button"
                              onClick={() => markReadMutation.mutate(item.id)}
                              title="Mark as read"
                              aria-label="Mark as read"
                              className="rounded p-1 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700 dark:hover:bg-muted dark:hover:text-slate-200"
                            >
                              <Check className="h-3.5 w-3.5" />
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  </article>
                );
              })
            )}
          </div>

          {/* Footer */}
          <div className="flex items-center justify-between border-t border-border bg-muted/60/70 px-4 py-2.5 ">
            <ConnectionStatusPill />
            <Link
              to={centerPath}
              onClick={() => setOpen(false)}
              className="text-xs font-semibold text-brand hover:underline dark:text-[#D0AC80]"
            >
              View All Notifications
            </Link>
          </div>
        </section>
      )}
    </div>
  );
}
