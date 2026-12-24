import { useState } from "react";
import { BarChart3 } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import EmptyState from "@/components/dashboard/EmptyState";

const PLATFORMS = [
  "All Platforms",
  "LinkedIn",
  "Instagram",
  "Facebook",
  "YouTube",
  "X",
  "Pinterest",
];

const DATE_RANGES = ["Last 30 days", "Last 14 days", "Last 7 days"];

export default function EngagementChart({ data = [] }) {
  const [platform, setPlatform] = useState("All Platforms");
  const [dateRange, setDateRange] = useState("Last 30 days");

  const hasData = Array.isArray(data) && data.length > 0;

  return (
    <article className="flex flex-col gap-4 rounded-lg border border-border bg-card p-5 text-card-foreground shadow-2xs lg:col-span-8">
      <header className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-[15px] font-semibold text-card-foreground">
            Engagement Overview
          </h2>
          <p className="text-xs text-muted-foreground">
            Engagement, reach, and impressions performance
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filter by platform"
            value={platform}
            onChange={(e) => setPlatform(e.target.value)}
            className="rounded-lg border border-input bg-input-bg px-2.5 py-1.5 text-xs font-medium text-foreground focus:border-ring focus:outline-none"
          >
            {PLATFORMS.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>

          <select
            aria-label="Select date range"
            value={dateRange}
            onChange={(e) => setDateRange(e.target.value)}
            className="rounded-lg border border-input bg-input-bg px-2.5 py-1.5 text-xs font-medium text-foreground focus:border-ring focus:outline-none"
          >
            {DATE_RANGES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>
      </header>

      {/* Metrics Summary Strip */}
      <div className="grid grid-cols-3 gap-3 rounded-lg border border-border bg-muted/60 p-3">
        <div className="flex flex-col gap-0.5">
          <div className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-chart-1" />
            <span className="text-xs font-medium text-muted-foreground">
              Engagement
            </span>
          </div>
          <span className="text-base font-semibold tabular-nums text-card-foreground">
            {hasData ? data[data.length - 1]?.engagement ?? "—" : "—"}
          </span>
        </div>

        <div className="flex flex-col gap-0.5">
          <div className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-chart-3" />
            <span className="text-xs font-medium text-muted-foreground">Reach</span>
          </div>
          <span className="text-base font-semibold tabular-nums text-card-foreground">
            {hasData ? data[data.length - 1]?.reach ?? "—" : "—"}
          </span>
        </div>

        <div className="flex flex-col gap-0.5">
          <div className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-chart-2" />
            <span className="text-xs font-medium text-muted-foreground">
              Impressions
            </span>
          </div>
          <span className="text-base font-semibold tabular-nums text-card-foreground">
            {hasData ? data[data.length - 1]?.impressions ?? "—" : "—"}
          </span>
        </div>
      </div>

      {hasData ? (
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
              <YAxis tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--chart-tooltip)",
                  border: "1px solid var(--chart-tooltip-border)",
                  borderRadius: "8px",
                  color: "var(--card-foreground)",
                  fontSize: "12px",
                }}
              />
              <Line
                type="monotone"
                dataKey="engagement"
                stroke="var(--chart-1)"
                strokeWidth={2}
                dot={false}
              />
              <Line type="monotone" dataKey="reach" stroke="var(--chart-3)" strokeWidth={2} dot={false} />
              <Line
                type="monotone"
                dataKey="impressions"
                stroke="var(--chart-2)"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <EmptyState
          icon={BarChart3}
          title="No analytics data yet"
          description="Connect a social account and publish posts to start tracking engagement, reach, and impressions."
          minHeightClass="min-h-[220px]"
        />
      )}
    </article>
  );
}
