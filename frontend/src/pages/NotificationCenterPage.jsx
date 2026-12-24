import { useMemo, useState } from "react";
import {
  AlertCircle,
  BellOff,
  Check,
  CheckCheck,
  ChevronLeft,
  ChevronRight,
  Info,
  MailOpen,
  RefreshCw,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import { Link } from "react-router-dom";
import AppLayout from "@/components/layout/AppLayout";
import ConnectionStatusPill from "@/components/notifications/ConnectionStatusPill";
import NotificationDetailModal from "@/components/notifications/NotificationDetailModal";
import {
  useBulkReadNotifications,
  useMarkAllNotificationsRead,
  useMarkNotificationRead,
  useMarkNotificationUnread,
  useNotificationsList,
} from "@/hooks/useNotifications";
import { useNotificationStore } from "@/stores/notificationStore";
import { useWorkspaceStore } from "@/stores/workspaceStore";
import {
  CATEGORY_META,
  formatExactOrgTime,
  formatRelativeTime,
  groupNotificationsByOrgDate,
  resolveNotificationAction,
  SEVERITY_META,
} from "@/utils/notificationPresentation";
import { useParams } from "react-router-dom";

const PAGE_SIZE = 20;

const DATE_RANGE_OPTIONS = [
  { value: "all", label: "All (Last 90 days)" },
  { value: "7d", label: "Last 7 days" },
  { value: "30d", label: "Last 30 days" },
];

export default function NotificationCenterPage() {
  const { organizationId: routeOrgId } = useParams();
  const selectedOrgId = useWorkspaceStore((state) => state.selectedOrganizationId);
  const organizationId = routeOrgId || selectedOrgId || null;

  const [statusTab, setStatusTab] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [dateRange, setDateRange] = useState("all");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [selectedIds, setSelectedIds] = useState([]);
  const [activeNotification, setActiveNotification] = useState(null);

  const unreadCount = useNotificationStore((state) => state.unreadCount);

  const dateFrom = useMemo(() => {
    if (dateRange === "7d") {
      return new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString();
    }
    if (dateRange === "30d") {
      return new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString();
    }
    return null;
  }, [dateRange]);

  const { data, isLoading, isError, refetch } = useNotificationsList({
    organizationId,
    status: statusTab,
    category: categoryFilter || null,
    search,
    dateFrom,
    limit: PAGE_SIZE,
    offset: page * PAGE_SIZE,
  });

  const markReadMutation = useMarkNotificationRead(organizationId);
  const markUnreadMutation = useMarkNotificationUnread(organizationId);
  const bulkMutation = useBulkReadNotifications(organizationId);
  const markAllMutation = useMarkAllNotificationsRead(organizationId);

  const items = data?.items || [];
  const total = data?.total || 0;

  const toggleSelect = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleBulkAction = (isRead) => {
    if (selectedIds.length === 0) return;
    bulkMutation.mutate(
      { notificationIds: selectedIds, isRead },
      { onSuccess: () => setSelectedIds([]) }
    );
  };

  const handleToggleRead = (notif) => {
    if (notif.is_read) {
      markUnreadMutation.mutate(notif.id);
    } else {
      markReadMutation.mutate(notif.id);
    }
  };

  return (
    <AppLayout organizationId={organizationId}>
      {({ organization, permissions }) => {
        const orgTz = organization?.timezone || "UTC";
        const grouped = groupNotificationsByOrgDate(items, orgTz);
        const hasFilters = Boolean(search.trim() || categoryFilter || dateRange !== "all");

        return (
          <div className="mx-auto flex w-full max-w-5xl flex-col gap-5">
            {/* Header */}
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <h1 className="font-heading text-xl font-bold tracking-tight text-slate-900 sm:text-2xl dark:text-[#F4EFE4]">
                    Notification Center
                  </h1>
                  <ConnectionStatusPill />
                </div>
                <p className="mt-1 text-xs text-slate-600 sm:text-sm dark:text-[#B8B0A3]">
                  Real-time activity across your authorized accounts, campaigns, and approvals.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={unreadCount === 0 || markAllMutation.isPending}
                  onClick={() => markAllMutation.mutate()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card text-card-foreground px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40  dark:text-[#F4EFE4] dark:hover:bg-[#292722]"
                >
                  <CheckCheck className="h-4 w-4" />
                  <span>Mark all as read</span>
                </button>
                <Link
                  to="/account/settings?tab=notifications"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card text-card-foreground px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50  dark:text-[#F4EFE4] dark:hover:bg-[#292722]"
                >
                  <SlidersHorizontal className="h-4 w-4" />
                  <span>Preferences</span>
                </Link>
              </div>
            </div>

            {/* 90-Day Retention Banner */}
            <div className="flex items-start gap-3 rounded-xl bg-[#E0F2FE] px-4 py-3 text-xs text-[#001D32] dark:bg-[#004B74] dark:text-[#CDE5FF]">
              <Info className="mt-0.5 h-4 w-4 shrink-0" />
              <p>
                In-app notifications are retained for <strong>90 days</strong> and older entries are
                automatically removed. Organization audit logs, posts, campaigns, and reports are
                stored separately and are never deleted by notification cleanup.
              </p>
            </div>

            {/* Filter & Tab Card */}
            <div className="flex flex-col gap-3 rounded-xl border border-border bg-card text-card-foreground p-4 ">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3 dark:border-border">
                <div role="tablist" aria-label="Notification status" className="flex items-center gap-1.5">
                  {[
                    { id: "all", label: "All" },
                    { id: "unread", label: `Unread (${unreadCount})` },
                    { id: "read", label: "Read" },
                  ].map((t) => (
                    <button
                      key={t.id}
                      type="button"
                      role="tab"
                      aria-selected={statusTab === t.id}
                      onClick={() => {
                        setStatusTab(t.id);
                        setPage(0);
                        setSelectedIds([]);
                      }}
                      className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                        statusTab === t.id
                          ? "bg-primary text-primary-foreground text-white"
                          : "text-slate-600 hover:bg-slate-100 dark:text-[#B8B0A3] dark:hover:bg-muted"
                      }`}
                    >
                      {t.label}
                    </button>
                  ))}
                </div>

                {selectedIds.length > 0 && (
                  <div className="flex items-center gap-2.5 rounded-lg bg-[#EFE9DC] px-3 py-1 text-xs font-semibold text-[#25241E] dark:bg-[#3E362B] dark:text-[#EFE9DC]">
                    <span className="tabular-nums">{selectedIds.length} selected</span>
                    <span className="opacity-40">|</span>
                    <button
                      type="button"
                      onClick={() => handleBulkAction(true)}
                      className="text-brand hover:underline dark:text-[#D0AC80]"
                    >
                      Mark as read
                    </button>
                    <button
                      type="button"
                      onClick={() => handleBulkAction(false)}
                      className="text-brand hover:underline dark:text-[#D0AC80]"
                    >
                      Mark as unread
                    </button>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
                <div className="relative sm:col-span-6">
                  <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    type="search"
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      setPage(0);
                    }}
                    placeholder="Search notifications, accounts, or campaigns..."
                    aria-label="Search notifications"
                    className="w-full rounded-lg border border-border bg-muted/60 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-ring focus:outline-none  dark:text-[#F4EFE4]"
                  />
                </div>
                <div className="sm:col-span-3">
                  <select
                    aria-label="Filter by category"
                    value={categoryFilter}
                    onChange={(e) => {
                      setCategoryFilter(e.target.value);
                      setPage(0);
                    }}
                    className="w-full rounded-lg border border-border bg-muted/60 px-3 py-2 text-xs text-slate-900 focus:border-ring focus:outline-none  dark:text-[#F4EFE4]"
                  >
                    <option value="">All Categories</option>
                    {Object.entries(CATEGORY_META).map(([key, meta]) => (
                      <option key={key} value={key}>
                        {meta.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="sm:col-span-3">
                  <select
                    aria-label="Filter by date range"
                    value={dateRange}
                    onChange={(e) => {
                      setDateRange(e.target.value);
                      setPage(0);
                    }}
                    className="w-full rounded-lg border border-border bg-muted/60 px-3 py-2 text-xs text-slate-900 focus:border-ring focus:outline-none  dark:text-[#F4EFE4]"
                  >
                    {DATE_RANGE_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {/* Notification List */}
            {isLoading ? (
              <div className="space-y-3 rounded-xl border border-border bg-card text-card-foreground p-5 ">
                {[0, 1, 2, 3].map((idx) => (
                  <div key={idx} className="flex animate-pulse items-start gap-3">
                    <div className="h-9 w-9 rounded-lg bg-slate-200 dark:bg-[#3A3730]" />
                    <div className="flex-1 space-y-2">
                      <div className="h-4 w-1/3 rounded bg-slate-200 dark:bg-[#3A3730]" />
                      <div className="h-3.5 w-3/4 rounded bg-slate-100 dark:bg-[#292722]" />
                    </div>
                  </div>
                ))}
              </div>
            ) : isError ? (
              <div className="flex flex-col items-center justify-center rounded-xl border border-red-200 bg-white p-10 text-center dark:border-red-900/40 dark:bg-[#302E28]">
                <AlertCircle className="h-8 w-8 text-red-500" />
                <h2 className="mt-3 text-sm font-semibold text-slate-900 dark:text-[#F4EFE4]">
                  Failed to load notifications
                </h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  Check your network connection and try again.
                </p>
                <button
                  type="button"
                  onClick={() => refetch()}
                  className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-semibold text-primary-foreground hover:bg-primary-hover"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  <span>Retry</span>
                </button>
              </div>
            ) : items.length === 0 ? (
              <div className="flex flex-col items-center justify-center rounded-xl border border-border bg-card text-card-foreground p-12 text-center ">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-slate-100 text-slate-500 dark:bg-[#3A3730] dark:text-slate-400">
                  <BellOff className="h-5 w-5" />
                </div>
                <h2 className="mt-3 text-sm font-semibold text-slate-900 dark:text-[#F4EFE4]">
                  {hasFilters
                    ? "No matching notifications"
                    : statusTab === "unread"
                      ? "No unread notifications"
                      : "No notification history yet"}
                </h2>
                <p className="mt-1 max-w-sm text-xs text-muted-foreground">
                  {hasFilters
                    ? "Try clearing your search or category filters to view more notifications."
                    : statusTab === "unread"
                      ? "You are all caught up across your workspace."
                      : "Notifications for publishing, approvals, campaigns, and security will appear here."}
                </p>
              </div>
            ) : (
              <div className="space-y-5">
                {grouped.map(([groupLabel, groupItems]) => (
                  <section key={groupLabel} className="space-y-2">
                    <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      {groupLabel}
                    </h2>
                    <div className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-border bg-card text-card-foreground dark:divide-[#454139] ">
                      {groupItems.map((item) => {
                        const sev = SEVERITY_META[item.severity] || SEVERITY_META.INFO;
                        const cat = CATEGORY_META[item.category] || { label: item.category };
                        const Icon = sev.icon;
                        const action = resolveNotificationAction(item, organizationId);
                        const checked = selectedIds.includes(item.id);

                        return (
                          <article
                            key={item.id}
                            className={`flex items-start gap-3 p-4 transition-colors hover:bg-slate-50 dark:hover:bg-[#292722] ${
                              !item.is_read ? "bg-[#EFE9DC]/60 dark:bg-[#292722]/70" : ""
                            }`}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => toggleSelect(item.id)}
                              aria-label={`Select notification: ${item.title}`}
                              className="mt-1.5 h-4 w-4 rounded border-slate-300 text-brand focus:ring-[#705B44] dark:focus:ring-[#D0AC80]"
                            />
                            <div
                              className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${sev.containerClass}`}
                            >
                              <Icon className="h-4 w-4" />
                            </div>

                            <div className="min-w-0 flex-1">
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <div className="flex items-center gap-2">
                                  {!item.is_read && (
                                    <span
                                      aria-label="Unread"
                                      className="h-2 w-2 shrink-0 rounded-full bg-primary text-primary-foreground"
                                    />
                                  )}
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setActiveNotification(item);
                                      if (!item.is_read) {
                                        markReadMutation.mutate(item.id);
                                      }
                                    }}
                                    className="text-left text-sm font-semibold text-slate-900 hover:text-brand dark:text-[#F4EFE4] dark:hover:text-[#D0AC80]"
                                  >
                                    {item.title}
                                  </button>
                                  <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600 dark:bg-[#3A3730] dark:text-slate-300">
                                    {cat.label}
                                  </span>
                                </div>
                                <span
                                  title={formatExactOrgTime(item.created_at, orgTz)}
                                  className="text-xs text-slate-500 tabular-nums dark:text-slate-400"
                                >
                                  {formatRelativeTime(item.created_at)}
                                </span>
                              </div>

                              <p className="mt-1 text-xs text-slate-600 sm:text-sm dark:text-[#B8B0A3]">
                                {item.message}
                              </p>

                              <div className="mt-2.5 flex flex-wrap items-center gap-3">
                                {action && (
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setActiveNotification(item);
                                      if (!item.is_read) markReadMutation.mutate(item.id);
                                    }}
                                    className="text-xs font-semibold text-brand hover:underline dark:text-[#D0AC80]"
                                  >
                                    {action.label}
                                  </button>
                                )}
                                <button
                                  type="button"
                                  onClick={() => handleToggleRead(item)}
                                  className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                                >
                                  {item.is_read ? (
                                    <>
                                      <MailOpen className="h-3.5 w-3.5" />
                                      <span>Mark unread</span>
                                    </>
                                  ) : (
                                    <>
                                      <Check className="h-3.5 w-3.5" />
                                      <span>Mark read</span>
                                    </>
                                  )}
                                </button>
                              </div>
                            </div>
                          </article>
                        );
                      })}
                    </div>
                  </section>
                ))}

                {/* Pagination */}
                <div className="flex items-center justify-between rounded-xl border border-border bg-card text-card-foreground px-4 py-3 text-xs text-slate-600  dark:text-slate-300">
                  <span className="tabular-nums">
                    Showing {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, total)} of{" "}
                    {total}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={page === 0}
                      onClick={() => setPage((p) => Math.max(0, p - 1))}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 font-medium hover:bg-slate-50 disabled:opacity-40 dark:border-border dark:hover:bg-muted"
                    >
                      <ChevronLeft className="h-3.5 w-3.5" />
                      <span>Previous</span>
                    </button>
                    <button
                      type="button"
                      disabled={!data?.has_more}
                      onClick={() => setPage((p) => p + 1)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 font-medium hover:bg-slate-50 disabled:opacity-40 dark:border-border dark:hover:bg-muted"
                    >
                      <span>Next</span>
                      <ChevronRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            )}

            <NotificationDetailModal
              notification={activeNotification}
              organizationId={organizationId}
              organizationTimezone={orgTz}
              permissions={permissions}
              onClose={() => setActiveNotification(null)}
              onToggleRead={(notif) => {
                handleToggleRead(notif);
                setActiveNotification((prev) =>
                  prev ? { ...prev, is_read: !prev.is_read } : null
                );
              }}
            />
          </div>
        );
      }}
    </AppLayout>
  );
}
