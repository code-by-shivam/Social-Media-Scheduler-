import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Repeat, SlidersHorizontal } from "lucide-react";
import PublishingStatusBadge from "@/components/publishing/PublishingStatusBadge";
import { PLATFORM_COLORS, PlatformTag } from "@/components/calendar/PlatformAccents";

function getWeekDays(anchorDate) {
  const start = new Date(anchorDate);
  start.setDate(start.getDate() - start.getDay());
  return Array.from({ length: 7 }, (_, idx) => {
    const d = new Date(start);
    d.setDate(start.getDate() + idx);
    return d;
  });
}

export default function MobileCalendarView({
  events = [],
  summary = {},
  organizationTimezone = "UTC",
  onSelectEvent,
  onOpenFilters,
  activeFilterCount = 0,
}) {
  const [selectedDate, setSelectedDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [anchorDate, setAnchorDate] = useState(() => new Date());

  const weekDays = useMemo(() => getWeekDays(anchorDate), [anchorDate]);
  const eventsByDate = useMemo(() => {
    const map = new Map();
    for (const ev of events) {
      if (!map.has(ev.local_date)) map.set(ev.local_date, []);
      map.get(ev.local_date).push(ev);
    }
    return map;
  }, [events]);

  const dayEvents = eventsByDate.get(selectedDate) || [];

  const shiftWeek = (delta) => {
    const next = new Date(anchorDate);
    next.setDate(next.getDate() + delta * 7);
    setAnchorDate(next);
  };

  return (
    <div className="space-y-4 md:hidden" data-testid="mobile-calendar-view">
      {/* 2x2 Summary Counters */}
      <section aria-label="Mobile Summary Counts" className="grid grid-cols-2 gap-2.5">
        <div className="rounded-xl border border-slate-200 bg-white p-3 dark:border-border dark:bg-sidebar">
          <p className="text-xs text-slate-500">Scheduled</p>
          <p className="mt-1 text-xl font-bold tabular-nums text-[#302E28] dark:text-slate-100">
            {summary.scheduled ?? 0}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-3 dark:border-border dark:bg-sidebar">
          <p className="text-xs text-slate-500">Published</p>
          <p className="mt-1 text-xl font-bold tabular-nums text-[#006E2D] dark:text-[#62DF7D]">
            {summary.published ?? 0}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-3 dark:border-border dark:bg-sidebar">
          <p className="text-xs text-slate-500">Pending Approval</p>
          <p className="mt-1 text-xl font-bold tabular-nums text-amber-700 dark:text-amber-300">
            {summary.pending_approval ?? 0}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-3 dark:border-border dark:bg-sidebar">
          <p className="text-xs text-slate-500">Failed</p>
          <p className="mt-1 text-xl font-bold tabular-nums text-[#BF0715] dark:text-[#FFB4AB]">
            {summary.failed ?? 0}
          </p>
        </div>
      </section>

      {/* Week Strip */}
      <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-3.5 dark:border-border dark:bg-sidebar">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={() => shiftWeek(-1)}
            aria-label="Previous week"
            className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <span className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
            {anchorDate.toLocaleDateString("en-US", { month: "long", year: "numeric" })}
          </span>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => {
                const now = new Date();
                setAnchorDate(now);
                setSelectedDate(now.toISOString().slice(0, 10));
              }}
              className="rounded px-2 py-1 text-xs font-medium text-brand"
            >
              Today
            </button>
            <button
              type="button"
              onClick={() => shiftWeek(1)}
              aria-label="Next week"
              className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-7 gap-1 text-center">
          {weekDays.map((d) => {
            const iso = d.toISOString().slice(0, 10);
            const active = iso === selectedDate;
            const hasEvents = eventsByDate.has(iso);
            return (
              <button
                key={iso}
                type="button"
                onClick={() => setSelectedDate(iso)}
                className={`flex flex-col items-center gap-1 rounded-lg py-1.5 text-xs ${
                  active
                    ? "bg-primary text-primary-foreground text-white"
                    : "text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                }`}
              >
                <span className="text-[11px] opacity-80">
                  {d.toLocaleDateString("en-US", { weekday: "narrow" })}
                </span>
                <span className="font-semibold tabular-nums">{d.getDate()}</span>
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    hasEvents ? (active ? "bg-white" : "bg-primary text-primary-foreground") : "bg-transparent"
                  }`}
                />
              </button>
            );
          })}
        </div>
      </section>

      {/* Selected-Date Agenda */}
      <section className="space-y-2.5">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
            {selectedDate} · {dayEvents.length} Post{dayEvents.length === 1 ? "" : "s"}
          </h2>
          <button
            type="button"
            onClick={onOpenFilters}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium dark:border-border dark:bg-sidebar"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Filter{activeFilterCount > 0 ? ` (${activeFilterCount})` : ""}
          </button>
        </div>

        {dayEvents.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-6 text-center text-xs text-slate-500 dark:border-border dark:bg-sidebar">
            No publications scheduled for {selectedDate} ({organizationTimezone}).
          </div>
        ) : (
          dayEvents.map((ev) => {
            const accent = PLATFORM_COLORS[ev.platforms?.[0]] || "#705B44";
            return (
              <button
                key={ev.event_id}
                type="button"
                onClick={() => onSelectEvent(ev)}
                className="w-full space-y-2 rounded-xl border border-slate-200 bg-white p-3.5 text-left dark:border-border dark:bg-sidebar"
                style={{ borderLeftWidth: "4px", borderLeftColor: accent }}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-slate-500 tabular-nums">
                    {ev.local_time} · {ev.target_count} acct{ev.target_count === 1 ? "" : "s"}
                  </span>
                  <PublishingStatusBadge status={ev.status} />
                </div>
                <p className="text-sm font-semibold text-[#302E28] dark:text-slate-100">
                  {ev.title}
                </p>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap gap-1">
                    {(ev.platforms || []).map((p) => (
                      <PlatformTag key={p} platform={p} />
                    ))}
                  </div>
                  {ev.is_recurring && (
                    <span className="inline-flex items-center gap-1 text-[11px] text-brand">
                      <Repeat className="h-3 w-3" />
                      {ev.recurrence_frequency}
                    </span>
                  )}
                </div>
              </button>
            );
          })
        )}
      </section>
    </div>
  );
}
