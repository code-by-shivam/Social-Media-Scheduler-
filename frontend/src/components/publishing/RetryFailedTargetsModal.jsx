import { useState } from "react";
import { AlertTriangle, RefreshCw, Unlink, X } from "lucide-react";
import PublishingStatusBadge from "@/components/publishing/PublishingStatusBadge";

export default function RetryFailedTargetsModal({
  open,
  onClose,
  onConfirm,
  isSubmitting = false,
  job = null,
}) {
  const retryableTargets = (job?.targets || []).filter(
    (t) => t.status === "FAILED" || t.status === "VERIFICATION_REQUIRED"
  );
  const [selectedIds, setSelectedIds] = useState(() => retryableTargets.map((t) => t.id));

  if (!open || !job) return null;

  const toggle = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="retry-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-2xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div>
            <h2 id="retry-modal-title" className="text-lg font-semibold text-[#302E28] dark:text-slate-100">
              Retry Failed Targets
            </h2>
            <p className="text-xs text-muted-foreground">
              Only unsuccessful targets are eligible. Already published targets will not be duplicated.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="max-h-[60vh] space-y-3 overflow-y-auto p-6">
          {retryableTargets.length === 0 ? (
            <p className="text-sm text-slate-500">No failed or verification-required targets found.</p>
          ) : (
            retryableTargets.map((t) => {
              const checked = selectedIds.includes(t.id);
              return (
                <label
                  key={t.id}
                  className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 p-3.5 hover:bg-slate-50 dark:border-border dark:hover:bg-[#302E28]"
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    disabled={t.requires_reconnection}
                    onChange={() => toggle(t.id)}
                    className="mt-1 h-4 w-4 rounded border-slate-300 text-brand"
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-medium text-[#302E28] dark:text-slate-100">
                        {t.platform} · {t.account_name || t.social_account_id}
                      </span>
                      <PublishingStatusBadge status={t.status} />
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {t.sanitized_error_message || "Publishing failed."}
                    </p>
                    {t.requires_reconnection && (
                      <p className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-red-600 dark:text-red-400">
                        <Unlink className="h-3.5 w-3.5" />
                        Account reconnection required before retrying.
                      </p>
                    )}
                    {t.requires_verification && (
                      <p className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-amber-700 dark:text-amber-300">
                        <AlertTriangle className="h-3.5 w-3.5" />
                        Verify on {t.platform} first to avoid duplicate posts.
                      </p>
                    )}
                  </div>
                </label>
              );
            })
          )}
        </div>

        <footer className="flex items-center justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-300"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={selectedIds.length === 0 || isSubmitting}
            onClick={() => onConfirm(selectedIds)}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
          >
            <RefreshCw className="h-4 w-4" />
            <span>{isSubmitting ? "Retrying..." : `Retry Eligible Accounts (${selectedIds.length})`}</span>
          </button>
        </footer>
      </div>
    </div>
  );
}
