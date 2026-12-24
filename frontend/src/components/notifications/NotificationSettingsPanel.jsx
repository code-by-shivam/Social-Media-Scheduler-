import { useState } from "react";
import { BellRing, Lock, RotateCcw, Volume2, VolumeX } from "lucide-react";
import { toast } from "sonner";
import {
  useNotificationPreferences,
  useReminderPreferences,
  useUpdateNotificationPreferences,
  useUpdateReminderPreferences,
} from "@/hooks/useNotifications";
import { useNotificationStore } from "@/stores/notificationStore";
import { CATEGORY_META } from "@/utils/notificationPresentation";
import { playNotificationSound } from "@/utils/notificationSound";

export default function NotificationSettingsPanel({ organizationId = null }) {
  const { data: prefsData, isLoading: prefsLoading } =
    useNotificationPreferences(organizationId);
  const { data: remindersData, isLoading: remindersLoading } =
    useReminderPreferences(organizationId);

  const updatePrefsMutation = useUpdateNotificationPreferences(organizationId);
  const updateRemindersMutation = useUpdateReminderPreferences(organizationId);

  const muted = useNotificationStore((state) => state.muted);
  const setMuted = useNotificationStore((state) => state.setMuted);

  const [subTab, setSubTab] = useState("categories");

  const preferences = prefsData?.preferences || [];
  const soundEnabled = Boolean(prefsData?.sound_enabled);

  const handleToggleCategory = (category, currentEnabled) => {
    updatePrefsMutation.mutate(
      {
        preferences: [{ category, is_enabled: !currentEnabled }],
      },
      {
        onSuccess: () => toast.success("Notification preferences updated."),
        onError: () => toast.error("Unable to update notification preferences."),
      }
    );
  };

  const handleToggleSound = () => {
    const next = !soundEnabled;
    updatePrefsMutation.mutate(
      { soundEnabled: next },
      {
        onSuccess: () =>
          toast.success(next ? "Notification sound enabled." : "Notification sound disabled."),
        onError: () => toast.error("Unable to update sound setting."),
      }
    );
  };

  const handleRestoreDefaults = () => {
    updatePrefsMutation.mutate(
      { restoreDefaults: true },
      {
        onSuccess: () => toast.success("Notification preferences restored to defaults."),
      }
    );
  };

  const handleReminderChange = (patch) => {
    updateRemindersMutation.mutate(patch, {
      onSuccess: () => toast.success("Reminder settings updated."),
      onError: () => toast.error("Unable to update reminder settings."),
    });
  };

  const handleTestSound = async () => {
    const ok = await playNotificationSound({ forceTest: true });
    if (!ok) {
      toast.info("Browser blocked audio playback. Click again or check your audio output.");
    }
  };

  return (
    <div className="space-y-5">
      {/* Sub-navigation */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 dark:border-border">
        {[
          { id: "categories", label: "Categories" },
          { id: "reminders", label: "Automated Reminders" },
          { id: "sound", label: "Sound & Audio" },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setSubTab(t.id)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
              subTab === t.id
                ? "bg-primary text-primary-foreground text-white"
                : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-muted"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Category Preferences */}
      {subTab === "categories" && (
        <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-foreground">
                In-App Notification Categories
              </h2>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Customize which activity alerts appear in your Notification Center and real-time toasts.
              </p>
            </div>
            <button
              type="button"
              onClick={handleRestoreDefaults}
              disabled={updatePrefsMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200 dark:hover:bg-muted"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span>Restore Defaults</span>
            </button>
          </div>

          <div className="mt-4 divide-y divide-slate-200 dark:divide-[#454139]">
            {prefsLoading ? (
              <p className="py-4 text-xs text-slate-500">Loading preferences...</p>
            ) : (
              preferences.map((pref) => {
                const meta = CATEGORY_META[pref.category] || { label: pref.category };
                const Icon = meta.icon || BellRing;
                return (
                  <div
                    key={pref.category}
                    className="flex items-center justify-between gap-4 py-3.5"
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-slate-600 dark:bg-[#3A3730] dark:text-slate-300">
                        <Icon className="h-4 w-4" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-semibold text-foreground">
                            {meta.label}
                          </span>
                          {pref.is_required && (
                            <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600 dark:bg-[#3A3730] dark:text-slate-300">
                              <Lock className="h-2.5 w-2.5" />
                              Required
                            </span>
                          )}
                        </div>
                        {pref.is_required && (
                          <p className="text-[11px] text-muted-foreground">
                            Account security notifications cannot be disabled.
                          </p>
                        )}
                      </div>
                    </div>

                    <button
                      type="button"
                      role="switch"
                      aria-checked={pref.is_enabled}
                      aria-label={`Toggle ${meta.label} notifications`}
                      disabled={pref.is_required || updatePrefsMutation.isPending}
                      onClick={() => handleToggleCategory(pref.category, pref.is_enabled)}
                      className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
                        pref.is_enabled ? "bg-primary text-primary-foreground" : "bg-slate-300 dark:bg-[#454139]"
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          pref.is_enabled ? "translate-x-6" : "translate-x-1"
                        }`}
                      />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* Automated Reminders */}
      {subTab === "reminders" && (
        <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-foreground">
                Automated Reminders
              </h2>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Configure lead times for upcoming scheduled posts, pending approvals, and campaign deadlines.
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleReminderChange({ restoreDefaults: true })}
              disabled={updateRemindersMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200 dark:hover:bg-muted"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span>Restore Defaults</span>
            </button>
          </div>

          {remindersLoading || !remindersData ? (
            <p className="py-4 text-xs text-slate-500">Loading reminder settings...</p>
          ) : (
            <div className="mt-4 divide-y divide-slate-200 dark:divide-[#454139]">
              {/* Scheduled Post Reminder */}
              <div className="flex flex-wrap items-center justify-between gap-4 py-3.5">
                <div>
                  <p className="text-xs font-semibold text-foreground">
                    Upcoming scheduled posts
                  </p>
                  <p className="text-[11px] text-muted-foreground">
                    Notify before a scheduled post publishes.
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <select
                    aria-label="Scheduled post reminder lead time"
                    value={remindersData.scheduled_post_minutes_before}
                    onChange={(e) =>
                      handleReminderChange({
                        scheduled_post_minutes_before: Number(e.target.value),
                      })
                    }
                    className="rounded-lg border border-border bg-muted/60 px-2.5 py-1.5 text-xs  dark:text-slate-100"
                  >
                    <option value={15}>15 minutes before</option>
                    <option value={30}>30 minutes before</option>
                    <option value={60}>1 hour before</option>
                  </select>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={remindersData.scheduled_post_enabled}
                    aria-label="Toggle scheduled post reminders"
                    onClick={() =>
                      handleReminderChange({
                        scheduled_post_enabled: !remindersData.scheduled_post_enabled,
                      })
                    }
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      remindersData.scheduled_post_enabled
                        ? "bg-primary text-primary-foreground"
                        : "bg-slate-300 dark:bg-[#454139]"
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        remindersData.scheduled_post_enabled ? "translate-x-6" : "translate-x-1"
                      }`}
                    />
                  </button>
                </div>
              </div>

              {/* Pending Approval Reminder */}
              <div className="flex flex-wrap items-center justify-between gap-4 py-3.5">
                <div>
                  <p className="text-xs font-semibold text-foreground">
                    Pending approvals
                  </p>
                  <p className="text-[11px] text-muted-foreground">
                    Remind reviewers if a post remains pending approval.
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <select
                    aria-label="Pending approval reminder delay"
                    value={remindersData.pending_approval_hours_after}
                    onChange={(e) =>
                      handleReminderChange({
                        pending_approval_hours_after: Number(e.target.value),
                      })
                    }
                    className="rounded-lg border border-border bg-muted/60 px-2.5 py-1.5 text-xs  dark:text-slate-100"
                  >
                    <option value={12}>After 12 hours</option>
                    <option value={24}>After 24 hours</option>
                    <option value={48}>After 48 hours</option>
                  </select>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={remindersData.pending_approval_enabled}
                    aria-label="Toggle pending approval reminders"
                    onClick={() =>
                      handleReminderChange({
                        pending_approval_enabled: !remindersData.pending_approval_enabled,
                      })
                    }
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      remindersData.pending_approval_enabled
                        ? "bg-primary text-primary-foreground"
                        : "bg-slate-300 dark:bg-[#454139]"
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        remindersData.pending_approval_enabled ? "translate-x-6" : "translate-x-1"
                      }`}
                    />
                  </button>
                </div>
              </div>

              {/* Campaign Deadline Reminder */}
              <div className="flex flex-wrap items-center justify-between gap-4 py-3.5">
                <div>
                  <p className="text-xs font-semibold text-foreground">
                    Campaign deadlines
                  </p>
                  <p className="text-[11px] text-muted-foreground">
                    Notify campaign members before a campaign end date.
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <select
                    aria-label="Campaign deadline reminder lead time"
                    value={remindersData.campaign_deadline_hours_before}
                    onChange={(e) =>
                      handleReminderChange({
                        campaign_deadline_hours_before: Number(e.target.value),
                      })
                    }
                    className="rounded-lg border border-border bg-muted/60 px-2.5 py-1.5 text-xs  dark:text-slate-100"
                  >
                    <option value={12}>12 hours before</option>
                    <option value={24}>24 hours before</option>
                    <option value={48}>48 hours before</option>
                  </select>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={remindersData.campaign_deadline_enabled}
                    aria-label="Toggle campaign deadline reminders"
                    onClick={() =>
                      handleReminderChange({
                        campaign_deadline_enabled: !remindersData.campaign_deadline_enabled,
                      })
                    }
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      remindersData.campaign_deadline_enabled
                        ? "bg-primary text-primary-foreground"
                        : "bg-slate-300 dark:bg-[#454139]"
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        remindersData.campaign_deadline_enabled ? "translate-x-6" : "translate-x-1"
                      }`}
                    />
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Sound Settings */}
      {subTab === "sound" && (
        <div className="rounded-xl border border-border bg-card text-card-foreground p-5 ">
          <h2 className="text-sm font-semibold text-foreground">
            Notification Sound
          </h2>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Optional Web Audio chime for newly received real-time notifications. Disabled by default.
          </p>

          <div className="mt-4 divide-y divide-slate-200 dark:divide-[#454139]">
            <div className="flex items-center justify-between gap-4 py-3.5">
              <div>
                <p className="text-xs font-semibold text-foreground">
                  Enable notification sound
                </p>
                <p className="text-[11px] text-muted-foreground">
                  Plays a subtle chime when a new live notification arrives.
                </p>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={soundEnabled}
                aria-label="Enable notification sound"
                disabled={updatePrefsMutation.isPending}
                onClick={handleToggleSound}
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                  soundEnabled ? "bg-primary text-primary-foreground" : "bg-slate-300 dark:bg-[#454139]"
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                    soundEnabled ? "translate-x-6" : "translate-x-1"
                  }`}
                />
              </button>
            </div>

            <div className="flex items-center justify-between gap-4 py-3.5">
              <div>
                <p className="text-xs font-semibold text-foreground">
                  Mute session audio
                </p>
                <p className="text-[11px] text-muted-foreground">
                  Temporarily silence notification sounds in this browser tab.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setMuted(!muted)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                  muted
                    ? "border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/30 dark:text-amber-300"
                    : "border-slate-200 text-slate-700 hover:bg-slate-50 dark:border-border dark:text-slate-200 dark:hover:bg-muted"
                }`}
              >
                {muted ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
                <span>{muted ? "Muted" : "Mute"}</span>
              </button>
            </div>

            <div className="flex items-center justify-between gap-4 pt-3.5">
              <div>
                <p className="text-xs font-semibold text-foreground">
                  Preview chime
                </p>
                <p className="text-[11px] text-muted-foreground">
                  Test how the notification chime sounds on your device.
                </p>
              </div>
              <button
                type="button"
                onClick={handleTestSound}
                className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-1.5 text-xs font-semibold text-primary-foreground hover:bg-primary-hover"
              >
                <Volume2 className="h-3.5 w-3.5" />
                <span>Test Sound</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
