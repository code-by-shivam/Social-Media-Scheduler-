import { useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  Loader2,
  RefreshCw,
  RotateCcw,
  Shield,
  Unlink,
  Users,
  XCircle,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import ManageAccountAccessDrawer from "@/components/social-accounts/ManageAccountAccessDrawer";
import {
  AccountAvatar,
  AccountStatusBadge,
  PLATFORM_META,
  formatRelativeTime,
} from "@/components/social-accounts/PlatformBadge";
import ConfirmDialog from "@/components/ui/confirm-dialog";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { ROLE_LABELS } from "@/constants/organization";
import {
  useDisconnectSocialAccountMutation,
  useReconnectSocialAccountMutation,
  useSocialAccountDetail,
  useSyncSocialAccountMutation,
} from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";

export default function SocialAccountDetailPage() {
  const { organizationId, accountId } = useParams();
  const [accessOpen, setAccessOpen] = useState(false);
  const [disconnectOpen, setDisconnectOpen] = useState(false);

  const { data: account, isLoading, isError, error } = useSocialAccountDetail(
    organizationId,
    accountId
  );
  const syncMutation = useSyncSocialAccountMutation(organizationId);
  const reconnectMutation = useReconnectSocialAccountMutation(organizationId);
  const disconnectMutation = useDisconnectSocialAccountMutation(organizationId);

  const actions = new Set(account?.allowed_actions || []);

  const handleSync = async () => {
    try {
      await syncMutation.mutateAsync(accountId);
      toast.success("Account metadata synchronized.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to synchronize account."));
    }
  };

  const handleReconnect = async () => {
    try {
      const res = await reconnectMutation.mutateAsync(accountId);
      if (res?.redirect_url) {
        window.location.assign(res.redirect_url);
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to start reconnection."));
    }
  };

  const handleDisconnect = async () => {
    try {
      await disconnectMutation.mutateAsync(accountId);
      toast.success("Account disconnected.");
      setDisconnectOpen(false);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to disconnect account."));
    }
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="space-y-6">
        <Link
          to={`/workspace/${organizationId}/social-accounts`}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Social Accounts
        </Link>

        {isLoading ? (
          <div className="flex items-center justify-center rounded-xl border border-border bg-card text-card-foreground py-16 text-sm text-slate-500 ">
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Loading account details...
          </div>
        ) : isError || !account ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-center dark:border-red-900/50 dark:bg-red-950/30">
            <p className="text-sm font-medium text-red-800 dark:text-red-200">
              {getApiErrorMessage(error, "Social account could not be loaded.")}
            </p>
          </div>
        ) : (
          <>
            {/* Header */}
            <header className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-border bg-card text-card-foreground p-5 ">
              <div className="flex items-center gap-4">
                <AccountAvatar account={account} size="lg" />
                <div>
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h1 className="font-heading text-xl font-semibold text-foreground">
                      {account.account_name}
                    </h1>
                    <AccountStatusBadge status={account.status} />
                  </div>
                  <p className="mt-1 font-mono text-xs text-muted-foreground">
                    {account.username ? `@${account.username}` : account.platform_account_id} ·{" "}
                    {PLATFORM_META[account.platform]?.label || account.platform} ·{" "}
                    {account.account_type}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {actions.has("sync") && (
                  <button
                    type="button"
                    disabled={syncMutation.isPending}
                    onClick={handleSync}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-secondary dark:text-slate-200"
                  >
                    <RefreshCw
                      className={`h-3.5 w-3.5 ${syncMutation.isPending ? "animate-spin" : ""}`}
                    />
                    <span>Synchronize Account</span>
                  </button>
                )}
                {actions.has("assign") && (
                  <button
                    type="button"
                    onClick={() => setAccessOpen(true)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
                  >
                    <Users className="h-3.5 w-3.5" />
                    <span>Manage Access</span>
                  </button>
                )}
              </div>
            </header>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              {/* Left 8 cols */}
              <div className="space-y-6 lg:col-span-8">
                {/* Account Information */}
                <section className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                  <h2 className="text-sm font-semibold text-foreground">
                    Account Information
                  </h2>
                  <dl className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <dt className="text-xs text-muted-foreground">Platform</dt>
                      <dd className="mt-0.5 text-sm font-medium text-foreground">
                        {PLATFORM_META[account.platform]?.label || account.platform}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-muted-foreground">Account Type</dt>
                      <dd className="mt-0.5 text-sm font-medium text-foreground">
                        {account.account_type}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-muted-foreground">Connected By</dt>
                      <dd className="mt-0.5 text-sm font-medium text-foreground">
                        {account.connected_by_name || "Organization"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-muted-foreground">Last Synced</dt>
                      <dd className="mt-0.5 text-sm font-medium text-foreground">
                        {formatRelativeTime(account.last_synced_at)}
                      </dd>
                    </div>
                  </dl>
                </section>

                {/* Capabilities */}
                <section className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                  <h2 className="text-sm font-semibold text-foreground">
                    Available Account Capabilities
                  </h2>
                  <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {[
                      { key: "can_read_profile", label: "Profile & Metadata Sync" },
                      { key: "target_eligible", label: "Eligible Publishing Target" },
                      { key: "can_publish", label: "Direct Publishing Scope" },
                      { key: "can_schedule", label: "Scheduled Publishing Scope" },
                    ].map((cap) => {
                      const supported = Boolean(account.capabilities?.[cap.key]);
                      return (
                        <div
                          key={cap.key}
                          className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2.5 dark:border-border"
                        >
                          <span className="text-xs font-medium text-foreground">
                            {cap.label}
                          </span>
                          {supported ? (
                            <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 dark:text-emerald-400">
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              Supported
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-xs font-medium text-muted-foreground">
                              <XCircle className="h-3.5 w-3.5" />
                              Unavailable
                            </span>
                          )}
                        </div>
                      );
                    })}
                  </div>
                  {account.capabilities?.unsupported_reason && (
                    <p className="mt-3 rounded-md bg-[#FFFBEB] px-3 py-2 text-xs text-[#92400E] dark:bg-[#451A03] dark:text-[#FDE68A]">
                      {account.capabilities.unsupported_reason}
                    </p>
                  )}
                </section>

                {/* Recent Activity */}
                <section className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
                  <h2 className="text-sm font-semibold text-foreground">
                    Recent Account Activities
                  </h2>
                  {account.recent_activity?.length ? (
                    <ul className="mt-4 divide-y divide-slate-100 dark:divide-[#454139]">
                      {account.recent_activity.map((ev) => (
                        <li key={ev.id} className="flex items-center justify-between gap-3 py-2.5">
                          <div>
                            <p className="text-xs font-medium text-foreground">
                              {ev.action}
                            </p>
                            <p className="text-[11px] text-muted-foreground">
                              {ev.actor_name || "System"} · {ev.outcome}
                            </p>
                          </div>
                          <span className="text-[11px] text-muted-foreground">
                            {formatRelativeTime(ev.created_at)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-3 text-xs text-muted-foreground">
                      No recent activity recorded for this account.
                    </p>
                  )}
                </section>
              </div>

              {/* Right 4 cols */}
              <div className="space-y-6 lg:col-span-4">
                {(actions.has("reconnect") || actions.has("disconnect")) && (
                  <section className="rounded-xl border border-border bg-card text-card-foreground p-5 space-y-3 ">
                    <h2 className="text-sm font-semibold text-foreground">
                      Connection Management
                    </h2>
                    {actions.has("reconnect") && (
                      <button
                        type="button"
                        disabled={reconnectMutation.isPending}
                        onClick={handleReconnect}
                        className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-secondary dark:text-slate-200"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                        <span>Reconnect Account</span>
                      </button>
                    )}
                    {actions.has("disconnect") && (
                      <button
                        type="button"
                        onClick={() => setDisconnectOpen(true)}
                        className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700 hover:bg-red-100 dark:border-red-900/50 dark:bg-red-950/30 dark:text-red-300"
                      >
                        <Unlink className="h-3.5 w-3.5" />
                        <span>Disconnect Account</span>
                      </button>
                    )}
                  </section>
                )}

                <section className="rounded-xl border border-border bg-card text-card-foreground p-5 space-y-3 ">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-foreground">
                      Assigned Members
                    </h2>
                    <span className="text-xs font-medium text-muted-foreground">
                      {account.assigned_member_count}
                    </span>
                  </div>
                  {account.assigned_members?.length ? (
                    <ul className="divide-y divide-slate-100 dark:divide-[#454139]">
                      {account.assigned_members.map((m) => (
                        <li key={m.membership_id} className="flex items-center justify-between py-2">
                          <div className="min-w-0">
                            <p className="truncate text-xs font-medium text-foreground">
                              {m.full_name}
                            </p>
                            <p className="truncate text-[11px] text-muted-foreground">
                              {ROLE_LABELS[m.role] || m.role}
                            </p>
                          </div>
                          <Shield className="h-3.5 w-3.5 text-slate-400" />
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-muted-foreground">
                      No members explicitly assigned. Owners retain inherent access.
                    </p>
                  )}
                  {actions.has("assign") && (
                    <button
                      type="button"
                      onClick={() => setAccessOpen(true)}
                      className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-border dark:bg-secondary dark:text-slate-200"
                    >
                      Manage Account Access
                    </button>
                  )}
                </section>
              </div>
            </div>
          </>
        )}
      </div>

      <ManageAccountAccessDrawer
        open={accessOpen}
        onOpenChange={setAccessOpen}
        organizationId={organizationId}
        accountId={accountId}
      />

      <ConfirmDialog
        open={disconnectOpen}
        onOpenChange={setDisconnectOpen}
        title="Disconnect Social Account"
        description={`Are you sure you want to disconnect ${account?.account_name || "this account"}?`}
        confirmLabel="Disconnect Account"
        destructive
        loading={disconnectMutation.isPending}
        onConfirm={handleDisconnect}
      />
    </WorkspaceShell>
  );
}
