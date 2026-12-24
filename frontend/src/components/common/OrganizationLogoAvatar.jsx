import { Building2 } from "lucide-react";
import { useAuthenticatedLogoUrl } from "@/hooks/useOrganizations";
import { cn } from "@/lib/utils";

export default function OrganizationLogoAvatar({
  organization,
  className = "h-9 w-9 rounded-lg",
  iconClassName = "h-4 w-4",
}) {
  const logoUrl = useAuthenticatedLogoUrl(organization?.id, organization?.logo_url);

  return (
    <div
      className={cn(
        "flex shrink-0 items-center justify-center overflow-hidden border border-border bg-accent text-brand",
        className
      )}
    >
      {logoUrl ? (
        <img
          src={logoUrl}
          alt={`${organization?.name || "Organization"} logo`}
          className="h-full w-full object-cover"
        />
      ) : (
        <Building2 className={iconClassName} aria-hidden="true" />
      )}
    </div>
  );
}
