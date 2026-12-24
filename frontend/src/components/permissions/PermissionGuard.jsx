import { ShieldAlert } from "lucide-react";
import { useHasPermissions } from "@/hooks/usePermissions";

export default function PermissionGuard({
  organizationId,
  permission,
  permissions,
  requireAll = true,
  fallback = null,
  showForbiddenBanner = false,
  children,
}) {
  const keys = permission ? [permission] : permissions || [];
  const { allowed, isLoading } = useHasPermissions(organizationId, keys, { requireAll });

  if (isLoading) {
    return null;
  }

  if (!allowed) {
    if (showForbiddenBanner) {
      return (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/70 p-5 text-sm text-amber-900">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div>
            <p className="font-semibold">Access Restricted</p>
            <p className="mt-0.5 text-xs text-amber-800">
              You do not have the required permissions in this workspace to view or perform this
              action.
            </p>
          </div>
        </div>
      );
    }
    return fallback;
  }

  return children;
}
