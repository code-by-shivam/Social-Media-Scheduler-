export default function EmptyState({
  icon: Icon,
  title,
  description,
  actions = null,
  minHeightClass = "min-h-[180px]",
}) {
  return (
    <div
      className={`flex flex-1 flex-col items-center justify-center gap-3 rounded-lg border border-dashed border-border bg-muted/50 p-6 text-center ${minHeightClass}`}
    >
      {Icon && (
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-secondary text-muted-foreground">
          <Icon className="h-5 w-5" />
        </div>
      )}
      <div className="max-w-sm space-y-1">
        <h3 className="text-sm font-semibold text-foreground">{title}</h3>
        {description && (
          <p className="text-xs leading-relaxed text-muted-foreground">
            {description}
          </p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center justify-center gap-2">{actions}</div>}
    </div>
  );
}
