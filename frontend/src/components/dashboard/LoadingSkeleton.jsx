export function StatCardSkeleton() {
  return (
    <div className="flex h-28 animate-pulse flex-col justify-between rounded-lg border border-border bg-card p-5">
      <div className="flex items-center justify-between">
        <div className="h-3.5 w-32 rounded bg-secondary" />
        <div className="h-8 w-8 rounded-lg bg-secondary" />
      </div>
      <div className="flex items-baseline justify-between">
        <div className="h-7 w-12 rounded bg-secondary" />
        <div className="h-3 w-20 rounded bg-muted" />
      </div>
    </div>
  );
}

export function PanelSkeleton({ rows = 4 }) {
  return (
    <div className="animate-pulse space-y-3 rounded-lg border border-border bg-card p-5">
      <div className="h-4 w-40 rounded bg-secondary" />
      <div className="space-y-2.5 pt-2">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="h-10 w-full rounded bg-muted" />
        ))}
      </div>
    </div>
  );
}
