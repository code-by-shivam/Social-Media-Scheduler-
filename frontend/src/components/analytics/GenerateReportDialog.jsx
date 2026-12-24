import { useMemo, useState } from "react";
import { FileDown, X } from "lucide-react";
import { useCreateReport } from "@/hooks/useAnalytics";
import { useMyEffectivePermissions } from "@/hooks/usePermissions";
import { useAuthStore } from "@/stores/authStore";

const REPORT_TYPES = [
  {
    value: "ORGANIZATION_PERFORMANCE",
    label: "Organization Performance",
    requiredPerms: ["analytics.organization.read", "reports.organization.read"],
  },
  {
    value: "PLATFORM_PERFORMANCE",
    label: "Platform Performance",
    requiredPerms: ["analytics.platform.read"],
  },
  {
    value: "ACCOUNT_PERFORMANCE",
    label: "Account Performance",
    requiredPerms: ["analytics.account.read"],
  },
  {
    value: "POST_PERFORMANCE",
    label: "Post Performance",
    requiredPerms: ["analytics.post.read"],
  },
  {
    value: "CAMPAIGN_PERFORMANCE",
    label: "Campaign Performance",
    requiredPerms: ["analytics.campaign.read"],
  },
  {
    value: "PUBLISHING_PERFORMANCE",
    label: "Publishing Performance",
    requiredPerms: ["analytics.publishing.read"],
  },
];

const FORMATS = [
  { value: "PDF", label: "PDF Document (.pdf)" },
  { value: "CSV", label: "CSV Spreadsheet (.csv)" },
  { value: "XLSX", label: "Excel Workbook (.xlsx)" },
];

export default function GenerateReportDialog({
  organizationId,
  open,
  onClose,
  defaultDateFrom,
  defaultDateTo,
  onCreated,
}) {
  const createReport = useCreateReport(organizationId);
  const storePermissions = useAuthStore((s) => s.myPermissions);
  const { data: fetchedPermissions } = useMyEffectivePermissions(organizationId);
  const myPermissions = fetchedPermissions || storePermissions;
  const permSet = useMemo(() => new Set(myPermissions?.permissions || []), [myPermissions]);
  const isOwner = Boolean(myPermissions?.is_owner || myPermissions?.role === "OWNER");
  const can = (k) => isOwner || permSet.has(k);

  const allowedReportTypes = useMemo(
    () => REPORT_TYPES.filter((rt) => rt.requiredPerms.every((p) => isOwner || permSet.has(p))),
    [isOwner, permSet]
  );

  const [name, setName] = useState("Monthly Performance Report");
  const [reportType, setReportType] = useState(
    () => allowedReportTypes[0]?.value || "ACCOUNT_PERFORMANCE"
  );
  const [fileFormat, setFileFormat] = useState("PDF");
  const [dateFrom, setDateFrom] = useState(defaultDateFrom);
  const [dateTo, setDateTo] = useState(defaultDateTo);
  const [includeComparison, setIncludeComparison] = useState(can("analytics.compare"));

  if (!open) return null;

  const effectiveReportType = allowedReportTypes.some((rt) => rt.value === reportType)
    ? reportType
    : allowedReportTypes[0]?.value || reportType;

  const handleSubmit = async (e) => {
    e.preventDefault();
    await createReport.mutateAsync({
      name,
      report_type: effectiveReportType,
      file_format: fileFormat,
      date_from: dateFrom,
      date_to: dateTo,
      include_comparison: can("analytics.compare") ? includeComparison : false,
    });
    onCreated?.();
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-sidebar/60 p-4 backdrop-blur-xs">
      <div className="w-full max-w-lg rounded-2xl border border-border bg-card text-card-foreground shadow-xl">
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
          <div className="flex items-center gap-2">
            <FileDown className="h-5 w-5 text-brand" />
            <h2 className="font-heading text-lg font-semibold text-card-foreground">
              Generate Analytics Report
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-6">
          <div>
            <label className="mb-1 block text-xs font-medium text-foreground">
              Report Name
            </label>
            <input
              type="text"
              required
              minLength={2}
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Report Type
              </label>
              <select
                value={effectiveReportType}
                onChange={(e) => setReportType(e.target.value)}
                className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-none"
              >
                {allowedReportTypes.map((rt) => (
                  <option key={rt.value} value={rt.value}>
                    {rt.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Export Format
              </label>
              <select
                value={fileFormat}
                onChange={(e) => setFileFormat(e.target.value)}
                className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-none"
              >
                {FORMATS.map((fmt) => (
                  <option key={fmt.value} value={fmt.value}>
                    {fmt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Start Date
              </label>
              <input
                type="date"
                required
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                End Date
              </label>
              <input
                type="date"
                required
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                className="w-full rounded-lg border border-input bg-input-bg px-3 py-2 text-sm text-foreground focus:border-ring focus:outline-none"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-foreground">
            <input
              type="checkbox"
              checked={includeComparison}
              onChange={(e) => setIncludeComparison(e.target.checked)}
              className="rounded border-input accent-brand"
            />
            Include previous-period comparison metrics
          </label>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-border bg-card px-4 py-2 text-sm font-medium text-foreground transition-colors hover:bg-muted"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createReport.isPending}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-hover disabled:opacity-50"
            >
              {createReport.isPending ? "Generating..." : "Generate Report"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
