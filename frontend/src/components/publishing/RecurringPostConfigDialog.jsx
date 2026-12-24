import { useState } from "react";
import { Calendar, Globe, Repeat, X } from "lucide-react";
import { publishingService } from "@/services/publishingService";

const WEEKDAYS = [
  { label: "Mon", value: 0 },
  { label: "Tue", value: 1 },
  { label: "Wed", value: 2 },
  { label: "Thu", value: 3 },
  { label: "Fri", value: 4 },
  { label: "Sat", value: 5 },
  { label: "Sun", value: 6 },
];

export default function RecurringPostConfigDialog({
  open,
  onClose,
  onConfirm,
  isSubmitting = false,
  organizationId,
  organizationTimezone = "UTC",
}) {
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  const [frequency, setFrequency] = useState("WEEKLY");
  const [intervalValue, setIntervalValue] = useState(1);
  const [weekdays, setWeekdays] = useState([0, 2, 4]);
  const [monthlyDay, setMonthlyDay] = useState(15);
  const [startDate, setStartDate] = useState(tomorrow);
  const [publicationTime, setPublicationTime] = useState("09:00");
  const [endType, setEndType] = useState("NEVER");
  const [endDate, setEndDate] = useState("");
  const [maxOccurrences, setMaxOccurrences] = useState(10);
  const [previewItems, setPreviewItems] = useState([]);
  const [previewError, setPreviewError] = useState(null);

  if (!open) return null;

  const toggleWeekday = (val) => {
    setWeekdays((prev) =>
      prev.includes(val) ? prev.filter((d) => d !== val) : [...prev, val].sort((a, b) => a - b)
    );
  };

  const buildPayload = () => ({
    frequency,
    interval_value: Number(intervalValue) || 1,
    weekdays: frequency === "WEEKLY" ? weekdays : [],
    monthly_day: frequency === "MONTHLY" ? Number(monthlyDay) || 1 : null,
    start_date: startDate,
    publication_time: publicationTime,
    end_type: endType,
    end_date: endType === "END_DATE" && endDate ? endDate : null,
    max_occurrences: endType === "MAX_OCCURRENCES" ? Number(maxOccurrences) || 1 : null,
  });

  const handlePreview = async () => {
    setPreviewError(null);
    try {
      const data = await publishingService.previewRecurrence(organizationId, {
        ...buildPayload(),
        count: 5,
      });
      setPreviewItems(data);
    } catch (err) {
      setPreviewError(err?.response?.data?.detail || "Unable to preview recurrence dates.");
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="recurring-config-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-2xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-border dark:bg-sidebar">
        <header className="flex items-start justify-between border-b border-slate-200 px-6 py-4 dark:border-border">
          <div>
            <h2 id="recurring-config-title" className="text-lg font-semibold text-[#302E28] dark:text-slate-100">
              Recurring Post Configuration
            </h2>
            <p className="text-xs text-muted-foreground">
              Automate repeated publishing occurrences in {organizationTimezone}.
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

        <div className="max-h-[70vh] space-y-4 overflow-y-auto p-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Frequency
              </label>
              <select
                value={frequency}
                onChange={(e) => setFrequency(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              >
                <option value="DAILY">Daily</option>
                <option value="WEEKLY">Weekly</option>
                <option value="MONTHLY">Monthly</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Repeat Every (Interval)
              </label>
              <input
                type="number"
                min={1}
                max={365}
                value={intervalValue}
                onChange={(e) => setIntervalValue(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
          </div>

          {frequency === "WEEKLY" && (
            <div>
              <p className="mb-1.5 text-xs font-medium text-foreground">
                Weekdays
              </p>
              <div className="flex flex-wrap gap-2">
                {WEEKDAYS.map((wd) => {
                  const active = weekdays.includes(wd.value);
                  return (
                    <button
                      key={wd.value}
                      type="button"
                      onClick={() => toggleWeekday(wd.value)}
                      className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                        active
                          ? "border-brand bg-primary text-primary-foreground text-white"
                          : "border-border bg-card text-card-foreground text-slate-700 hover:bg-slate-50  dark:text-slate-300"
                      }`}
                    >
                      {wd.label}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {frequency === "MONTHLY" && (
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Day of Month (1–31, clamped to last day in shorter months)
              </label>
              <input
                type="number"
                min={1}
                max={31}
                value={monthlyDay}
                onChange={(e) => setMonthlyDay(e.target.value)}
                className="w-40 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Start Date
              </label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Publication Time
              </label>
              <input
                type="time"
                value={publicationTime}
                onChange={(e) => setPublicationTime(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-foreground">
                Ending Condition
              </label>
              <select
                value={endType}
                onChange={(e) => setEndType(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-border dark:bg-card dark:text-slate-100"
              >
                <option value="NEVER">Never</option>
                <option value="END_DATE">Specific End Date</option>
                <option value="MAX_OCCURRENCES">Maximum Occurrences</option>
              </select>
            </div>
            {endType === "END_DATE" && (
              <div>
                <label className="mb-1 block text-xs font-medium text-foreground">
                  End Date
                </label>
                <input
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
                />
              </div>
            )}
            {endType === "MAX_OCCURRENCES" && (
              <div>
                <label className="mb-1 block text-xs font-medium text-foreground">
                  Max Occurrences
                </label>
                <input
                  type="number"
                  min={1}
                  max={500}
                  value={maxOccurrences}
                  onChange={(e) => setMaxOccurrences(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-border dark:bg-card dark:text-slate-100"
                />
              </div>
            )}
          </div>

          <div className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-border">
            <span className="inline-flex items-center gap-1.5 text-slate-500">
              <Globe className="h-3.5 w-3.5" />
              Organization Timezone: <strong className="font-mono text-foreground">{organizationTimezone}</strong>
            </span>
            <button
              type="button"
              onClick={handlePreview}
              className="inline-flex items-center gap-1 font-medium text-brand hover:underline"
            >
              <Calendar className="h-3.5 w-3.5" />
              Preview Upcoming Dates
            </button>
          </div>

          {previewError && <p className="text-xs text-red-600">{previewError}</p>}

          {previewItems.length > 0 && (
            <div className="rounded-xl border border-border bg-muted/60 p-3 ">
              <p className="mb-2 text-xs font-semibold text-foreground">
                Next {previewItems.length} Occurrences
              </p>
              <ul className="space-y-1 text-xs font-mono text-muted-foreground">
                {previewItems.map((item) => (
                  <li key={item.occurrence_index}>
                    #{item.occurrence_index}: {item.local_iso} ({item.organization_timezone})
                  </li>
                ))}
              </ul>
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
            disabled={isSubmitting}
            onClick={() => onConfirm(buildPayload())}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50"
          >
            <Repeat className="h-4 w-4" />
            <span>{isSubmitting ? "Saving Rule..." : "Save Recurring Rule"}</span>
          </button>
        </footer>
      </div>
    </div>
  );
}
