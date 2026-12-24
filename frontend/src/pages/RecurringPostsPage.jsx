import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Ban, Pause, Play, Repeat } from "lucide-react";
import { toast } from "sonner";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import { usePublishingMutations, useRecurrences } from "@/hooks/usePublishing";
import { getApiErrorMessage } from "@/services/api";

export default function RecurringPostsPage() {
  const { organizationId } = useParams();
  const { data: rules = [], isLoading } = useRecurrences(organizationId);
  const { pauseRecurrence, resumeRecurrence, cancelRecurrence } =
    usePublishingMutations(organizationId);

  const handleAction = async (fn, id, msg) => {
    try {
      await fn.mutateAsync(id);
      toast.success(msg);
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Action failed."));
    }
  };

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link
              to={`/workspace/${organizationId}/publishing`}
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-900 dark:text-slate-400"
            >
              <ArrowLeft className="h-4 w-4" />
              Queue
            </Link>
            <h1 className="font-heading text-2xl font-bold tracking-tight text-[#302E28] dark:text-slate-100">
              Recurring Posts Management
            </h1>
          </div>
          <Link
            to={`/workspace/${organizationId}/posts/new`}
            className="rounded-lg bg-primary px-3.5 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover"
          >
            New Recurring Post
          </Link>
        </div>

        {isLoading ? (
          <div className="h-40 animate-pulse rounded-xl border border-slate-200 bg-white dark:border-border dark:bg-sidebar" />
        ) : rules.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-border dark:bg-sidebar">
            <Repeat className="mx-auto h-10 w-10 text-slate-400" />
            <p className="mt-3 text-sm font-medium text-foreground">
              No recurring post rules configured
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {rules.map((r) => (
              <div
                key={r.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-[#EFE9DC] px-2.5 py-0.5 text-xs font-semibold text-brand">
                      {r.status}
                    </span>
                    <span className="font-mono text-xs text-slate-500">
                      Every {r.interval_value} {r.frequency}
                    </span>
                  </div>
                  <p className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                    {r.post_title || `Post ${r.post_id.slice(0, 8)}`}
                  </p>
                  <p className="font-mono text-xs text-slate-500 tabular-nums">
                    Generated: {r.occurrences_generated}
                    {r.next_occurrence_at
                      ? ` · Next: ${new Date(r.next_occurrence_at).toLocaleString()} (${r.organization_timezone})`
                      : ""}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  {r.status === "ACTIVE" && (
                    <button
                      type="button"
                      onClick={() => handleAction(pauseRecurrence, r.id, "Recurrence paused.")}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200"
                    >
                      <Pause className="h-3.5 w-3.5" />
                      Pause
                    </button>
                  )}
                  {r.status === "PAUSED" && (
                    <button
                      type="button"
                      onClick={() => handleAction(resumeRecurrence, r.id, "Recurrence resumed.")}
                      className="inline-flex items-center gap-1 rounded-lg border border-emerald-300 px-3 py-1.5 text-xs font-medium text-emerald-700 hover:bg-emerald-50"
                    >
                      <Play className="h-3.5 w-3.5" />
                      Resume
                    </button>
                  )}
                  {r.status !== "CANCELLED" && r.status !== "COMPLETED" && (
                    <button
                      type="button"
                      onClick={() =>
                        handleAction(cancelRecurrence, r.id, "Future occurrences cancelled.")
                      }
                      className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50 dark:border-red-900 dark:text-red-300"
                    >
                      <Ban className="h-3.5 w-3.5" />
                      Cancel Future
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </WorkspaceShell>
  );
}
