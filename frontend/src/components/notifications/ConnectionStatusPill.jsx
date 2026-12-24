import { Loader2, WifiOff } from "lucide-react";
import { useNotificationStore } from "@/stores/notificationStore";

const STATUS_LEGEND = [
  {
    key: "connected",
    label: "Green dot:",
    description: "real-time WebSocket updates",
  },
  {
    key: "reconnecting",
    label: "Orange spinner:",
    description: "connecting / reconnecting",
  },
  {
    key: "offline",
    label: "Grey Wi-Fi icon:",
    description: "WebSocket offline (REST polling)",
  },
];

export default function ConnectionStatusPill({ compact = false }) {
  const wsStatus = useNotificationStore((state) => state.wsStatus);

  const normalizedStatus =
    wsStatus === "connected"
      ? "connected"
      : wsStatus === "connecting" || wsStatus === "reconnecting"
        ? "reconnecting"
        : "offline";

  const tooltipAlignClass = compact ? "right-0" : "left-0";

  const renderPill = () => {
    if (normalizedStatus === "connected") {
      return (
        <span
          role="status"
          tabIndex={0}
          aria-label="Connection status: Green dot - real-time WebSocket updates"
          className="inline-flex cursor-default items-center gap-1.5 rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-[11px] font-semibold text-[#00210A] focus:outline-none focus:ring-2 focus:ring-ring dark:bg-[#005323] dark:text-[#C5FFCA]"
        >
          <span className="h-1.5 w-1.5 rounded-full bg-[#006D30] dark:bg-[#79DB8D]" />
          {!compact && <span>Live updates active</span>}
        </span>
      );
    }

    if (normalizedStatus === "reconnecting") {
      return (
        <span
          role="status"
          tabIndex={0}
          aria-label="Connection status: Orange spinner - connecting or reconnecting"
          className="inline-flex cursor-default items-center gap-1.5 rounded-full bg-[#FFEDD5] px-2.5 py-0.5 text-[11px] font-semibold text-[#331200] focus:outline-none focus:ring-2 focus:ring-ring dark:bg-[#763300] dark:text-[#FFDBCA]"
        >
          <Loader2 className="h-3 w-3 animate-spin" />
          {!compact && (
            <span>{wsStatus === "connecting" ? "Connecting..." : "Reconnecting..."}</span>
          )}
        </span>
      );
    }

    return (
      <span
        role="status"
        tabIndex={0}
        aria-label="Connection status: Grey Wi-Fi icon - WebSocket offline"
        className="inline-flex cursor-default items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600 focus:outline-none focus:ring-2 focus:ring-ring dark:bg-[#3A3730] dark:text-slate-300"
      >
        <WifiOff className="h-3 w-3" />
        {!compact && <span>Polling fallback</span>}
      </span>
    );
  };

  return (
    <div className="group relative inline-flex items-center">
      {renderPill()}

      <div
        role="tooltip"
        className={`pointer-events-none invisible absolute ${tooltipAlignClass} top-full z-40 mt-2 w-64 rounded-xl border border-border bg-popover p-3 text-xs text-popover-foreground opacity-0 shadow-lg transition-all duration-150 group-hover:visible group-hover:opacity-100 group-focus-within:visible group-focus-within:opacity-100`}
      >
        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
          Connection Status
        </p>
        <ul className="space-y-1.5">
          {STATUS_LEGEND.map((item) => {
            const isActive = normalizedStatus === item.key;
            return (
              <li
                key={item.key}
                className={`flex items-start gap-2 rounded-md px-1.5 py-1 ${
                  isActive ? "bg-muted/70 text-foreground" : "text-muted-foreground"
                }`}
              >
                <span className="mt-0.5 flex h-3.5 w-3.5 shrink-0 items-center justify-center">
                  {item.key === "connected" && (
                    <span className="h-2 w-2 rounded-full bg-[#006D30] dark:bg-[#79DB8D]" />
                  )}
                  {item.key === "reconnecting" && (
                    <Loader2 className="h-3 w-3 text-[#C2410C] dark:text-[#FFDBCA]" />
                  )}
                  {item.key === "offline" && (
                    <WifiOff className="h-3 w-3 text-slate-500 dark:text-slate-400" />
                  )}
                </span>
                <span className="leading-snug">
                  <span className="font-semibold text-foreground">{item.label}</span>{" "}
                  {item.description}
                </span>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
