export default function StatCard({ title, value, sublabel, icon: Icon }) {
  return (
    <article className="flex h-full flex-col justify-between gap-3 rounded-lg border border-border bg-card p-5 text-card-foreground shadow-2xs">
      <header className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-muted-foreground">{title}</span>
        {Icon && (
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-accent text-brand">
            <Icon className="h-4 w-4" />
          </span>
        )}
      </header>
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-[26px] font-bold leading-8 tracking-tight tabular-nums text-card-foreground">
          {value}
        </span>
        {sublabel && (
          <span className="text-xs text-muted-foreground">{sublabel}</span>
        )}
      </div>
    </article>
  );
}
