import { useEffect, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, Loader2, XCircle } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { completeComposioCallback } from "@/services/socialAccountService";
import { getApiErrorMessage } from "@/services/api";

export default function ComposioCallbackPage() {
  const [searchParams] = useSearchParams();
  const [state, setState] = useState({ status: "loading", result: null, error: null });
  const triggeredRef = useRef(false);

  useEffect(() => {
    if (triggeredRef.current) return;
    triggeredRef.current = true;

    const attemptId = searchParams.get("attempt_id");
    const oauthState = searchParams.get("state");
    if (!attemptId || !oauthState) {
      setState({
        status: "error",
        result: null,
        error: "Missing OAuth callback verification parameters.",
      });
      return;
    }

    const params = {
      attempt_id: attemptId,
      state: oauthState,
    };
    const sessionUri = searchParams.get("session_uri");
    const connectedAccountId = searchParams.get("connected_account_id");
    const errorParam = searchParams.get("error");
    const statusParam = searchParams.get("status");
    if (sessionUri) params.session_uri = sessionUri;
    if (connectedAccountId) params.connected_account_id = connectedAccountId;
    if (errorParam) params.error = errorParam;
    if (statusParam) params.status = statusParam;

    completeComposioCallback(params)
      .then((res) => {
        if (res.status === "CANCELLED") {
          setState({ status: "cancelled", result: res, error: null });
        } else if (res.status === "FAILED" || res.status === "EXPIRED") {
          setState({
            status: "error",
            result: res,
            error: res.sanitized_error_code || "Authorization could not be completed.",
          });
        } else {
          setState({ status: "success", result: res, error: null });
        }
      })
      .catch((err) => {
        setState({
          status: "error",
          result: null,
          error: getApiErrorMessage(err, "Unable to verify social account authorization."),
        });
      });
  }, [searchParams]);

  const orgId = state.result?.organization_id;
  const accountsUrl = orgId ? `/workspace/${orgId}/social-accounts` : "/workspaces";

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 text-foreground">
      <div className="w-full max-w-md rounded-xl border border-border bg-card p-6 text-center text-card-foreground shadow-sm">
        {state.status === "loading" && (
          <>
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-info-bg text-info">
              <Loader2 className="h-6 w-6 animate-spin" />
            </div>
            <h1 className="font-heading text-lg font-semibold text-card-foreground">
              Waiting for authorization
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              Verifying your identity and finalizing the social account connection with Composio...
            </p>
          </>
        )}

        {state.status === "success" && (
          <>
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-success-bg text-success">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <h1 className="font-heading text-lg font-semibold text-card-foreground">
              Connection successful
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              Your social account has been verified and added to your workspace.
            </p>
            <div className="mt-6 flex flex-col gap-2">
              <Link
                to={accountsUrl}
                className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
              >
                Return to Social Accounts
              </Link>
            </div>
          </>
        )}

        {state.status === "cancelled" && (
          <>
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-warning-bg text-warning">
              <AlertCircle className="h-6 w-6" />
            </div>
            <h1 className="font-heading text-lg font-semibold text-card-foreground">
              Authorization cancelled
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              You cancelled the OAuth authorization request. No account was connected.
            </p>
            <div className="mt-6">
              <Link
                to={accountsUrl}
                className="inline-block rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
              >
                Back to Social Accounts
              </Link>
            </div>
          </>
        )}

        {state.status === "error" && (
          <>
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-destructive-bg text-destructive">
              <XCircle className="h-6 w-6" />
            </div>
            <h1 className="font-heading text-lg font-semibold text-card-foreground">
              Connection failed
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">{state.error}</p>
            <div className="mt-6">
              <Link
                to={accountsUrl}
                className="inline-block rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-hover"
              >
                Return to Social Accounts
              </Link>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
