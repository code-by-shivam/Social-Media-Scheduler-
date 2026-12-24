import { useEffect } from "react";
import { Loader2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { refreshAccessToken } from "@/services/api";
import { resolvePostAuthDestination } from "@/utils/postAuthNavigation";

export default function OAuthCallbackPage() {
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    refreshAccessToken()
      .then(async () => {
        if (!active) return;
        const destination = await resolvePostAuthDestination();
        if (active) {
          navigate(destination, { replace: true });
        }
      })
      .catch(() => {
        if (active) {
          navigate("/login?error=Unable+to+complete+Google+sign-in", { replace: true });
        }
      });

    return () => {
      active = false;
    };
  }, [navigate]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background text-foreground">
      <div className="flex items-center gap-2.5 text-sm text-muted-foreground">
        <Loader2 className="h-5 w-5 animate-spin text-brand" />
        <span>Completing sign-in...</span>
      </div>
    </div>
  );
}
