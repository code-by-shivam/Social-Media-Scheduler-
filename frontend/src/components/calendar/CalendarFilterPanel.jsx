import { FilterX, Repeat } from "lucide-react";
import { PLATFORM_COLORS, PLATFORM_LABELS } from "@/components/calendar/PlatformAccents";

const ALL_PLATFORMS = ["LINKEDIN", "INSTAGRAM", "FACEBOOK", "TWITTER", "PINTEREST"];
const ALL_STATUSES = [
  "SCHEDULED",
  "QUEUED",
  "PUBLISHING",
  "PUBLISHED",
  "PARTIALLY_PUBLISHED",
  "RETRY_SCHEDULED",
  "FAILED",
  "CANCELLED",
  "VERIFICATION_REQUIRED",
];

function toggleInList(list, item) {
  return list.includes(item) ? list.filter((x) => x !== item) : [...list, item];
}

export default function CalendarFilterPanel({
  open,
  filters,
  onChange,
  onClearAll,
  accounts = [],
  authors = [],
}) {
  if (!open) return null;

  return (
    <section
      aria-label="Calendar filters"
      className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-border dark:bg-sidebar"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Filter Calendar Events
        </h2>
        <button
          type="button"
          onClick={onClearAll}
          className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:underline"
        >
          <FilterX className="h-3.5 w-3.5" />
          Clear All
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
        {/* Platforms */}
        <div>
          <p className="mb-1.5 text-xs font-medium text-foreground">Platforms</p>
          <div className="flex flex-wrap gap-1.5">
            {ALL_PLATFORMS.map((p) => {
              const active = filters.platforms.includes(p);
              return (
                <button
                  key={p}
                  type="button"
                  onClick={() => onChange({ platforms: toggleInList(filters.platforms, p) })}
                  className={`rounded-full border px-2.5 py-1 text-xs font-medium transition-colors ${
                    active
                      ? "border-brand bg-primary text-primary-foreground text-white"
                      : "border-border bg-muted/60 text-slate-700 hover:bg-slate-100  dark:text-slate-300"
                  }`}
                  style={!active ? { borderLeftWidth: "3px", borderLeftColor: PLATFORM_COLORS[p] } : undefined}
                >
                  {PLATFORM_LABELS[p]}
                </button>
              );
            })}
          </div>
        </div>

        {/* Social Accounts */}
        <div>
          <p className="mb-1.5 text-xs font-medium text-foreground">
            Social Accounts
          </p>
          <div className="max-h-28 space-y-1 overflow-y-auto rounded-lg border border-slate-200 p-2 dark:border-border">
            {accounts.length === 0 ? (
              <p className="text-xs text-slate-400">No authorized accounts</p>
            ) : (
              accounts.map((acc) => {
                const checked = filters.socialAccountIds.includes(acc.id);
                return (
                  <label key={acc.id} className="flex cursor-pointer items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() =>
                        onChange({
                          socialAccountIds: toggleInList(filters.socialAccountIds, acc.id),
                        })
                      }
                      className="h-3.5 w-3.5 rounded border-slate-300 text-brand"
                    />
                    <span className="truncate text-foreground">
                      {PLATFORM_LABELS[acc.platform] || acc.platform} · {acc.account_name}
                    </span>
                  </label>
                );
              })
            )}
          </div>
        </div>

        {/* Statuses */}
        <div>
          <p className="mb-1.5 text-xs font-medium text-foreground">
            Publishing Status
          </p>
          <div className="max-h-28 space-y-1 overflow-y-auto rounded-lg border border-slate-200 p-2 dark:border-border">
            {ALL_STATUSES.map((st) => {
              const checked = filters.statuses.includes(st);
              return (
                <label key={st} className="flex cursor-pointer items-center gap-2 text-xs">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => onChange({ statuses: toggleInList(filters.statuses, st) })}
                    className="h-3.5 w-3.5 rounded border-slate-300 text-brand"
                  />
                  <span className="text-foreground">
                    {st.replaceAll("_", " ")}
                  </span>
                </label>
              );
            })}
          </div>
        </div>

        {/* Author & Recurring */}
        <div className="space-y-3">
          {authors.length > 0 && (
            <div>
              <p className="mb-1.5 text-xs font-medium text-foreground">Author</p>
              <select
                value={filters.authorIds[0] || ""}
                onChange={(e) =>
                  onChange({ authorIds: e.target.value ? [e.target.value] : [] })
                }
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-border dark:bg-card dark:text-slate-100"
              >
                <option value="">All Authors</option>
                {authors.map((au) => (
                  <option key={au.id} value={au.id}>
                    {au.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 p-2.5 text-xs font-medium text-slate-700 dark:border-border dark:text-slate-300">
            <input
              type="checkbox"
              checked={filters.recurringOnly}
              onChange={(e) => onChange({ recurringOnly: e.target.checked })}
              className="h-4 w-4 rounded border-slate-300 text-brand"
            />
            <Repeat className="h-3.5 w-3.5 text-brand" />
            <span>Recurring Posts Only</span>
          </label>
        </div>
      </div>
    </section>
  );
}
