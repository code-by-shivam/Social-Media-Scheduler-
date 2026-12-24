import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Activity,
  Ban,
  CalendarClock,
  CheckCircle2,
  Clock,
  ExternalLink,
  Layers,
  RefreshCw,
  Repeat,
  Search,
  XCircle,
} from "lucide-react";
import { toast } from "sonner";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import PublishingStatusBadge from "@/components/publishing/PublishingStatusBadge";
import ReschedulePostDialog from "@/components/publishing/ReschedulePostDialog";
import CancelScheduledPostDialog from "@/components/publishing/CancelScheduledPostDialog";
import RetryFailedTargetsModal from "@/components/publishing/RetryFailedTargetsModal";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import {
  usePublishingJobs,
  usePublishingMutations,
  usePublishingWebSocket,
} from "@/hooks/usePublishing";
import { useSocialAccounts } from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";

export default function PublishingQueuePage() {
  const { organizationId } = useParams();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [platformFilter, setPlatformFilter] = useState("");
  const [accountFilter, setAccountFilter] = useState("");
  const [groupByAccount, setGroupByAccount] = useState(false);
  const [page, setPage] = useState(1);

  const [rescheduleTargetJob, setRescheduleTargetJob] = useState(null);
  const [rescheduleError, setRescheduleError] = useState(null);
  const [cancelTargetJob, setCancelTargetJob] = useState(null);
  const [retryTargetJob, setRetryTargetJob] = useState(null);

  const { connectionState } = usePublishingWebSocket(organizationId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const { data: accountsData } = useSocialAccounts(organizationId);
  const accounts = useMemo(
    () => (Array.isArray(accountsData) ? accountsData : accountsData?.items || []),
    [accountsData]
  );

  const params = useMemo(() => {
    const p = { page, page_size: 20 };
    if (search.trim()) p.search = search.trim();
    if (statusFilter) p.status = statusFilter;
    if (platformFilter) p.platform = platformFilter;
    if (accountFilter) p.social_account_id = accountFilter;
    return p;
  }, [page, search, statusFilter, platformFilter, accountFilter]);

  const { data, isLoading, isError, refetch } = usePublishingJobs(organizationId, params, {
    pollInterval: connectionState === "connected" ? false : 8000,
  });

  const { rescheduleJob, cancelJob, retryTargets } = usePublishingMutations(organizationId);

  const permSet = useMemo(() => new Set(myPerms?.permissions || []), [myPerms]);
  const isOwner = Boolean(myPerms?.is_owner || myPerms?.role === "OWNER");
  const canReschedule = isOwner || permSet.has("posts.reschedule");
  const canCancel = isOwner || permSet.has("posts.cancel");
  const canRetry = isOwner || permSet.has("posts.retry");

  const summary = data?.summary || {
    scheduled: 0,
    queued: 0,
    publishing: 0,
    published: 0,
    partially_published: 0,
    failed: 0,
  };
  const jobs = useMemo(() => data?.items || [], [data]);

  const accountGroups = useMemo(() => {
    if (!groupByAccount) return [];
    const map = new Map();
    for (const job of jobs) {
      for (const t of job.targets || []) {
        const key = `${t.platform} · ${t.account_name || t.social_account_id}`;
        if (!map.has(key)) map.set(key, []);
        map.get(key).push({ job, target: t });
      }
    }
    return Array.from(map.entries());
  }, [groupByAccount, jobs]);

  const summaryCards = [
    { label: "Scheduled", value: summary.scheduled, icon: Clock, color: "text-foreground" },
    { label: "Queued", value: summary.queued, icon: Layers, color: "text-[#006398] dark:text-[#93CCFF]" },
    { label: "Publishing", value: summary.publishing, icon: Activity, color: "text-brand dark:text-[#D0AC80]" },
    { label: "Published", value: summary.published, icon: CheckCircle2, color: "text-[#006E2D] dark:text-[#62DF7D]" },
    { label: "Partially Published", value: summary.partially_published, icon: RefreshCw, color: "text-[#904D00] dark:text-[#FFB77D]" },
    { label: "Failed", value: summary.failed, icon: XCircle, color: "text-[#BF0715] dark:text-[#FFB4AB]" },
  ];

  const handleRescheduleConfirm = async (payload) => {
    setRescheduleError(null);
    try {
      await rescheduleJob.mutateAsync({ jobId: rescheduleTargetJob.id, payload });
      setRescheduleTargetJob(null);
      toast.success("Publication rescheduled.");
    } catch (err) {
      setRescheduleError(getApiErrorMessage(err, "Unable to reschedule publication."));
    }
  };

  const handleCancelConfirm = async () => {
    try {
      await cancelJob.mutateAsync(cancelTargetJob.id);
      setCancelTargetJob(null);
      toast.success("Scheduled publication cancelled.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to cancel publication."));
    }
  };

  const handleRetryConfirm = async (targetIds) => {
    try {
      await retryTargets.mutateAsync({ jobId: retryTargetJob.id, targetIds });
      setRetryTargetJob(null);
      toast.success("Retry queued for eligible targets.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to retry targets."));
    }
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-[1440px] space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-heading text-2xl font-bold tracking-tight text-[#302E28] dark:text-slate-100">
              Publishing Queue
            </h1>
            <p className="text-sm text-muted-foreground">
              Monitor scheduled, active, and retrying publications across your social accounts.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${
                connectionState === "connected"
                  ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300"
                  : "bg-amber-50 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  connectionState === "connected" ? "bg-emerald-500" : "bg-amber-500"
                }`}
              />
              {connectionState === "connected" ? "WebSocket Live" : "Polling Sync"}
            </span>
            <Link
              to={`/workspace/${organizationId}/publishing/recurring`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-sidebar dark:text-slate-200"
            >
              <Repeat className="h-3.5 w-3.5" />
              Recurring Posts
            </Link>
            <Link
              to={`/workspace/${organizationId}/publishing/history`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-sidebar dark:text-slate-200"
            >
              Publishing History
            </Link>
            <Link
              to={`/workspace/${organizationId}/posts/new`}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
            >
              Create Post
            </Link>
          </div>
        </div>

        {/* Summary Cards */}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {summaryCards.map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.label}
                className="rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-muted-foreground">
                    {card.label}
                  </span>
                  <Icon className={`h-4 w-4 ${card.color}`} />
                </div>
                <p className={`mt-2 text-2xl font-bold tabular-nums ${card.color}`}>
                  {card.value}
                </p>
              </div>
            );
          })}
        </div>

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar">
          <div className="relative min-w-[200px] flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search post title or content..."
              className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm dark:border-border dark:bg-card dark:text-slate-100"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
          >
            <option value="">All Statuses</option>
            <option value="SCHEDULED">Scheduled</option>
            <option value="QUEUED">Queued</option>
            <option value="PUBLISHING">Publishing</option>
            <option value="RETRY_SCHEDULED">Retry Scheduled</option>
            <option value="PUBLISHED">Published</option>
            <option value="PARTIALLY_PUBLISHED">Partially Published</option>
            <option value="FAILED">Failed</option>
            <option value="VERIFICATION_REQUIRED">Verification Required</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
          <select
            value={platformFilter}
            onChange={(e) => {
              setPlatformFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
          >
            <option value="">All Platforms</option>
            <option value="LINKEDIN">LinkedIn</option>
            <option value="INSTAGRAM">Instagram</option>
            <option value="FACEBOOK">Facebook Pages</option>
            <option value="TWITTER">X / Twitter</option>
            <option value="PINTEREST">Pinterest</option>
          </select>
          <select
            value={accountFilter}
            onChange={(e) => {
              setAccountFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
          >
            <option value="">All Accounts</option>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.platform} · {a.account_name}
              </option>
            ))}
          </select>
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-muted-foreground">
            <input
              type="checkbox"
              checked={groupByAccount}
              onChange={(e) => setGroupByAccount(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-brand"
            />
            Group by Account
          </label>
        </div>

        {/* Content */}
        {isLoading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-24 animate-pulse rounded-xl border border-slate-200 bg-white dark:border-border dark:bg-sidebar"
              />
            ))}
          </div>
        ) : isError ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-center dark:border-red-900 dark:bg-red-950/30">
            <p className="text-sm font-medium text-red-700 dark:text-red-300">
              Unable to load publishing queue.
            </p>
            <button
              type="button"
              onClick={() => refetch()}
              className="mt-3 rounded-lg bg-primary text-primary-foreground px-4 py-2 text-xs font-medium text-white"
            >
              Retry
            </button>
          </div>
        ) : jobs.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-border dark:bg-sidebar">
            <Layers className="mx-auto h-10 w-10 text-slate-400" />
            <h2 className="mt-3 text-base font-semibold text-[#302E28] dark:text-slate-100">
              No publishing jobs found
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Create a post to publish immediately or schedule for a future date.
            </p>
          </div>
        ) : groupByAccount ? (
          <div className="space-y-4">
            {accountGroups.map(([accountLabel, entries]) => (
              <div
                key={accountLabel}
                className="rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
              >
                <h3 className="mb-3 text-sm font-semibold text-[#302E28] dark:text-slate-100">
                  {accountLabel} ({entries.length})
                </h3>
                <div className="space-y-2">
                  {entries.map(({ job, target }) => (
                    <div
                      key={target.id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs dark:border-border dark:bg-card"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-foreground">
                          {job.post_title || job.post_content_preview || "Untitled Post"}
                        </p>
                        <p className="font-mono text-[11px] text-slate-500">
                          Attempt {target.attempt_count}/{target.max_retries + 1} ·{" "}
                          {job.scheduled_for
                            ? new Date(job.scheduled_for).toLocaleString()
                            : "Immediate"}
                        </p>
                      </div>
                      <PublishingStatusBadge status={target.status} />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="space-y-3">
            {jobs.map((job) => {
              const canRetryJob =
                canRetry &&
                (job.targets || []).some(
                  (t) => t.status === "FAILED" || t.status === "VERIFICATION_REQUIRED"
                );
              const isScheduled = job.status === "SCHEDULED";
              const isCancellable = ["SCHEDULED", "QUEUED", "RETRY_SCHEDULED"].includes(job.status);

              return (
                <div
                  key={job.id}
                  className="rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <PublishingStatusBadge status={job.status} />
                        <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600 dark:bg-[#292722] dark:text-slate-300">
                          {job.trigger_type}
                        </span>
                        <span className="font-mono text-xs text-slate-400 tabular-nums">
                          {job.completed_targets}/{job.total_targets} completed
                        </span>
                      </div>
                      <h3 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                        {job.post_title || job.post_content_preview || "Untitled Post"}
                      </h3>
                      <p className="font-mono text-xs text-muted-foreground tabular-nums">
                        {job.scheduled_for
                          ? `Scheduled: ${new Date(job.scheduled_for).toLocaleString()} (${job.organization_timezone})`
                          : `Created: ${new Date(job.created_at).toLocaleString()}`}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/workspace/${organizationId}/publishing/jobs/${job.id}`}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                        Details
                      </Link>
                      {isScheduled && canReschedule && (
                        <button
                          type="button"
                          onClick={() => setRescheduleTargetJob(job)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
                        >
                          <CalendarClock className="h-3.5 w-3.5" />
                          Reschedule
                        </button>
                      )}
                      {isCancellable && canCancel && (
                        <button
                          type="button"
                          onClick={() => setCancelTargetJob(job)}
                          className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50 dark:border-red-900 dark:text-red-300"
                        >
                          <Ban className="h-3.5 w-3.5" />
                          Cancel
                        </button>
                      )}
                      {canRetryJob && (
                        <button
                          type="button"
                          onClick={() => setRetryTargetJob(job)}
                          className="inline-flex items-center gap-1 rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
                        >
                          <RefreshCw className="h-3.5 w-3.5" />
                          Retry Failed
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Pagination */}
        {data && data.total > data.page_size && (
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>
              Page {page} · {data.total} total jobs
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="rounded-lg border border-slate-200 px-3 py-1.5 disabled:opacity-50 dark:border-border"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page * data.page_size >= data.total}
                onClick={() => setPage((p) => p + 1)}
                className="rounded-lg border border-slate-200 px-3 py-1.5 disabled:opacity-50 dark:border-border"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>

      <ReschedulePostDialog
        open={Boolean(rescheduleTargetJob)}
        onClose={() => {
          setRescheduleTargetJob(null);
          setRescheduleError(null);
        }}
        onConfirm={handleRescheduleConfirm}
        isSubmitting={rescheduleJob.isPending}
        job={rescheduleTargetJob}
        serverError={rescheduleError}
      />

      <CancelScheduledPostDialog
        open={Boolean(cancelTargetJob)}
        onClose={() => setCancelTargetJob(null)}
        onConfirm={handleCancelConfirm}
        isSubmitting={cancelJob.isPending}
        job={cancelTargetJob}
      />

      <RetryFailedTargetsModal
        open={Boolean(retryTargetJob)}
        onClose={() => setRetryTargetJob(null)}
        onConfirm={handleRetryConfirm}
        isSubmitting={retryTargets.isPending}
        job={retryTargetJob}
      />
    </WorkspaceShell>
  );
}
