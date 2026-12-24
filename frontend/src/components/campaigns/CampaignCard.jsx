import { Calendar, Megaphone, Users } from "lucide-react";
import { Link } from "react-router-dom";
import CampaignStatusBadge, { OBJECTIVE_LABELS } from "@/components/campaigns/CampaignStatusBadge";
import { PlatformDot } from "@/components/calendar/PlatformAccents";

export default function CampaignCard({ campaign, organizationId, viewMode = "grid" }) {
  const platforms = Array.from(
    new Set((campaign.social_accounts || []).map((a) => a.platform))
  );
  const objectiveText =
    campaign.objective === "CUSTOM" && campaign.custom_objective
      ? campaign.custom_objective
      : OBJECTIVE_LABELS[campaign.objective] || campaign.objective;
  const stats = campaign.stats || {
    total_posts: 0,
    published_posts: 0,
    scheduled_posts: 0,
    completion_percent: 0,
  };

  if (viewMode === "list") {
    return (
      <Link
        to={`/workspace/${organizationId}/campaigns/${campaign.id}`}
        className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 transition-shadow hover:shadow-sm dark:border-border dark:bg-sidebar"
      >
        <div className="flex min-w-0 items-center gap-3.5">
          {campaign.cover_image_url ? (
            <img
              src={campaign.cover_image_url}
              alt={campaign.name}
              className="h-12 w-12 shrink-0 rounded-lg object-cover"
            />
          ) : (
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-[#EFE9DC] text-brand dark:bg-[#3A3730] dark:text-[#D0AC80]">
              <Megaphone className="h-5 w-5" />
            </div>
          )}
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="truncate text-sm font-semibold text-[#302E28] dark:text-slate-100">
                {campaign.name}
              </h3>
              <CampaignStatusBadge status={campaign.status} />
            </div>
            <p className="mt-0.5 text-xs text-muted-foreground">
              {objectiveText} ·{" "}
              <span className="font-mono tabular-nums">
                {campaign.start_date || "No start"} – {campaign.end_date || "No end"}
              </span>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-5 text-xs">
          <div className="flex items-center gap-1.5">
            {platforms.map((p) => (
              <PlatformDot key={p} platform={p} />
            ))}
          </div>
          <div className="font-mono tabular-nums text-muted-foreground">
            {stats.published_posts}/{stats.total_posts} published ({stats.completion_percent}%)
          </div>
          <span className="inline-flex items-center gap-1 text-slate-500">
            <Users className="h-3.5 w-3.5" />
            {campaign.members?.length || 0}
          </span>
        </div>
      </Link>
    );
  }

  return (
    <Link
      to={`/workspace/${organizationId}/campaigns/${campaign.id}`}
      className="group flex flex-col justify-between overflow-hidden rounded-xl border border-slate-200 bg-white transition-all hover:border-[#705B44] dark:hover:border-[#D0AC80]/50 hover:shadow-md dark:border-border dark:bg-sidebar"
    >
      <div>
        {campaign.cover_image_url ? (
          <img
            src={campaign.cover_image_url}
            alt={campaign.name}
            className="h-32 w-full object-cover"
          />
        ) : (
          <div className="flex h-24 items-center justify-between bg-gradient-to-r from-[#302E28] to-[#253552] px-5 text-white">
            <Megaphone className="h-6 w-6 text-[#D0AC80]" />
            <span className="rounded-full bg-white/10 px-2.5 py-0.5 text-[11px] font-medium">
              {objectiveText}
            </span>
          </div>
        )}

        <div className="space-y-3 p-4">
          <div className="flex items-start justify-between gap-2">
            <h3 className="line-clamp-1 text-base font-semibold text-[#302E28] group-hover:text-brand dark:text-slate-100 dark:group-hover:text-[#D0AC80]">
              {campaign.name}
            </h3>
            <CampaignStatusBadge status={campaign.status} />
          </div>

          <div className="flex items-center gap-1.5 font-mono text-xs text-slate-500 tabular-nums dark:text-slate-400">
            <Calendar className="h-3.5 w-3.5" />
            <span>
              {campaign.start_date || "Unscheduled"} – {campaign.end_date || "Unscheduled"}
            </span>
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="text-muted-foreground">Completion</span>
              <span className="font-mono font-semibold text-[#302E28] tabular-nums dark:text-slate-200">
                {stats.completion_percent}%
              </span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-[#292722]">
              <div
                className="h-full rounded-full bg-primary text-primary-foreground transition-all"
                style={{ width: `${stats.completion_percent}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between border-t border-slate-100 bg-slate-50/70 px-4 py-2.5 text-xs dark:border-border dark:bg-card">
        <div className="flex items-center gap-3 font-mono tabular-nums text-muted-foreground">
          <span>{stats.total_posts} posts</span>
          <span>{stats.scheduled_posts} sched</span>
          <span>{stats.published_posts} pub</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1">
            {platforms.slice(0, 4).map((p) => (
              <PlatformDot key={p} platform={p} className="h-2 w-2" />
            ))}
          </div>
          <span className="inline-flex items-center gap-1 text-slate-500">
            <Users className="h-3.5 w-3.5" />
            {campaign.members?.length || 0}
          </span>
        </div>
      </div>
    </Link>
  );
}
