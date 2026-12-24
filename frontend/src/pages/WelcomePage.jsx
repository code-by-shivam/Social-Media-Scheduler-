import { CheckCircle2, Loader2, RefreshCw, XCircle } from "lucide-react";
import { useHealthCheck } from "@/hooks/useHealthCheck";

export default function WelcomePage() {
  const appName = import.meta.env.VITE_APP_NAME || "SocialPilot";
  const { data, isLoading, isError, error, refetch, isFetching } = useHealthCheck();

  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-6">
      <section className="w-full max-w-md rounded-xl border bg-card p-6 text-card-foreground shadow-sm">
        <div className="space-y-1.5">
          <h1 className="text-2xl font-semibold tracking-tight">{appName}</h1>
          <p className="text-sm text-muted-foreground">
            Social Media Scheduler &amp; Campaign Management Platform
          </p>
        </div>

        <div className="mt-6 rounded-lg border bg-muted/40 p-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium">Backend API Status</span>
            <button
              type="button"
              onClick={() => refetch()}
              disabled={isFetching}
              className="inline-flex items-center gap-1.5 rounded-md border bg-background px-2.5 py-1 text-xs font-medium hover:bg-accent disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isFetching ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>

          <div className="mt-3">
            {isLoading && (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Checking API connectivity...</span>
              </div>
            )}

            {!isLoading && !isError && data && (
              <div className="space-y-1 text-sm">
                <div className="flex items-center gap-2 font-medium text-emerald-600">
                  <CheckCircle2 className="h-4 w-4" />
                  <span>Connected ({data.status})</span>
                </div>
                <p className="text-xs text-muted-foreground">
                  {data.service} &middot; v{data.version}
                </p>
              </div>
            )}

            {!isLoading && isError && (
              <div className="space-y-1 text-sm">
                <div className="flex items-center gap-2 font-medium text-destructive">
                  <XCircle className="h-4 w-4" />
                  <span>Connection failed</span>
                </div>
                <p className="text-xs text-muted-foreground">
                  {error?.message || "Unable to reach the backend API."}
                </p>
              </div>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
