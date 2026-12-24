import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, History } from "lucide-react";
import WorkspaceShell from "@/components/workspace/WorkspaceShell";
import PublishingStatusBadge from "@/components/publishing/PublishingStatusBadge";
import { usePublishingHistory } from "@/hooks/usePublishing";

export default function PublishingHistoryPage() {
  const { organizationId } = useParams();
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading } = usePublishingHistory(organizationId, {
    page,
    page_size: 20,
    ...(statusFilter ? { status: statusFilter } : {}),
  });
  const jobs = data?.items || [];

  return (
    <WorkspaceShell organizationId={organizationId}>
      <div className="mx-auto max-w-[1440px] space-y-6">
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
              Publishing History
            </h1>
          </div>
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
          >
            <option value="">All Completed Outcomes</option>
            <option value="PUBLISHED">Published</option>
            <option value="PARTIALLY_PUBLISHED">Partially Published</option>
            <option value="FAILED">Failed</option>
            <option value="VERIFICATION_REQUIRED">Verification Required</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>

        {isLoading ? (
          <div className="h-40 animate-pulse rounded-xl border border-slate-200 bg-white dark:border-border dark:bg-sidebar" />
        ) : jobs.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-border dark:bg-sidebar">
            <History className="mx-auto h-10 w-10 text-slate-400" />
            <p className="mt-3 text-sm font-medium text-foreground">
              No publishing history yet
            </p>
          </div>
        ) : (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-border dark:bg-sidebar">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border bg-muted/60 text-xs text-slate-500 ">
                <tr>
                  <th className="px-4 py-3 font-medium">Post</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Targets</th>
                  <th className="px-4 py-3 font-medium">Completed At</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-[#454139]">
                {jobs.map((job) => (
                  <tr key={job.id}>
                    <td className="px-4 py-3">
                      <p className="font-medium text-[#302E28] dark:text-slate-100">
                        {job.post_title || job.post_content_preview || "Untitled"}
                      </p>
                      <p className="font-mono text-xs text-slate-400">{job.trigger_type}</p>
                    </td>
                    <td className="px-4 py-3">
                      <PublishingStatusBadge status={job.status} />
                    </td>
                    <td className="px-4 py-3 font-mono text-xs tabular-nums">
                      {job.completed_targets}/{job.total_targets}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500 tabular-nums">
                      {job.completed_at ? new Date(job.completed_at).toLocaleString() : "—"}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        to={`/workspace/${organizationId}/publishing/jobs/${job.id}`}
                        className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:underline"
                      >
                        Inspect
                        <ExternalLink className="h-3 w-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </WorkspaceShell>
  );
}
