import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, KeyRound, Laptop, Loader2, LogOut, Shield, Trash2, User } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import PasswordInput from "@/components/auth/PasswordInput";
import AppLayout from "@/components/layout/AppLayout";
import NotificationSettingsPanel from "@/components/notifications/NotificationSettingsPanel";
import ThemeSwitcher from "@/components/theme/ThemeSwitcher";
import { useCurrentUser, useLogoutMutation } from "@/hooks/useAuth";
import { getApiErrorMessage } from "@/services/api";
import { authService } from "@/services/authService";
import { useWorkspaceStore } from "@/stores/workspaceStore";

const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, "Current password is required."),
    new_password: z
      .string()
      .min(8, "Password must be at least 8 characters.")
      .max(128)
      .regex(/[A-Z]/, "Must include an uppercase letter.")
      .regex(/[a-z]/, "Must include a lowercase letter.")
      .regex(/\d/, "Must include a number."),
    confirm_password: z.string().min(1, "Please confirm your new password."),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: "New passwords do not match.",
    path: ["confirm_password"],
  });

export default function AccountPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const selectedOrganizationId = useWorkspaceStore((state) => state.selectedOrganizationId);
  const { data: user, isLoading: userLoading } = useCurrentUser();
  const logoutMutation = useLogoutMutation();
  const [revokingId, setRevokingId] = useState(null);

  const activeTab = location.pathname.includes("/sessions")
    ? "sessions"
    : location.pathname.includes("/settings")
      ? "settings"
      : "profile";

  const { data: sessions = [], isLoading: sessionsLoading } = useQuery({
    queryKey: ["auth", "sessions"],
    queryFn: authService.getSessions,
    enabled: activeTab === "sessions",
  });

  const revokeSessionMutation = useMutation({
    mutationFn: authService.revokeSession,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["auth", "sessions"] });
      toast.success("Session revoked.");
    },
    onError: (err) => {
      toast.error(getApiErrorMessage(err, "Unable to revoke session."));
    },
  });

  const changePasswordMutation = useMutation({
    mutationFn: authService.changePassword,
    onSuccess: () => {
      toast.success("Password updated. Other sessions have been signed out.");
      reset();
    },
    onError: (err) => {
      toast.error(getApiErrorMessage(err, "Unable to change password."));
    },
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: {
      current_password: "",
      new_password: "",
      confirm_password: "",
    },
  });

  const handleLogoutAll = async () => {
    try {
      await authService.logoutAll();
      await logoutMutation.mutateAsync();
      toast.success("Signed out from all devices.");
      navigate("/login", { replace: true });
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Unable to sign out all sessions."));
    }
  };

  return (
    <AppLayout organizationId={selectedOrganizationId}>
      <div className="mx-auto w-full max-w-3xl space-y-6">
        <div>
          <h1 className="font-heading text-xl font-semibold text-foreground">
            Account &amp; Security
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage your personal profile, password, and active login sessions.
          </p>
        </div>

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 dark:border-border">
          <Link
            to="/account/profile"
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              activeTab === "profile"
                ? "bg-primary text-primary-foreground text-white"
                : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-muted"
            }`}
          >
            <User className="h-3.5 w-3.5" />
            <span>My Profile</span>
          </Link>
          <Link
            to="/account/settings"
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              activeTab === "settings"
                ? "bg-primary text-primary-foreground text-white"
                : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-muted"
            }`}
          >
            <KeyRound className="h-3.5 w-3.5" />
            <span>Account Settings</span>
          </Link>
          <Link
            to="/account/sessions"
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              activeTab === "sessions"
                ? "bg-primary text-primary-foreground text-white"
                : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-muted"
            }`}
          >
            <Laptop className="h-3.5 w-3.5" />
            <span>Active Sessions</span>
          </Link>
        </div>

        {activeTab === "profile" && (
          <div className="rounded-xl border border-border bg-card text-card-foreground p-6 shadow-xs ">
            {userLoading ? (
              <div className="flex items-center gap-2 text-sm text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin text-brand" />
                <span>Loading profile...</span>
              </div>
            ) : (
              <dl className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs font-medium text-muted-foreground">
                    Full Name
                  </dt>
                  <dd className="mt-1 font-medium text-foreground">
                    {user?.full_name || "—"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium text-muted-foreground">
                    Email Address
                  </dt>
                  <dd className="mt-1 font-medium text-foreground">
                    {user?.email || "—"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium text-muted-foreground">
                    Password Authentication
                  </dt>
                  <dd className="mt-1 flex items-center gap-1.5 text-xs font-medium text-foreground">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                    <span>{user?.has_password ? "Enabled" : "Not configured"}</span>
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium text-muted-foreground">
                    Google OAuth
                  </dt>
                  <dd className="mt-1 text-xs font-medium text-foreground">
                    {user?.google_linked ? "Linked" : "Not linked"}
                  </dd>
                </div>
              </dl>
            )}
          </div>
        )}

        {activeTab === "settings" && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-border bg-card p-5 shadow-xs">
              <div>
                <h2 className="text-sm font-semibold text-foreground">Appearance</h2>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  Choose Warm Ivory (Light), Warm Charcoal (Dark), or match your system preference.
                </p>
              </div>
              <ThemeSwitcher variant="segmented" />
            </div>
            <NotificationSettingsPanel organizationId={selectedOrganizationId} />
            <div className="rounded-xl border border-border bg-card text-card-foreground p-6 shadow-xs ">
              <h2 className="text-sm font-semibold text-foreground">
                Change Password
              </h2>
              <p className="mt-1 text-xs text-muted-foreground">
                Updating your password automatically revokes other active sessions.
              </p>

              <form
                onSubmit={handleSubmit((values) => changePasswordMutation.mutate(values))}
                noValidate
                className="mt-4 space-y-4"
              >
                <PasswordInput
                  id="current_password"
                  label="Current password"
                  autoComplete="current-password"
                  error={errors.current_password?.message}
                  registerProps={register("current_password")}
                />
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <PasswordInput
                    id="new_password"
                    label="New password"
                    autoComplete="new-password"
                    error={errors.new_password?.message}
                    registerProps={register("new_password")}
                  />
                  <PasswordInput
                    id="confirm_password"
                    label="Confirm new password"
                    autoComplete="new-password"
                    error={errors.confirm_password?.message}
                    registerProps={register("confirm_password")}
                  />
                </div>
                <button
                  type="submit"
                  disabled={changePasswordMutation.isPending}
                  className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-60"
                >
                  {changePasswordMutation.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  <span>Update Password</span>
                </button>
              </form>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-red-200 bg-white p-5 dark:border-red-900/40 dark:bg-[#302E28]">
              <div>
                <h2 className="text-sm font-semibold text-foreground">
                  Sign out everywhere
                </h2>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  Revoke all refresh tokens across every browser and device.
                </p>
              </div>
              <button
                type="button"
                onClick={handleLogoutAll}
                className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs font-medium text-red-700 hover:bg-red-100 dark:border-red-900/50 dark:bg-red-950/30 dark:text-red-400"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Logout All Devices</span>
              </button>
            </div>
          </div>
        )}

        {activeTab === "sessions" && (
          <div className="rounded-xl border border-border bg-card text-card-foreground p-6 shadow-xs ">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-foreground">
                Active Sessions
              </h2>
              <Shield className="h-4 w-4 text-brand" />
            </div>

            {sessionsLoading ? (
              <div className="flex items-center gap-2 text-sm text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin text-brand" />
                <span>Loading sessions...</span>
              </div>
            ) : sessions.length === 0 ? (
              <p className="text-xs text-slate-500">No active sessions found.</p>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-[#454139]">
                {sessions.map((session) => (
                  <div
                    key={session.id}
                    className="flex flex-wrap items-center justify-between gap-3 py-3"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="truncate text-xs font-medium text-foreground">
                          {session.user_agent || "Browser session"}
                        </p>
                        {session.is_current && (
                          <span className="rounded bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400">
                            Current
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-[11px] text-muted-foreground">
                        IP: {session.ip_address || "Unknown"} · Last active:{" "}
                        {new Date(session.created_at).toLocaleString()}
                      </p>
                    </div>

                    {!session.is_current && (
                      <button
                        type="button"
                        disabled={revokeSessionMutation.isPending && revokingId === session.id}
                        onClick={() => {
                          setRevokingId(session.id);
                          revokeSessionMutation.mutate(session.id);
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-red-600 hover:bg-red-50 dark:border-border dark:text-red-400 dark:hover:bg-red-950/30"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        <span>Revoke</span>
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
