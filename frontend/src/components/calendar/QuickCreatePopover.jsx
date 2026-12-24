import { useState } from "react";
import { CalendarPlus, Globe, X } from "lucide-react";

export default function QuickCreatePopover({
  open,
  initialDate,
  initialTime = "09:00",
  organizationTimezone = "UTC",
  onClose,
  onProceed,
}) {
  const [dateVal, setDateVal] = useState(initialDate || "");
  const [timeVal, setTimeVal] = useState(initialTime || "09:00");

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="quick-create-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-sm overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5 dark:border-border">
          <h2 id="quick-create-title" className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
            Quick Schedule Post
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="space-y-3 p-5">
          <div>
            <label className="mb-1 block text-xs font-medium text-foreground">
              Publication Date
            </label>
            <input
              type="date"
              value={dateVal}
              onChange={(e) => setDateVal(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-foreground">
              Publication Time
            </label>
            <input
              type="time"
              value={timeVal}
              onChange={(e) => setTimeVal(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
            />
          </div>
          <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs dark:bg-[#302E28]">
            <span className="inline-flex items-center gap-1.5 text-slate-500">
              <Globe className="h-3.5 w-3.5" />
              Timezone
            </span>
            <span className="font-mono text-foreground">
              {organizationTimezone}
            </span>
          </div>
        </div>

        <footer className="flex items-center justify-end gap-2 border-t border-slate-200 px-5 py-3.5 dark:border-border">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-300"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={!dateVal || !timeVal}
            onClick={() => onProceed({ date: dateVal, time: timeVal })}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
          >
            <CalendarPlus className="h-3.5 w-3.5" />
            Open Post Composer
          </button>
        </footer>
      </div>
    </div>
  );
}
