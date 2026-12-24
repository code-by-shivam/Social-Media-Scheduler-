import { ArrowLeft, Sparkles } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import AppLayout from "@/components/layout/AppLayout";
import PermissionGuard from "@/components/permissions/PermissionGuard";

export default function ComingSoonPage({
  title,
  description,
  requiredPermission,
}) {
  const { organizationId } = useParams();

  return (
    <AppLayout organizationId={organizationId}>
      {({ organization }) => {
        if (!organization) return null;
        return (
          <PermissionGuard
            organizationId={organizationId}
            permission={requiredPermission}
            showForbiddenBanner
          >
            <div className="mx-auto mt-8 max-w-lg rounded-xl border border-border bg-card p-8 text-center text-card-foreground shadow-xs">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-accent text-brand">
                <Sparkles className="h-6 w-6" />
              </div>
              <span className="mt-4 inline-block rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-accent-foreground">
                Upcoming Module
              </span>
              <h1 className="font-heading mt-2 text-lg font-semibold text-card-foreground">
                {title}
              </h1>
              <p className="mt-2 text-sm text-muted-foreground">{description}</p>
              <Link
                to={`/workspace/${organizationId}`}
                className="mt-6 inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Back to Overview</span>
              </Link>
            </div>
          </PermissionGuard>
        );
      }}
    </AppLayout>
  );
}
