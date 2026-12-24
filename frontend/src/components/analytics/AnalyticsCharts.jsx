import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const TOOLTIP_STYLE = {
  backgroundColor: "var(--chart-tooltip)",
  border: "1px solid var(--chart-tooltip-border)",
  borderRadius: "8px",
  color: "var(--card-foreground)",
  fontSize: "12px",
};

export function EngagementTrendsChart({ data = [] }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-border text-sm text-muted-foreground">
        No trend snapshots available for the selected date range.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="spImpressions" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="var(--chart-1)" stopOpacity={0.28} />
              <stop offset="95%" stopColor="var(--chart-1)" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="spEngagements" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="var(--chart-3)" stopOpacity={0.25} />
              <stop offset="95%" stopColor="var(--chart-3)" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
          <XAxis dataKey="date" tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <YAxis tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ color: "var(--chart-axis)", fontSize: "12px" }} />
          <Area
            type="monotone"
            dataKey="impressions"
            name="Impressions"
            stroke="var(--chart-1)"
            fillOpacity={1}
            fill="url(#spImpressions)"
            connectNulls={false}
          />
          <Area
            type="monotone"
            dataKey="engagements"
            name="Engagements"
            stroke="var(--chart-3)"
            fillOpacity={1}
            fill="url(#spEngagements)"
            connectNulls={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function PlatformPerformanceChart({ data = [] }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-border text-sm text-muted-foreground">
        No connected platform performance data available.
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
          <XAxis dataKey="platform" tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <YAxis tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ color: "var(--chart-axis)", fontSize: "12px" }} />
          <Bar dataKey="impressions" name="Impressions" fill="var(--chart-1)" radius={[4, 4, 0, 0]} />
          <Bar dataKey="engagements" name="Engagements" fill="var(--chart-2)" radius={[4, 4, 0, 0]} />
          <Bar dataKey="published_posts" name="Published Posts" fill="var(--chart-3)" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ComparisonBarChart({ entityA, entityB }) {
  if (!entityA || !entityB) return null;
  const rows = [
    { metric: "Impressions", [entityA.label]: entityA.impressions ?? 0, [entityB.label]: entityB.impressions ?? 0 },
    { metric: "Reach", [entityA.label]: entityA.reach ?? 0, [entityB.label]: entityB.reach ?? 0 },
    { metric: "Engagements", [entityA.label]: entityA.engagements ?? 0, [entityB.label]: entityB.engagements ?? 0 },
    { metric: "Clicks", [entityA.label]: entityA.clicks ?? 0, [entityB.label]: entityB.clicks ?? 0 },
  ];

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
          <XAxis dataKey="metric" tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <YAxis tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ color: "var(--chart-axis)", fontSize: "12px" }} />
          <Bar dataKey={entityA.label} fill="var(--chart-1)" radius={[4, 4, 0, 0]} />
          <Bar dataKey={entityB.label} fill="var(--chart-5)" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function AudienceGrowthChart({ data = [] }) {
  const hasFollowers = data.some((d) => d.followers !== null && d.followers !== undefined);
  if (!hasFollowers) {
    return (
      <div className="flex h-56 items-center justify-center rounded-lg border border-dashed border-border px-4 text-center text-sm text-muted-foreground">
        Follower snapshots are not yet available for the selected accounts/period. Missing values are not interpolated.
      </div>
    );
  }

  return (
    <div className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
          <XAxis dataKey="date" tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <YAxis tick={{ fontSize: 11, fill: "var(--chart-axis)" }} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Line
            type="monotone"
            dataKey="followers"
            name="Followers"
            stroke="var(--chart-1)"
            strokeWidth={2}
            dot={{ r: 3 }}
            connectNulls={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
