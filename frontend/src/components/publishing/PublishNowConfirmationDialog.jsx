import { AlertCircle, CheckCircle2, Send, ShieldCheck, Unlink, X } from "lucide-react";

export default function PublishNowConfirmationDialog({
  open,
  onClose,
  onConfirm,
  isSubmitting = false,
  postTitle,
  postContent,
  selectedAccounts = [],
  approvalStatus = "NOT_REQUIRED",
  mediaCount = 0,
}) {
  if (!open) return null;

  const disconnected = selectedAccounts.filter((a) => a.status !== "CONNECTED");
  const needsApproval = approvalStatus === "PENDING" || approvalStatus === "REJECTED";
  const canConfirm = selectedAccounts.length > 0 && disconnected.length === 0 && !needsApproval;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="publish-now-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between gap-3 border-b border-slate-200 px-6 py-4 dark:border-border">
          <div>
            <h2 id="publish-now-title" className="text-lg font-semibold text-[#302E28] dark:text-slate-100">
              Publish Now Confirmation
            </h2>
            <p className="text-xs text-muted-foreground">
              Verify target accounts, approval status, and content before immediate dispatch.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="space-y-4 p-6">
          <div className="rounded-xl border border-slate-200 bg-[#F8F9FF] p-3.5 dark:border-border dark:bg-card">
            <p className="text-xs font-medium text-muted-foreground">
              {postTitle || "Post Summary"} · {mediaCount} media attachment{mediaCount === 1 ? "" : "s"}
            </p>
            <p className="mt-1 line-clamp-3 text-sm text-[#302E28] dark:text-slate-200">
              {postContent || "No text content"}
            </p>
          </div>

          <div>
            <p className="mb-2 text-xs font-medium text-muted-foreground">
              Target Social Accounts ({selectedAccounts.length})
            </p>
            <div className="flex flex-wrap gap-2">
              {selectedAccounts.map((acc) => {
                const ok = acc.status === "CONNECTED";
                return (
                  <span
                    key={acc.id}
                    className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
                      ok
                        ? "border-border bg-muted/60 text-slate-800  dark:text-slate-200"
                        : "border-red-300 bg-red-50 text-red-700 dark:border-red-800 dark:bg-red-950/60 dark:text-red-300"
                    }`}
                  >
                    <span className={`h-2 w-2 rounded-full ${ok ? "bg-emerald-600" : "bg-red-600"}`} />
                    <span>
                      {acc.platform} · {acc.account_name}
                    </span>
                  </span>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-200 p-3 dark:border-border">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
                <CheckCircle2 className="h-4 w-4" />
                <span>Snapshot Ready</span>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">
                Immutable revision locked on publish.
              </p>
            </div>
            <div
              className={`rounded-lg border p-3 ${
                needsApproval
                  ? "border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-300"
                  : "border-slate-200 dark:border-border"
              }`}
            >
              <div className="flex items-center gap-1.5 text-xs font-semibold">
                <ShieldCheck className="h-4 w-4" />
                <span>{needsApproval ? "Approval Required" : "Approval Cleared"}</span>
              </div>
              <p className="mt-1 text-xs opacity-80">
                {needsApproval ? "Submit for Owner/Admin approval first." : "Policy requirements satisfied."}
              </p>
            </div>
            <div
              className={`rounded-lg border p-3 ${
                disconnected.length > 0
                  ? "border-red-300 bg-red-50 text-red-700 dark:border-red-800 dark:bg-red-950/40 dark:text-red-300"
                  : "border-slate-200 dark:border-border"
              }`}
            >
              <div className="flex items-center gap-1.5 text-xs font-semibold">
                {disconnected.length > 0 ? <Unlink className="h-4 w-4" /> : <CheckCircle2 className="h-4 w-4 text-emerald-600" />}
                <span>{disconnected.length > 0 ? "Reconnect Needed" : "Connections Active"}</span>
              </div>
              <p className="mt-1 text-xs opacity-80">
                {disconnected.length > 0
                  ? `${disconnected.length} account(s) disconnected.`
                  : "All selected accounts connected."}
              </p>
            </div>
          </div>

          {!canConfirm && (
            <div role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-xs text-red-700 dark:bg-red-950/50 dark:text-red-300">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                Resolve disconnected accounts or pending approval before publishing immediately.
              </span>
            </div>
          )}
        </div>

        <footer className="flex items-center justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-300 dark:hover:bg-slate-800"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={!canConfirm || isSubmitting}
            onClick={onConfirm}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            <span>{isSubmitting ? "Dispatching..." : "Confirm Publish"}</span>
          </button>
        </footer>
      </div>
    </div>
  );
}
