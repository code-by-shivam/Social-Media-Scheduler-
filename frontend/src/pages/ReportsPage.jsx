import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import {
  Download,
  Eye,
  FileSpreadsheet,
  FileText,
  Plus,
  RotateCcw,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import GenerateReportDialog from "@/components/analytics/GenerateReportDialog";
import AppLayout from "@/components/layout/AppLayout";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { useDeleteReport, useReportsList, useRetryReport } from "@/hooks/useAnalytics";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { analyticsService } from "@/services/analyticsService";
import { useAuthStore } from "@/stores/authStore";

const FORMAT_DOWNLOAD_PERMISSION = {
  PDF: "reports.download.pdf",
  CSV: "reports.download.csv",
  XLSX: "reports.download.excel",
};

function isoDaysAgo(days) {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

function StatusBadge({ status }) {
  const styles = {
    READY: "bg-success-bg text-success-foreground",
    QUEUED: "bg-secondary text-secondary-foreground",
    GENERATING: "bg-info-bg text-info-foreground",
    FAILED: "bg-destructive-bg text-destructive-foreground",
  };
  return (
    <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium ${styles[status] || styles.QUEUED}`}>
      {status}
    </span>
  );
}

export default function ReportsPage() {
  const { organizationId } = useParams();
  const storePermissions = useAuthStore((s) => s.myPermissions);
  const currentUser = useAuthStore((s) => s.user);
  const { data: fetchedPermissions } = useMyEffectivePermissions(organizationId);
  const myPermissions = fetchedPermissions || storePermissions;
  const permSet = useMemo(() => new Set(myPermissions?.permissions || []), [myPermissions]);
  const isOwner = Boolean(myPermissions?.is_owner || myPermissions?.role === "OWNER");
  const isMember = myPermissions?.role === "MEMBER";
  const can = (k) => isOwner || permSet.has(k);

  const [page] = useState(1);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedReport, setSelectedReport] = useState(null);

  const reportsQuery = useReportsList(organizationId, { page, page_size: 20 }, can("reports.read"));
  const deleteMutation = useDeleteReport(organizationId);
  const retryMutation = useRetryReport(organizationId);

  if (!can("reports.read")) {
    return (
      <AppLayout organizationId={organizationId}>
        <div className="mx-auto max-w-xl py-16 text-center">
          <ShieldAlert className="mx-auto h-10 w-10 text-warning" />
          <h1 className="font-heading mt-3 text-xl font-semibold text-foreground">
            Reports Access Restricted
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            You do not have the <code>reports.read</code> permission for this workspace.
          </p>
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout organizationId={organizationId}>
      <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="font-heading text-2xl font-bold tracking-tight text-foreground">
            Analytics Reports
          </h1>
          <p className="mt-1 text-xs text-muted-foreground">
            Generate, download, and manage PDF, CSV, and Excel reports backed by authorized snapshots.
          </p>
        </div>

        {can("reports.create") && (
          <button
            type="button"
            onClick={() => setDialogOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
          >
            <Plus className="h-4 w-4" />
            Generate Report
          </button>
        )}
      </div>

      <div className="rounded-xl border border-border bg-card text-card-foreground">
        {reportsQuery.isLoading ? (
          <div className="space-y-3 p-6">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-12 animate-pulse rounded-lg bg-muted" />
            ))}
          </div>
        ) : !reportsQuery.data?.items?.length ? (
          <div className="p-12 text-center">
            <FileSpreadsheet className="mx-auto h-10 w-10 text-muted-foreground" />
            <h2 className="mt-3 text-sm font-semibold text-card-foreground">
              No reports generated yet
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              Create your first PDF, CSV, or Excel performance report.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border text-muted-foreground">
                <tr>
                  <th className="px-4 py-3">Report Name</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Format</th>
                  <th className="px-4 py-3">Date Range</th>
                  <th className="px-4 py-3">Generated By</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Size</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {reportsQuery.data.items.map((rep) => {
                  const downloadPerm = FORMAT_DOWNLOAD_PERMISSION[rep.file_format];
                  const canDeleteThis =
                    can("reports.delete") &&
                    (!isMember || !currentUser?.id || rep.generated_by === currentUser.id);
                  return (
                  <tr key={rep.id} className="transition-colors hover:bg-muted/40">
                    <td className="px-4 py-3 font-medium text-card-foreground">
                      <div className="flex items-center gap-2">
                        <FileText className="h-4 w-4 text-brand" />
                        <div>
                          <div>{rep.name}</div>
                          <div className="text-[11px] text-muted-foreground">
                            {new Date(rep.created_at).toLocaleString()}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3">{rep.report_type.replaceAll("_", " ")}</td>
                    <td className="px-4 py-3 font-semibold">{rep.file_format}</td>
                    <td className="px-4 py-3">
                      {rep.date_from} → {rep.date_to}
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {rep.generated_by_name || "Workspace User"}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={rep.status} />
                    </td>
                    <td className="px-4 py-3">
                      {rep.file_size_bytes ? `${Math.max(1, Math.round(rep.file_size_bytes / 1024))} KB` : "—"}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setSelectedReport(rep)}
                          className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2 py-1 text-xs font-medium text-foreground transition-colors hover:bg-muted"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          Details
                        </button>
                        {downloadPerm && can(downloadPerm) && rep.status === "READY" && (
                          <button
                            type="button"
                            onClick={() =>
                              analyticsService.downloadReport(
                                organizationId,
                                rep.id,
                                `${rep.name}.${rep.file_format.toLowerCase()}`
                              )
                            }
                            className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2.5 py-1 text-xs font-medium text-foreground transition-colors hover:bg-muted"
                          >
                            <Download className="h-3.5 w-3.5" />
                            Download
                          </button>
                        )}
                        {can("reports.retry") && rep.status === "FAILED" && (
                          <button
                            type="button"
                            disabled={retryMutation.isPending}
                            onClick={() => retryMutation.mutate(rep.id)}
                            className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2 py-1 text-xs font-medium text-foreground transition-colors hover:bg-muted disabled:opacity-50"
                          >
                            <RotateCcw className="h-3.5 w-3.5" />
                            Retry
                          </button>
                        )}
                        {canDeleteThis && (
                          <button
                            type="button"
                            onClick={() => deleteMutation.mutate(rep.id)}
                            className="rounded-md p-1.5 text-destructive transition-colors hover:bg-destructive-bg"
                            title="Delete report"
                            aria-label={`Delete ${rep.name}`}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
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

      <Sheet
        open={Boolean(selectedReport)}
        onOpenChange={(open) => {
          if (!open) setSelectedReport(null);
        }}
      >
        <SheetContent onClose={() => setSelectedReport(null)}>
          <SheetHeader>
            <SheetTitle>Report Details</SheetTitle>
            <SheetDescription>{selectedReport?.name || ""}</SheetDescription>
          </SheetHeader>
          {selectedReport && (
            <div className="space-y-4 px-6 py-5 text-xs">
              <dl className="grid grid-cols-2 gap-3 rounded-xl border border-border bg-muted/50 p-4">
                <div>
                  <dt className="text-muted-foreground">Report Type</dt>
                  <dd className="mt-1 font-semibold text-foreground">
                    {selectedReport.report_type.replaceAll("_", " ")}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Format</dt>
                  <dd className="mt-1 font-semibold text-foreground">
                    {selectedReport.file_format}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Status</dt>
                  <dd className="mt-1">
                    <StatusBadge status={selectedReport.status} />
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">File Size</dt>
                  <dd className="mt-1 font-semibold text-foreground">
                    {selectedReport.file_size_bytes
                      ? `${Math.max(1, Math.round(selectedReport.file_size_bytes / 1024))} KB`
                      : "—"}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Date Range</dt>
                  <dd className="mt-1 text-foreground">
                    {selectedReport.date_from} → {selectedReport.date_to}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Generated By</dt>
                  <dd className="mt-1 text-foreground">
                    {selectedReport.generated_by_name || "Workspace User"}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Created At</dt>
                  <dd className="mt-1 text-foreground">
                    {new Date(selectedReport.created_at).toLocaleString()}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Include Comparison</dt>
                  <dd className="mt-1 text-foreground">
                    {selectedReport.include_comparison ? "Yes" : "No"}
                  </dd>
                </div>
              </dl>

              {selectedReport.error_message && (
                <div className="rounded-xl border border-destructive/30 bg-destructive-bg p-3 text-destructive-foreground">
                  <p className="font-semibold">Generation Error</p>
                  <p className="mt-1">{selectedReport.error_message}</p>
                </div>
              )}
            </div>
          )}
        </SheetContent>
      </Sheet>

      <GenerateReportDialog
        organizationId={organizationId}
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        defaultDateFrom={isoDaysAgo(29)}
        defaultDateTo={isoDaysAgo(0)}
        onCreated={() => reportsQuery.refetch()}
      />
      </div>
    </AppLayout>
  );
}
