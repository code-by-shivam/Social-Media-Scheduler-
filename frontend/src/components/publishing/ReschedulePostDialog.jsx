import { useState } from "react";
import { AlertCircle, CalendarClock, Globe, X } from "lucide-react";

export default function ReschedulePostDialog({
  open,
  onClose,
  onConfirm,
  isSubmitting = false,
  job = null,
  serverError = null,
}) {
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  const [scheduledDate, setScheduledDate] = useState(tomorrow);
  const [scheduledTime, setScheduledTime] = useState("10:00");

  if (!open || !job) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="reschedule-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div>
            <h2 id="reschedule-title" className="text-lg font-semibold text-[#302E28] dark:text-slate-100">
              Reschedule Publication
            </h2>
            <p className="text-xs text-muted-foreground">
              Update the scheduled date and time in {job.organization_timezone}.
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
          <div className="rounded-lg border border-border bg-muted/60 p-3 text-xs ">
            <p className="font-medium text-muted-foreground">Current Schedule</p>
            <p className="mt-1 font-mono text-foreground">
              {job.scheduled_for ? new Date(job.scheduled_for).toLocaleString() : "—"} ({job.organization_timezone})
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                New Date
              </label>
              <input
                type="date"
                value={scheduledDate}
                onChange={(e) => setScheduledDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                New Time
              </label>
              <input
                type="time"
                value={scheduledTime}
                onChange={(e) => setScheduledTime(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-border">
            <span className="inline-flex items-center gap-1.5 text-slate-500">
              <Globe className="h-3.5 w-3.5" />
              Organization Timezone
            </span>
            <span className="font-mono text-foreground">{job.organization_timezone}</span>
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
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-300"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={!scheduledDate || !scheduledTime || isSubmitting}
            onClick={() => onConfirm({ scheduled_date: scheduledDate, scheduled_time: scheduledTime })}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
          >
            <CalendarClock className="h-4 w-4" />
            <span>{isSubmitting ? "Saving..." : "Confirm Reschedule"}</span>
          </button>
        </footer>
      </div>
    </div>
  );
}
