import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  ExternalLink,
  RefreshCw,
  Unlink,
} from "lucide-react";
import { toast } from "sonner";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import PublishingStatusBadge from "@/components/publishing/PublishingStatusBadge";
import RetryFailedTargetsModal from "@/components/publishing/RetryFailedTargetsModal";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import {
  usePublishingJob,
  usePublishingMutations,
  usePublishingWebSocket,
} from "@/hooks/usePublishing";
import { getApiErrorMessage } from "@/services/api";

export default function RealTimePublishingProgressPage() {
  const { organizationId, jobId } = useParams();
  const [retryOpen, setRetryOpen] = useState(false);

  const { connectionState } = usePublishingWebSocket(organizationId, jobId);
  const { data: myPerms } = useMyEffectivePermissions(organizationId);
  const { data: job, isLoading, isError, refetch } = usePublishingJob(organizationId, jobId, {
    pollInterval: connectionState === "connected" ? false : 3000,
  });
  const { retryTargets } = usePublishingMutations(organizationId);

  const permSet = useMemo(() => new Set(myPerms?.permissions || []), [myPerms]);
  const isOwner = Boolean(myPerms?.is_owner || myPerms?.role === "OWNER");
  const canRetry = isOwner || permSet.has("posts.retry");

  const targets = job?.targets || [];
  const completedCount = targets.filter((t) => t.status === "PUBLISHED").length;
  const remainingCount = targets.filter((t) =>
    ["SCHEDULED", "QUEUED", "PUBLISHING", "RETRY_SCHEDULED"].includes(t.status)
  ).length;
  const hasRetryable = targets.some(
    (t) => t.status === "FAILED" || t.status === "VERIFICATION_REQUIRED"
  );
  const progressPct =
    targets.length > 0 ? Math.round((completedCount / targets.length) * 100) : 0;

  const handleRetryConfirm = async (targetIds) => {
    try {
      await retryTargets.mutateAsync({ jobId, targetIds });
      setRetryOpen(false);
      toast.success("Retry queued for selected targets.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to retry targets."));
    }
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link
              to={`/workspace/${organizationId}/publishing`}
              className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
            >
              <ArrowLeft className="h-4 w-4" />
              Back to Queue
            </Link>
            <span className="text-slate-300">/</span>
            <h1 className="font-heading text-lg font-bold text-[#302E28] dark:text-slate-100">
              Real-Time Publishing Progress
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 text-xs font-medium text-sky-700 dark:bg-sky-950/60 dark:text-sky-300">
              <span className="h-2 w-2 rounded-full bg-sky-500" />
              {connectionState === "connected" ? "WebSocket Live" : "REST Polling"}
            </span>
            {hasRetryable && canRetry && (
              <button
                type="button"
                onClick={() => setRetryOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry Eligible Accounts
              </button>
            )}
          </div>
        </div>

        {isLoading ? (
          <div className="h-48 animate-pulse rounded-xl border border-slate-200 bg-white dark:border-border dark:bg-sidebar" />
        ) : isError || !job ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-center">
            <p className="text-sm text-red-700">Unable to load publishing job details.</p>
            <button
              type="button"
              onClick={() => refetch()}
              className="mt-3 rounded-lg bg-primary text-primary-foreground px-4 py-2 text-xs font-medium text-white"
            >
              Reload
            </button>
          </div>
        ) : (
          <>
            {/* Overall Progress Card */}
            <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 dark:border-border dark:bg-sidebar">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <PublishingStatusBadge status={job.status} />
                    <span className="font-mono text-xs text-slate-400">
                      Job {job.id.slice(0, 8)}
                    </span>
                  </div>
                  <h2 className="mt-2 text-base font-semibold text-[#302E28] dark:text-slate-100">
                    {job.post_title || job.post_content_preview || "Publishing Job"}
                  </h2>
                  <p className="mt-1 font-mono text-xs text-slate-500">
                    {job.started_at
                      ? `Started ${new Date(job.started_at).toLocaleString()}`
                      : `Created ${new Date(job.created_at).toLocaleString()}`}{" "}
                    · {job.organization_timezone}
                  </p>
                </div>
                <div className="flex items-center gap-6">
                  <div className="text-right">
                    <p className="text-xs text-slate-500">Completed</p>
                    <p className="text-2xl font-bold text-[#006E2D] tabular-nums dark:text-[#62DF7D]">
                      {completedCount} / {targets.length}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-500">Remaining</p>
                    <p className="text-2xl font-bold text-[#302E28] tabular-nums dark:text-slate-100">
                      {remainingCount}
                    </p>
                  </div>
                </div>
              </div>

              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-[#292722]">
                <div
                  className="h-full rounded-full bg-primary text-primary-foreground transition-all duration-300"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </section>

            {/* Target Breakdown */}
            <section className="space-y-3">
              <h3 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                Account Targets ({targets.length})
              </h3>
              {targets.map((t) => (
                <div
                  key={t.id}
                  className="space-y-2 rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                        {t.platform} · {t.account_name || t.social_account_id}
                      </p>
                      <p className="font-mono text-xs text-slate-500 tabular-nums">
                        Attempts: {t.attempt_count}/{t.max_retries + 1}
                        {t.next_retry_at
                          ? ` · Next retry: ${new Date(t.next_retry_at).toLocaleTimeString()}`
                          : ""}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <PublishingStatusBadge status={t.status} />
                      {t.external_post_url && (
                        <a
                          href={t.external_post_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-brand hover:bg-slate-50 dark:border-border"
                        >
                          View Post
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>

                  {t.sanitized_error_message && (
                    <div className="rounded-lg bg-red-50 p-3 text-xs text-red-700 dark:bg-red-950/40 dark:text-red-300">
                      <p className="font-medium">{t.sanitized_error_message}</p>
                      {t.requires_reconnection && (
                        <Link
                          to={`/workspace/${organizationId}/social-accounts`}
                          className="mt-1.5 inline-flex items-center gap-1 font-semibold underline"
                        >
                          <Unlink className="h-3.5 w-3.5" />
                          Reconnect Account
                        </Link>
                      )}
                      {t.requires_verification && (
                        <p className="mt-1.5 inline-flex items-center gap-1 font-semibold text-amber-700 dark:text-amber-300">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          Manual verification required before retrying.
                        </p>
                      )}
                    </div>
                  )}

                  {t.attempts && t.attempts.length > 0 && (
                    <div className="border-t border-slate-100 pt-2 dark:border-border">
                      <p className="mb-1 text-[11px] font-medium uppercase tracking-wider text-slate-400">
                        Attempt History
                      </p>
                      <div className="space-y-1">
                        {t.attempts.map((a) => (
                          <div
                            key={a.id}
                            className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] text-slate-500"
                          >
                            <span>
                              #{a.attempt_number} · {a.status}
                            </span>
                            <span>{new Date(a.started_at).toLocaleTimeString()}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </section>
          </>
        )}
      </div>

      <RetryFailedTargetsModal
        open={retryOpen}
        onClose={() => setRetryOpen(false)}
        onConfirm={handleRetryConfirm}
        isSubmitting={retryTargets.isPending}
        job={job}
      />
    </WorkspaceShell>
  );
}
