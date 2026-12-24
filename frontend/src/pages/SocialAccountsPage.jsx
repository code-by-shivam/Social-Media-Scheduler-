import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Layers,
  LayoutGrid,
  List,
  Loader2,
  Plus,
  RefreshCw,
  RotateCcw,
  Search,
  Share2,
  Unlink,
  Users,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import PermissionGuard from "@/components/permissions/PermissionGuard";
import ConnectAccountDialog from "@/components/social-accounts/ConnectAccountDialog";
import ManageAccountAccessDrawer from "@/components/social-accounts/ManageAccountAccessDrawer";
import {
  AccountAvatar,
  AccountStatusBadge,
  PLATFORM_META,
  formatRelativeTime,
} from "@/components/social-accounts/PlatformBadge";
import ConfirmDialog from "@/components/ui/confirm-dialog";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { useOrganization } from "@/hooks/useOrganizations";
import { useHasPermission, useMyEffectivePermissions } from "@/hooks/usePermissions";
import {
  useDisconnectSocialAccountMutation,
  useReconnectSocialAccountMutation,
  useSocialAccounts,
  useSyncSocialAccountMutation,
} from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";

export default function SocialAccountsPage() {
  const { organizationId } = useParams();
  const { data: organization } = useOrganization(organizationId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const { allowed: canView } = useHasPermission(organizationId, "social_accounts.view");
  const { allowed: canConnect } = useHasPermission(organizationId, "social_accounts.connect");

  const [search, setSearch] = useState("");
  const [platformFilter, setPlatformFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [viewMode, setViewMode] = useState("grid");

  const [connectDialogOpen, setConnectDialogOpen] = useState(false);
  const [accessAccountId, setAccessAccountId] = useState(null);
  const [disconnectTarget, setDisconnectTarget] = useState(null);

  const role = myPerms?.role || organization?.current_role;
  const isMember = role === "MEMBER";

  const queryParams = useMemo(
    () => ({
      search: search.trim() || undefined,
      platform: platformFilter !== "ALL" ? platformFilter : undefined,
      status: statusFilter !== "ALL" ? statusFilter : undefined,
      page: 1,
      page_size: 50,
    }),
    [search, platformFilter, statusFilter]
  );

  const {
    data: accountsData,
    isLoading,
    isError,
    error,
    refetch,
  } = useSocialAccounts(organizationId, queryParams, Boolean(organization && canView));

  const syncMutation = useSyncSocialAccountMutation(organizationId);
  const reconnectMutation = useReconnectSocialAccountMutation(organizationId);
  const disconnectMutation = useDisconnectSocialAccountMutation(organizationId);

  const accounts = accountsData?.items || [];
  const summary = accountsData?.summary || {
    total_accounts: 0,
    connected_accounts: 0,
    needs_attention: 0,
    disconnected_accounts: 0,
    platforms_count: 0,
  };

  const hasFilters =
    Boolean(search.trim()) || platformFilter !== "ALL" || statusFilter !== "ALL";

  const handleSync = async (accountId) => {
    try {
      await syncMutation.mutateAsync(accountId);
      toast.success("Account synchronized.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to synchronize social account."));
    }
  };

  const handleReconnect = async (accountId) => {
    try {
      const res = await reconnectMutation.mutateAsync(accountId);
      if (res?.redirect_url) {
        window.location.assign(res.redirect_url);
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to initiate reconnection."));
    }
  };

  const handleDisconnect = async () => {
    if (!disconnectTarget) return;
    try {
      await disconnectMutation.mutateAsync(disconnectTarget.id);
      toast.success(`${disconnectTarget.account_name} disconnected.`);
      setDisconnectTarget(null);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to disconnect social account."));
    }
  };

  const clearFilters = () => {
    setSearch("");
    setPlatformFilter("ALL");
    setStatusFilter("ALL");
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      <PermissionGuard
        organizationId={organizationId}
        permission="social_accounts.view"
        fallback={
          <div className="rounded-xl border border-border bg-card text-card-foreground p-8 text-center ">
            <h2 className="text-base font-semibold text-foreground">
              Permission Required
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              You do not have permission to view social media accounts in this workspace.
            </p>
          </div>
        }
      >
        <div className="flex flex-col gap-6">
          {/* Page Header */}
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h1 className="font-heading text-2xl font-semibold tracking-tight text-foreground">
                Social Accounts
              </h1>
              <p className="mt-1 text-sm text-muted-foreground">
                {isMember
                  ? "View social media accounts explicitly assigned to you."
                  : "Connect and manage your organization's social media accounts."}
              </p>
            </div>

            {!isMember && canConnect && (
              <button
                type="button"
                onClick={() => setConnectDialogOpen(true)}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-primary text-primary-foreground px-4 py-2 text-sm font-medium text-white shadow-xs hover:bg-[#3A382F] dark:hover:bg-[#DFC099] dark:bg-[#6989FF] dark:text-[#001551] dark:hover:bg-[#5A7AE6]"
              >
                <Plus className="h-4 w-4" />
                <span>Connect Account</span>
              </button>
            )}
          </div>

          {/* 4 KPI Summary Cards (Owner / Admin only — Members must not see org-wide counts) */}
          {!isMember && (
            <section
              aria-label="Account overview metrics"
              className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
            >
              <article className="rounded-xl border border-border bg-card text-card-foreground p-4 shadow-2xs ">
                <div className="mb-2 flex items-center justify-between">
                  <h2 className="text-xs font-medium text-muted-foreground">
                    Total Accounts
                  </h2>
                  <div className="flex h-7 w-7 items-center justify-center rounded bg-accent text-accent-foreground">
                    <Layers className="h-4 w-4" />
                  </div>
                </div>
                <div className="flex items-baseline justify-between">
                  <p className="text-2xl font-semibold tabular-nums text-foreground">
                    {summary.total_accounts}
                  </p>
                  <span className="text-xs text-muted-foreground">
                    Across {summary.platforms_count} platforms
                  </span>
                </div>
              </article>

              <article className="rounded-xl border border-border bg-card text-card-foreground p-4 shadow-2xs ">
                <div className="mb-2 flex items-center justify-between">
                  <h2 className="text-xs font-medium text-muted-foreground">
                    Connected Accounts
                  </h2>
                  <div className="flex h-7 w-7 items-center justify-center rounded bg-[#F0FDF4] text-[#166534] dark:bg-[#052E16] dark:text-[#BBF7D0]">
                    <CheckCircle2 className="h-4 w-4" />
                  </div>
                </div>
                <div className="flex items-baseline justify-between">
                  <p className="text-2xl font-semibold tabular-nums text-foreground">
                    {summary.connected_accounts}
                  </p>
                  <span className="text-xs text-[#15803D] dark:text-[#4ADE80]">Healthy sync</span>
                </div>
              </article>

              <article className="rounded-xl border border-border bg-card text-card-foreground p-4 shadow-2xs ">
                <div className="mb-2 flex items-center justify-between">
                  <h2 className="text-xs font-medium text-muted-foreground">
                    Needs Attention
                  </h2>
                  <div className="flex h-7 w-7 items-center justify-center rounded bg-[#FFFBEB] text-[#92400E] dark:bg-[#451A03] dark:text-[#FDE68A]">
                    <AlertTriangle className="h-4 w-4" />
                  </div>
                </div>
                <div className="flex items-baseline justify-between">
                  <p className="text-2xl font-semibold tabular-nums text-foreground">
                    {summary.needs_attention}
                  </p>
                  <span className="text-xs text-[#B45309] dark:text-[#FBBF24]">
                    Action required
                  </span>
                </div>
              </article>

              <article className="rounded-xl border border-border bg-card text-card-foreground p-4 shadow-2xs ">
                <div className="mb-2 flex items-center justify-between">
                  <h2 className="text-xs font-medium text-muted-foreground">
                    Disconnected Accounts
                  </h2>
                  <div className="flex h-7 w-7 items-center justify-center rounded bg-slate-100 text-slate-700 dark:bg-secondary dark:text-[#CBD5E1]">
                    <Unlink className="h-4 w-4" />
                  </div>
                </div>
                <div className="flex items-baseline justify-between">
                  <p className="text-2xl font-semibold tabular-nums text-foreground">
                    {summary.disconnected_accounts}
                  </p>
                  <span className="text-xs text-muted-foreground">Archived</span>
                </div>
              </article>
            </section>
          )}

          {/* Filter Bar */}
          <section
            aria-label="Filter connected accounts"
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-card text-card-foreground p-3 "
          >
            <div className="flex flex-1 flex-wrap items-center gap-3">
              <label className="relative flex w-full items-center sm:w-64">
                <span className="sr-only">Search by account name</span>
                <Search className="pointer-events-none absolute left-3 h-4 w-4 text-slate-400" />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search by account name..."
                  className="w-full rounded-md border border-slate-200 bg-white py-1.5 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-ring focus:outline-none dark:border-border dark:bg-[#24231F] dark:text-slate-100"
                />
              </label>

              <select
                aria-label="Filter by platform"
                value={platformFilter}
                onChange={(e) => setPlatformFilter(e.target.value)}
                className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-ring focus:outline-none dark:border-border dark:bg-[#24231F] dark:text-slate-100"
              >
                <option value="ALL">All Platforms</option>
                <option value="LINKEDIN">LinkedIn</option>
                <option value="INSTAGRAM">Instagram</option>
                <option value="FACEBOOK">Facebook</option>
                <option value="TWITTER">X / Twitter</option>
                <option value="PINTEREST">Pinterest</option>
              </select>

              {!isMember && (
                <select
                  aria-label="Filter by connection status"
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-ring focus:outline-none dark:border-border dark:bg-[#24231F] dark:text-slate-100"
                >
                  <option value="ALL">All Statuses</option>
                  <option value="CONNECTED">Connected</option>
                  <option value="PENDING">Pending Authorization</option>
                  <option value="RECONNECT_REQUIRED">Reconnect Required</option>
                  <option value="FAILED">Connection Failed</option>
                  <option value="DISCONNECTED">Disconnected</option>
                  <option value="CONFIGURATION_REQUIRED">Configuration Required</option>
                </select>
              )}
            </div>

            <div
              className="inline-flex items-center rounded-md border border-slate-200 bg-slate-100 p-0.5 dark:border-border dark:bg-secondary"
              role="group"
              aria-label="View mode"
            >
              <button
                type="button"
                aria-pressed={viewMode === "grid"}
                aria-label="Grid view"
                onClick={() => setViewMode("grid")}
                className={`inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium ${
                  viewMode === "grid"
                    ? "bg-card text-card-foreground shadow-xs"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
                }`}
              >
                <LayoutGrid className="h-3.5 w-3.5" />
                <span>Grid</span>
              </button>
              <button
                type="button"
                aria-pressed={viewMode === "list"}
                aria-label="List view"
                onClick={() => setViewMode("list")}
                className={`inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium ${
                  viewMode === "list"
                    ? "bg-card text-card-foreground shadow-xs"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
                }`}
              >
                <List className="h-3.5 w-3.5" />
                <span>List</span>
              </button>
            </div>
          </section>

          {/* Content States */}
          {isLoading ? (
            <div className="flex items-center justify-center rounded-xl border border-border bg-card text-card-foreground py-16 text-sm text-slate-500 ">
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Loading social accounts...
            </div>
          ) : isError ? (
            <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-center dark:border-red-900/50 dark:bg-red-950/30">
              <p className="text-sm font-medium text-red-800 dark:text-red-200">
                {getApiErrorMessage(error, "Unable to load social accounts.")}
              </p>
              <button
                type="button"
                onClick={() => refetch()}
                className="mt-3 rounded-md bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-xs hover:bg-slate-50"
              >
                Retry
              </button>
            </div>
          ) : accounts.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-card text-card-foreground px-6 py-14 text-center ">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-slate-100 text-slate-500 dark:bg-secondary dark:text-slate-300">
                <Share2 className="h-6 w-6" />
              </div>
              {hasFilters ? (
                <>
                  <h2 className="text-base font-semibold text-foreground">
                    No matching accounts found
                  </h2>
                  <p className="mt-1 max-w-md text-sm text-muted-foreground">
                    Try adjusting your search query, platform filter, or connection status filter.
                  </p>
                  <button
                    type="button"
                    onClick={clearFilters}
                    className="mt-4 rounded-md border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-secondary dark:text-slate-200"
                  >
                    Clear Filters
                  </button>
                </>
              ) : isMember ? (
                <>
                  <h2 className="text-base font-semibold text-foreground">
                    No accounts assigned to you
                  </h2>
                  <p className="mt-1 max-w-md text-sm text-muted-foreground">
                    Ask an organization Owner or Administrator to assign social media accounts to
                    your profile.
                  </p>
                </>
              ) : (
                <>
                  <h2 className="text-base font-semibold text-foreground">
                    No social accounts connected
                  </h2>
                  <p className="mt-1 max-w-md text-sm text-muted-foreground">
                    Connect LinkedIn, Instagram, Facebook Pages, X / Twitter, or Pinterest accounts
                    to start managing your workspace channels.
                  </p>
                  {canConnect && (
                    <button
                      type="button"
                      onClick={() => setConnectDialogOpen(true)}
                      className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
                    >
                      <Plus className="h-4 w-4" />
                      <span>Connect Account</span>
                    </button>
                  )}
                </>
              )}
            </div>
          ) : viewMode === "grid" ? (
            <section
              aria-label="Connected social accounts"
              className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
            >
              {accounts.map((account) => {
                const actions = new Set(account.allowed_actions || []);
                return (
                  <article
                    key={account.id}
                    className="flex h-full flex-col justify-between gap-4 rounded-xl border border-border bg-card text-card-foreground p-4 shadow-2xs "
                  >
                    <div className="space-y-4">
                      <header className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-3 min-w-0">
                          <AccountAvatar account={account} />
                          <div className="min-w-0">
                            <h3 className="truncate text-sm font-semibold text-foreground">
                              {account.account_name}
                            </h3>
                            <p className="truncate font-mono text-xs text-muted-foreground">
                              {account.username ? `@${account.username}` : account.account_type} ·{" "}
                              {PLATFORM_META[account.platform]?.label || account.platform}
                            </p>
                          </div>
                        </div>
                      </header>

                      <div className="flex items-center justify-between gap-2">
                        <AccountStatusBadge status={account.status} />
                        {!isMember && (
                          <span className="inline-flex items-center gap-1 text-xs tabular-nums text-muted-foreground">
                            <Users className="h-3.5 w-3.5" />
                            {account.assigned_member_count} members
                          </span>
                        )}
                      </div>

                      <dl className="grid grid-cols-2 gap-3 border-t border-slate-100 pt-3 dark:border-border">
                        <div>
                          <dt className="text-[11px] font-medium text-muted-foreground">
                            Connected by
                          </dt>
                          <dd className="mt-0.5 truncate text-xs text-foreground">
                            {account.connected_by_name || "Organization"}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-[11px] font-medium text-muted-foreground">
                            Last synced
                          </dt>
                          <dd className="mt-0.5 text-xs tabular-nums text-foreground">
                            {formatRelativeTime(account.last_synced_at)}
                          </dd>
                        </div>
                      </dl>
                    </div>

                    <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 dark:border-border">
                      <Link
                        to={`/workspace/${organizationId}/social-accounts/${account.id}`}
                        className="text-xs font-medium text-brand hover:underline dark:text-[#6989FF]"
                      >
                        View Details
                      </Link>

                      {isMember ? (
                        <button
                          type="button"
                          disabled
                          title="Post creation will be available in the upcoming Publishing phase"
                          className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-400 cursor-not-allowed dark:border-border dark:bg-secondary dark:text-slate-500"
                        >
                          Create Post (Upcoming)
                        </button>
                      ) : (
                        <div className="flex items-center gap-1.5">
                          {actions.has("assign") && (
                            <button
                              type="button"
                              onClick={() => setAccessAccountId(account.id)}
                              className="rounded px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-sidebar-hover"
                            >
                              Manage Access
                            </button>
                          )}
                          {actions.has("reconnect") &&
                            account.status !== "CONNECTED" && (
                              <button
                                type="button"
                                onClick={() => handleReconnect(account.id)}
                                className="inline-flex items-center gap-1 rounded bg-[#FFFBEB] px-2 py-1 text-xs font-medium text-[#92400E] hover:bg-[#FEF3C7] dark:bg-[#451A03] dark:text-[#FDE68A]"
                              >
                                <RotateCcw className="h-3 w-3" />
                                Reconnect
                              </button>
                            )}
                          {actions.has("sync") && (
                            <button
                              type="button"
                              aria-label={`Synchronize ${account.account_name}`}
                              title="Synchronize Account"
                              disabled={syncMutation.isPending}
                              onClick={() => handleSync(account.id)}
                              className="rounded p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-sidebar-hover"
                            >
                              <RefreshCw className="h-3.5 w-3.5" />
                            </button>
                          )}
                          {actions.has("disconnect") && (
                            <button
                              type="button"
                              aria-label={`Disconnect ${account.account_name}`}
                              title="Disconnect Account"
                              onClick={() => setDisconnectTarget(account)}
                              className="rounded p-1.5 text-red-600 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-950/30"
                            >
                              <Unlink className="h-3.5 w-3.5" />
                            </button>
                          )}
                        </div>
                      )}
                    </footer>
                  </article>
                );
              })}
            </section>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-border bg-card text-card-foreground ">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500 dark:border-border dark:bg-[#151E2E] dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Account</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Connected By</th>
                    <th className="px-4 py-3">Last Synced</th>
                    {!isMember && <th className="px-4 py-3">Members</th>}
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-[#454139]">
                  {accounts.map((account) => {
                    const actions = new Set(account.allowed_actions || []);
                    return (
                      <tr key={account.id} className="hover:bg-slate-50/70 dark:hover:bg-[#151E2E]">
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-3">
                            <AccountAvatar account={account} />
                            <div>
                              <p className="font-medium text-foreground">
                                {account.account_name}
                              </p>
                              <p className="font-mono text-xs text-muted-foreground">
                                {account.username ? `@${account.username}` : account.account_type} ·{" "}
                                {PLATFORM_META[account.platform]?.label || account.platform}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <AccountStatusBadge status={account.status} />
                        </td>
                        <td className="px-4 py-3 text-xs text-foreground">
                          {account.connected_by_name || "Organization"}
                        </td>
                        <td className="px-4 py-3 text-xs tabular-nums text-foreground">
                          {formatRelativeTime(account.last_synced_at)}
                        </td>
                        {!isMember && (
                          <td className="px-4 py-3 text-xs tabular-nums text-foreground">
                            {account.assigned_member_count}
                          </td>
                        )}
                        <td className="px-4 py-3 text-right">
                          <div className="inline-flex items-center gap-2">
                            <Link
                              to={`/workspace/${organizationId}/social-accounts/${account.id}`}
                              className="text-xs font-medium text-brand hover:underline dark:text-[#6989FF]"
                            >
                              View Details
                            </Link>
                            {!isMember && actions.has("assign") && (
                              <button
                                type="button"
                                onClick={() => setAccessAccountId(account.id)}
                                className="rounded px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-sidebar-hover"
                              >
                                Manage Access
                              </button>
                            )}
                            {!isMember && actions.has("sync") && (
                              <button
                                type="button"
                                aria-label={`Synchronize ${account.account_name}`}
                                onClick={() => handleSync(account.id)}
                                className="rounded p-1 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-sidebar-hover"
                              >
                                <RefreshCw className="h-3.5 w-3.5" />
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <ConnectAccountDialog
          open={connectDialogOpen}
          onOpenChange={setConnectDialogOpen}
          organizationId={organizationId}
        />

        <ManageAccountAccessDrawer
          open={Boolean(accessAccountId)}
          onOpenChange={(open) => !open && setAccessAccountId(null)}
          organizationId={organizationId}
          accountId={accessAccountId}
        />

        <ConfirmDialog
          open={Boolean(disconnectTarget)}
          onOpenChange={(open) => !open && setDisconnectTarget(null)}
          title="Disconnect Social Account"
          description={`Are you sure you want to disconnect ${disconnectTarget?.account_name || "this account"}? SocialPilot will immediately block further use of this channel while preserving audit history.`}
          confirmLabel="Disconnect Account"
          destructive
          loading={disconnectMutation.isPending}
          onConfirm={handleDisconnect}
        />
      </PermissionGuard>
    </WorkspaceShell>
  );
}
