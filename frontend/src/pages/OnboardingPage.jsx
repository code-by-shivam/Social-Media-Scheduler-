import { CheckCircle2, LogOut, Send } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { useCurrentUser, useLogoutMutation } from "@/hooks/useAuth";
import { useAuthStore } from "@/stores/authStore";

export default function OnboardingPage() {
  const navigate = useNavigate();
  const storeUser = useAuthStore((state) => state.user);
  const { data: queryUser } = useCurrentUser();
  const logoutMutation = useLogoutMutation();

  const user = queryUser || storeUser;

  const handleLogout = async () => {
    await logoutMutation.mutateAsync();
    toast.success("Logged out successfully.");
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border bg-header">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <Send className="h-4 w-4" />
            </div>
            <span className="text-base font-semibold tracking-tight text-foreground">
              SocialPilot
            </span>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            disabled={logoutMutation.isPending}
            className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-3.5 py-2 text-sm font-medium text-foreground transition-colors hover:bg-muted disabled:opacity-60"
          >
            <LogOut className="h-4 w-4" />
            <span>{logoutMutation.isPending ? "Signing out..." : "Logout"}</span>
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-xl px-6 py-16">
        <section className="rounded-xl border border-border bg-card p-8 text-card-foreground shadow-xs">
          <div className="inline-flex items-center gap-2 rounded-full border border-success/30 bg-success-bg px-3 py-1 text-xs font-medium text-success-foreground">
            <CheckCircle2 className="h-3.5 w-3.5 text-success" />
            <span>Logged in</span>
          </div>

          <h1 className="font-heading mt-4 text-2xl font-semibold tracking-tight text-card-foreground">
            Welcome, {user?.full_name || "User"}
          </h1>
          {user?.email && <p className="mt-1 text-sm text-muted-foreground">{user.email}</p>}

          <div className="mt-6 rounded-lg border border-border bg-muted/50 p-4 text-sm leading-relaxed text-muted-foreground">
            Your account is authenticated and ready. Workspace setup will be available in the next
            development phase.
          </div>
        </section>
      </main>
    </div>
  );
}
