import { Link2, Share2 } from "lucide-react";
import { Link } from "react-router-dom";
import EmptyState from "@/components/dashboard/EmptyState";
import {
  AccountStatusBadge,
  PLATFORM_META,
  PlatformIcon,
} from "@/components/social-accounts/PlatformBadge";
import { useHasPermission } from "@/hooks/usePermissions";

const SUPPORTED_PLATFORMS = [
  "LinkedIn",
  "Instagram",
  "Facebook",
  "X",
  "Pinterest",
];

export default function ConnectedAccountsPanel({ organizationId, accounts = [] }) {
  const { allowed: canConnect } = useHasPermission(organizationId, "social_accounts.connect");
  const { allowed: canManage } = useHasPermission(organizationId, "social_accounts.manage");

  return (
    <article className="flex flex-col gap-4 rounded-lg border border-border bg-card p-5 text-card-foreground shadow-2xs lg:col-span-4">
      <header className="flex items-center justify-between gap-2">
        <div>
          <h2 className="text-[15px] font-semibold text-card-foreground">
            Connected Social Accounts
          </h2>
          <p className="text-xs text-muted-foreground">
            Channel connection status
          </p>
        </div>
        {(canManage || canConnect) && (
          <Link
            to={`/workspace/${organizationId}/social-accounts`}
            className="shrink-0 rounded-lg border border-border bg-card px-2.5 py-1 text-xs font-medium text-foreground transition-colors hover:bg-muted"
          >
            Manage Accounts
          </Link>
        )}
      </header>

      {accounts.length > 0 ? (
        <ul className="divide-y divide-border">
          {accounts.map((account) => (
            <li key={account.id} className="flex items-center justify-between gap-2 py-2.5">
              <div className="flex min-w-0 items-center gap-2.5">
                <PlatformIcon platform={account.platform} className="h-4 w-4 shrink-0" />
                <div className="min-w-0">
                  <Link
                    to={`/workspace/${organizationId}/social-accounts/${account.id}`}
                    className="block truncate text-xs font-medium text-card-foreground hover:underline"
                  >
                    {account.account_name}
                  </Link>
                  <p className="text-[11px] text-muted-foreground">
                    {PLATFORM_META[account.platform]?.label || account.platform}
                  </p>
                </div>
              </div>
              <AccountStatusBadge status={account.status} />
            </li>
          ))}
        </ul>
      ) : (
        <EmptyState
          icon={Share2}
          title="No social accounts connected"
          description="Connect your organization's social channels to manage access and sync metadata."
          minHeightClass="min-h-[220px]"
          actions={
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-center gap-1.5">
                {SUPPORTED_PLATFORMS.map((platform) => (
                  <span
                    key={platform}
                    className="rounded-md border border-border bg-card px-2 py-0.5 text-[11px] font-medium text-muted-foreground"
                  >
                    {platform}
                  </span>
                ))}
              </div>
              {canConnect && (
                <Link
                  to={`/workspace/${organizationId}/social-accounts`}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
                >
                  <Link2 className="h-3.5 w-3.5" />
                  <span>Connect Social Account</span>
                </Link>
              )}
            </div>
          }
        />
      )}
    </article>
  );
}
