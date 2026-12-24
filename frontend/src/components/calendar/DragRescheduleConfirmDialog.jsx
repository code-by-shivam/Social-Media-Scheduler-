import { AlertTriangle, CalendarClock, Globe, X } from "lucide-react";
import { formatDateTimeInTz, PlatformTag } from "@/components/calendar/PlatformAccents";

export default function DragRescheduleConfirmDialog({
  open,
  pendingMove,
  conflictInfo,
  isCheckingConflicts = false,
  isSubmitting = false,
  serverError = null,
  onChooseAnotherTime,
  onCancel,
  onConfirm,
}) {
  if (!open || !pendingMove) return null;

  const { event, newDate, newTime, newUtc } = pendingMove;
  const hasConflicts = Boolean(conflictInfo?.has_conflicts);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="drag-reschedule-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div>
            <h2 id="drag-reschedule-title" className="text-lg font-semibold text-[#302E28] dark:text-slate-100">
              Confirm Reschedule
            </h2>
            <p className="text-xs text-muted-foreground">
              Review the updated publication time and any account scheduling conflicts.
            </p>
          </div>
          <button
            type="button"
            onClick={onCancel}
            aria-label="Close dialog"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="space-y-4 p-6">
          <div className="rounded-xl border border-border bg-muted/60 p-3.5 text-xs ">
            <p className="font-semibold text-[#302E28] dark:text-slate-100">{event.title}</p>
            <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
              <div>
                <span className="text-slate-400">Previous Time</span>
                <p className="font-mono text-foreground">
                  {formatDateTimeInTz(event.scheduled_for, event.organization_timezone)}
                </p>
              </div>
              <div>
                <span className="text-slate-400">New Time</span>
                <p className="font-mono font-semibold text-brand dark:text-[#D0AC80]">
                  {newUtc
                    ? formatDateTimeInTz(newUtc, event.organization_timezone)
                    : `${newDate} ${newTime}`}
                </p>
              </div>
            </div>
            <div className="mt-2 flex items-center gap-1.5 text-slate-500">
              <Globe className="h-3.5 w-3.5" />
              <span className="font-mono">{event.organization_timezone}</span>
            </div>
          </div>

          <div>
            <p className="mb-1.5 text-xs font-medium text-muted-foreground">
              Affected Social Accounts ({event.target_count})
            </p>
            <div className="flex flex-wrap gap-1.5">
              {(event.platforms || []).map((p) => (
                <PlatformTag key={p} platform={p} />
              ))}
            </div>
          </div>

          {isCheckingConflicts && (
            <p className="text-xs text-slate-500">Checking account scheduling conflicts...</p>
          )}

          {hasConflicts && (
            <div
              role="alert"
              className="space-y-2 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200"
            >
              <div className="flex items-center gap-2 font-semibold">
                <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                <span>
                  Scheduling Conflict Warning ({conflictInfo.overlapping_count} overlapping job
                  {conflictInfo.overlapping_count === 1 ? "" : "s"})
                </span>
              </div>
              <p>{conflictInfo.queue_notice}</p>
              <ul className="space-y-1 pl-4 list-disc">
                {(conflictInfo.conflicts || []).map((c) => (
                  <li key={`${c.conflicting_job_id}-${c.social_account_id}`}>
                    <strong>{c.account_name}</strong> ({c.platform}): "{c.post_title}" at{" "}
                    <span className="font-mono">
                      {formatDateTimeInTz(c.scheduled_for, event.organization_timezone)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {serverError && (
            <div role="alert" className="rounded-lg bg-red-50 p-3 text-xs text-red-700 dark:bg-red-950/50 dark:text-red-300">
              {serverError}
            </div>
          )}
        </div>

        <footer className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 px-6 py-4 dark:border-border">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-300"
          >
            Cancel
          </button>
          {hasConflicts && onChooseAnotherTime && (
            <button
              type="button"
              onClick={onChooseAnotherTime}
              className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-2 text-sm font-medium text-amber-900 hover:bg-amber-100 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200"
            >
              Choose Another Time
            </button>
          )}
          <button
            type="button"
            disabled={isSubmitting || isCheckingConflicts}
            onClick={onConfirm}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
          >
            <CalendarClock className="h-4 w-4" />
            <span>
              {isSubmitting
                ? "Rescheduling..."
                : hasConflicts
                  ? "Continue Scheduling"
                  : "Confirm Reschedule"}
            </span>
          </button>
        </footer>
      </div>
    </div>
  );
}
