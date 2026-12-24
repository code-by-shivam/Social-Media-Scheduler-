import { ExternalLink, X } from "lucide-react";
import { usePostAnalyticsDetail } from "@/hooks/useAnalytics";

function fmtNum(v) {
  if (v === null || v === undefined) return "N/A";
  return Number(v).toLocaleString();
}

export default function PostAnalyticsDetailsDrawer({ organizationId, postId, onClose }) {
  const { data, isLoading, isError } = usePostAnalyticsDetail(
    organizationId,
    postId,
    Boolean(postId)
  );

  if (!postId) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-sidebar/50 backdrop-blur-xs">
      <div className="flex h-full w-full max-w-xl flex-col border-l border-border bg-card text-card-foreground shadow-2xl">
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
          <div>
            <h2 className="font-heading text-lg font-semibold text-card-foreground">
              Post Analytics Details
            </h2>
            <p className="text-xs text-muted-foreground">
              Target-level metrics and external post references
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
            aria-label="Close drawer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto p-6">
          {isLoading && (
            <div className="space-y-3">
              <div className="h-20 animate-pulse rounded-lg bg-muted" />
              <div className="h-32 animate-pulse rounded-lg bg-muted" />
            </div>
          )}

          {isError && (
            <div className="rounded-lg border border-destructive/30 bg-destructive-bg p-4 text-sm text-destructive-foreground">
              Unable to load post analytics details.
            </div>
          )}

          {data && (
            <>
              <div className="rounded-xl border border-border bg-muted/50 p-4">
                <p className="whitespace-pre-wrap text-sm text-foreground">
                  {data.caption || "No caption"}
                </p>
                <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted-foreground">
                  {data.author_name && <span>Author: {data.author_name}</span>}
                  {data.campaign_name && <span>Campaign: {data.campaign_name}</span>}
                </div>
              </div>

              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-card-foreground">
                  Publishing Targets ({data.targets?.length || 0})
                </h3>
                {(data.targets || []).map((t) => (
                  <div
                    key={t.publishing_target_id || `${t.social_account_id}-${t.external_post_id}`}
                    className="rounded-xl border border-border bg-card p-4"
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="inline-flex items-center rounded-md bg-secondary px-2 py-0.5 text-xs font-medium text-secondary-foreground">
                          {t.platform}
                        </span>
                        <span className="ml-2 text-sm font-medium text-card-foreground">
                          {t.account_name}
                        </span>
                      </div>
                      {t.external_post_url && (
                        <a
                          href={t.external_post_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:underline"
                        >
                          View Post <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      )}
                    </div>

                    <div className="mt-3 grid grid-cols-3 gap-3 text-xs">
                      <div className="rounded-lg bg-muted/60 p-2">
                        <div className="text-muted-foreground">Impressions</div>
                        <div className="mt-0.5 font-semibold text-card-foreground">
                          {fmtNum(t.impressions)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-muted/60 p-2">
                        <div className="text-muted-foreground">Reach</div>
                        <div className="mt-0.5 font-semibold text-card-foreground">
                          {fmtNum(t.reach)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-muted/60 p-2">
                        <div className="text-muted-foreground">Engagements</div>
                        <div className="mt-0.5 font-semibold text-card-foreground">
                          {fmtNum(t.engagements)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-muted/60 p-2">
                        <div className="text-muted-foreground">Likes</div>
                        <div className="mt-0.5 font-semibold text-card-foreground">
                          {fmtNum(t.likes)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-muted/60 p-2">
                        <div className="text-muted-foreground">Comments</div>
                        <div className="mt-0.5 font-semibold text-card-foreground">
                          {fmtNum(t.comments)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-muted/60 p-2">
                        <div className="text-muted-foreground">Eng. Rate</div>
                        <div className="mt-0.5 font-semibold text-card-foreground">
                          {t.engagement_rate !== null && t.engagement_rate !== undefined
                            ? `${t.engagement_rate}%`
                            : "N/A"}
                        </div>
                      </div>
                    </div>

                    {t.availability_note && (
                      <p className="mt-2 text-xs text-warning">
                        {t.availability_note}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
