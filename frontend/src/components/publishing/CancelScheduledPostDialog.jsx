import { AlertTriangle, Ban, X } from "lucide-react";

export default function CancelScheduledPostDialog({
  open,
  onClose,
  onConfirm,
  isSubmitting = false,
  job = null,
}) {
  if (!open || !job) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="cancel-pub-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-md overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div className="flex items-center gap-2 text-red-600 dark:text-red-400">
            <AlertTriangle className="h-5 w-5" />
            <h2 id="cancel-pub-title" className="text-base font-semibold text-[#302E28] dark:text-slate-100">
              Cancel Scheduled Publication
            </h2>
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

        <div className="space-y-3 p-6 text-sm text-muted-foreground">
          <p>
            Are you sure you want to cancel pending targets for{" "}
            <strong className="text-[#302E28] dark:text-slate-100">
              {job.post_title || "this publication"}
            </strong>
            ?
          </p>
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300">
            Already transmitted or published posts on external social media accounts will not be
            deleted. Publication history is preserved.
          </div>
        </div>

        <footer className="flex items-center justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-300"
          >
            Keep Scheduled
          </button>
          <button
            type="button"
            disabled={isSubmitting}
            onClick={onConfirm}
            className="inline-flex items-center gap-2 rounded-lg bg-[#BF0715] px-4 py-2 text-sm font-medium text-white hover:bg-[#9E0611] disabled:opacity-50"
          >
            <Ban className="h-4 w-4" />
            <span>{isSubmitting ? "Cancelling..." : "Confirm Cancellation"}</span>
          </button>
        </footer>
      </div>
    </div>
  );
}
