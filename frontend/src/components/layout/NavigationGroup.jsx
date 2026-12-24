import { NavLink } from "react-router-dom";

export default function NavigationGroup({ title, items, collapsed = false, onNavigate }) {
  if (!items || items.length === 0) {
    return null;
  }

  if (collapsed) {
    return (
      <div className="flex w-full flex-col items-center gap-1.5">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              title={item.label}
              aria-label={item.label}
              onClick={onNavigate}
              className={({ isActive }) =>
                `group relative flex h-10 w-10 items-center justify-center rounded-lg transition-colors duration-100 ${
                  isActive
                    ? "bg-sidebar-active text-sidebar-active-foreground"
                    : "text-sidebar-muted hover:bg-sidebar-hover hover:text-sidebar-foreground"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
            </NavLink>
          );
        })}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-0.5">
      <span className="px-2.5 text-[10px] font-semibold uppercase tracking-wider text-sidebar-muted">
        {title}
      </span>
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={onNavigate}
            className={({ isActive }) =>
              `flex items-center justify-between gap-2.5 rounded-lg px-2.5 py-1.5 text-[13px] font-medium transition-colors duration-100 ${
                isActive
                  ? "bg-sidebar-active text-sidebar-active-foreground"
                  : "text-sidebar-muted hover:bg-sidebar-hover hover:text-sidebar-foreground"
              }`
            }
          >
            <div className="flex min-w-0 items-center gap-2.5">
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </div>
            {item.upcoming && (
              <span className="rounded bg-white/10 px-1.5 py-0.5 text-[10px] font-medium text-sidebar-foreground/80">
                Soon
              </span>
            )}
          </NavLink>
        );
      })}
    </div>
  );
}
