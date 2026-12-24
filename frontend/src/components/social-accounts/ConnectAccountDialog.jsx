import { useState } from "react";
import { AlertCircle, ExternalLink, Loader2, ShieldCheck, X } from "lucide-react";
import { toast } from "sonner";
import { PlatformIcon } from "@/components/social-accounts/PlatformBadge";
import { useInitiateConnectMutation, useSupportedPlatforms } from "@/hooks/useSocialAccounts";
import { getApiErrorMessage } from "@/services/api";

export default function ConnectAccountDialog({ open, onOpenChange, organizationId }) {
  const [pendingPlatform, setPendingPlatform] = useState(null);
  const { data: platformsData, isLoading } = useSupportedPlatforms(organizationId, open);
  const connectMutation = useInitiateConnectMutation(organizationId);

  if (!open) return null;

  const platforms = platformsData?.items || [];

  const handleConnect = async (platformItem) => {
    if (!platformItem.configured) return;
    setPendingPlatform(platformItem.platform);
    try {
      const result = await connectMutation.mutateAsync(platformItem.platform);
      if (result?.redirect_url) {
        window.location.assign(result.redirect_url);
      } else {
        toast.error("Provider did not return an authorization URL.");
        setPendingPlatform(null);
      }
    } catch (err) {
      setPendingPlatform(null);
      toast.error(getApiErrorMessage(err, "Unable to initiate social account connection."));
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="fixed inset-0 bg-sidebar/60 backdrop-blur-[1px]"
        aria-hidden="true"
        onClick={() => !pendingPlatform && onOpenChange(false)}
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="connect-dialog-title"
        className="relative z-50 w-full max-w-2xl rounded-xl border border-border bg-card text-card-foreground shadow-2xl "
      >
        <div className="flex items-start justify-between gap-4 border-b border-slate-200 px-6 py-4 dark:border-border">
          <div>
            <h2
              id="connect-dialog-title"
              className="text-lg font-semibold text-foreground"
            >
              Connect a Social Account
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              Authorize a supported platform via Composio OAuth. Multiple accounts per platform are
              supported.
            </p>
          </div>
          <button
            type="button"
            disabled={Boolean(pendingPlatform)}
            onClick={() => onOpenChange(false)}
            aria-label="Close dialog"
            className="rounded-md p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-sidebar-hover"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="max-h-[70vh] overflow-y-auto px-6 py-5">
          {isLoading ? (
            <div className="flex items-center justify-center py-12 text-sm text-slate-500">
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Loading supported platforms...
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {platforms.map((item) => {
                const isConnecting = pendingPlatform === item.platform;
                const buttonLabel = !item.configured
                  ? "Configuration Required"
                  : item.platform === "FACEBOOK"
                    ? "Connect Facebook Page"
                    : `Connect ${item.display_name}`;

                return (
                  <div
                    key={item.platform}
                    className="flex flex-col justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50/60 p-4 dark:border-border dark:bg-[#151E2E]"
                  >
                    <div className="space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2.5">
                          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-card text-card-foreground ">
                            <PlatformIcon platform={item.platform} className="h-5 w-5" />
                          </div>
                          <div>
                            <h3 className="text-sm font-semibold text-foreground">
                              {item.display_name}
                            </h3>
                            <p className="text-[11px] text-muted-foreground">
                              {item.account_target_label}
                            </p>
                          </div>
                        </div>
                        {item.connected_count > 0 && (
                          <span className="rounded-full bg-accent px-2 py-0.5 text-[11px] font-medium text-accent-foreground">
                            {item.connected_count} connected
                          </span>
                        )}
                      </div>

                      <p className="text-xs text-muted-foreground">
                        {item.description}
                      </p>

                      {!item.configured && item.configuration_reason && (
                        <div className="flex items-start gap-1.5 rounded-md bg-[#F5F3FF] px-2.5 py-1.5 text-[11px] text-[#5B21B6] dark:bg-[#2E1065] dark:text-[#DDD6FE]">
                          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                          <span>{item.configuration_reason}</span>
                        </div>
                      )}
                    </div>

                    <button
                      type="button"
                      disabled={!item.configured || Boolean(pendingPlatform)}
                      onClick={() => handleConnect(item)}
                      className={
                        item.configured
                          ? "inline-flex w-full items-center justify-center gap-1.5 rounded-md bg-primary px-3 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-60 dark:bg-[#6989FF] dark:text-[#001551] dark:hover:bg-[#5A7AE6]"
                          : "inline-flex w-full items-center justify-center gap-1.5 rounded-md border border-[#DDD6FE] bg-[#F5F3FF] px-3 py-2 text-xs font-medium text-[#5B21B6] cursor-not-allowed dark:border-[#4C1D95] dark:bg-[#2E1065] dark:text-[#DDD6FE]"
                      }
                    >
                      {isConnecting ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          <span>Redirecting...</span>
                        </>
                      ) : item.configured ? (
                        <>
                          <ExternalLink className="h-3.5 w-3.5" />
                          <span>{buttonLabel}</span>
                        </>
                      ) : (
                        <span>{buttonLabel}</span>
                      )}
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="flex items-center justify-between gap-4 border-t border-slate-200 bg-slate-50 px-6 py-3.5 rounded-b-xl dark:border-border dark:bg-[#151E2E]">
          <div className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
            <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
            <span>Credentials are never collected or stored by SocialPilot.</span>
          </div>
          <button
            type="button"
            disabled={Boolean(pendingPlatform)}
            onClick={() => onOpenChange(false)}
            className="rounded-md border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:bg-secondary dark:text-slate-200"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
