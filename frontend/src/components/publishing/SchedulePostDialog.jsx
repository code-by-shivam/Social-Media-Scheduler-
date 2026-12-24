import { useState } from "react";
import { AlertCircle, CalendarClock, CheckCircle2, Globe, X } from "lucide-react";

export default function SchedulePostDialog({
  open,
  onClose,
  onConfirm,
  isSubmitting = false,
  organizationTimezone = "UTC",
  postContent = "",
  selectedAccounts = [],
  approvalStatus = "NOT_REQUIRED",
  serverError = null,
  initialDate = null,
  initialTime = null,
}) {
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  const [scheduledDate, setScheduledDate] = useState(initialDate || tomorrow);
  const [scheduledTime, setScheduledTime] = useState(initialTime || "09:30");

  if (!open) return null;

  const disconnected = selectedAccounts.filter((a) => a.status !== "CONNECTED");
  const needsApproval = approvalStatus === "PENDING" || approvalStatus === "REJECTED";
  const canConfirm =
    Boolean(scheduledDate && scheduledTime) &&
    selectedAccounts.length > 0 &&
    disconnected.length === 0 &&
    !needsApproval;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="schedule-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-2xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between gap-3 border-b border-slate-200 px-6 py-4 dark:border-border">
          <div>
            <h2 id="schedule-dialog-title" className="text-lg font-semibold text-[#302E28] dark:text-slate-100">
              Schedule Post
            </h2>
            <p className="text-xs text-muted-foreground">
              Configure publication date, time, and verify readiness before queuing.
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

        <div className="space-y-4 p-6">
          <div className="rounded-xl border border-slate-200 bg-[#F8F9FF] p-3.5 dark:border-border dark:bg-card">
            <p className="text-xs font-medium text-muted-foreground">Post Summary</p>
            <p className="mt-1 line-clamp-2 text-sm text-[#302E28] dark:text-slate-200">
              {postContent || "No text content"}
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="sched-date" className="mb-1 block text-xs font-medium text-foreground">
                Publication Date
              </label>
              <input
                id="sched-date"
                type="date"
                value={scheduledDate}
                onChange={(e) => setScheduledDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums text-slate-900 dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
            <div>
              <label htmlFor="sched-time" className="mb-1 block text-xs font-medium text-foreground">
                Publication Time
              </label>
              <input
                id="sched-time"
                type="time"
                value={scheduledTime}
                onChange={(e) => setScheduledTime(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums text-slate-900 dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-border bg-muted/60 px-3.5 py-2.5 text-xs ">
            <span className="inline-flex items-center gap-1.5 text-muted-foreground">
              <Globe className="h-3.5 w-3.5" />
              Organization Timezone
            </span>
            <span className="font-mono font-medium text-foreground">
              {organizationTimezone}
            </span>
          </div>

          <div className="flex flex-wrap gap-2">
            {selectedAccounts.map((acc) => (
              <span
                key={acc.id}
                className="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted/60 px-3 py-1 text-xs font-medium text-slate-700  dark:text-slate-200"
              >
                <CheckCircle2 className={`h-3.5 w-3.5 ${acc.status === "CONNECTED" ? "text-emerald-600" : "text-red-500"}`} />
                {acc.platform} · {acc.account_name}
              </span>
            ))}
          </div>

          {serverError && (
            <div role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-xs text-red-700 dark:bg-red-950/50 dark:text-red-300">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{serverError}</span>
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
            onClick={() => onConfirm({ scheduled_date: scheduledDate, scheduled_time: scheduledTime })}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-50"
          >
            <CalendarClock className="h-4 w-4" />
            <span>{isSubmitting ? "Scheduling..." : "Confirm Schedule"}</span>
          </button>
        </footer>
      </div>
    </div>
  );
}
