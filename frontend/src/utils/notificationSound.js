let sharedAudioCtx = null;
let lastPlayedAt = 0;
const playedEventIds = new Set();

function getAudioContext() {
  if (typeof window === "undefined") return null;
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) return null;
  if (!sharedAudioCtx) {
    sharedAudioCtx = new AudioCtx();
  }
  return sharedAudioCtx;
}

export async function playNotificationSound({
  enabled = false,
  muted = false,
  forceTest = false,
  eventId = null,
} = {}) {
  if (!forceTest && (!enabled || muted)) {
    return false;
  }

  if (eventId) {
    if (playedEventIds.has(eventId)) return false;
    playedEventIds.add(eventId);
    if (playedEventIds.size > 500) {
      const first = playedEventIds.values().next().value;
      playedEventIds.delete(first);
    }
  }

  const nowMs = Date.now();
  if (!forceTest && nowMs - lastPlayedAt < 650) {
    return false;
  }
  lastPlayedAt = nowMs;

  try {
    const ctx = getAudioContext();
    if (!ctx) return false;
    if (ctx.state === "suspended") {
      await ctx.resume();
    }

    const start = ctx.currentTime;
    const osc1 = ctx.createOscillator();
    const gain1 = ctx.createGain();
    osc1.type = "sine";
    osc1.frequency.setValueAtTime(587.33, start); // D5
    osc1.frequency.exponentialRampToValueAtTime(880.0, start + 0.12); // A5
    gain1.gain.setValueAtTime(0.0001, start);
    gain1.gain.exponentialRampToValueAtTime(0.08, start + 0.02);
    gain1.gain.exponentialRampToValueAtTime(0.0001, start + 0.24);

    osc1.connect(gain1);
    gain1.connect(ctx.destination);
    osc1.start(start);
    osc1.stop(start + 0.25);
    return true;
  } catch {
    // Respect browser autoplay restrictions silently.
    return false;
  }
}
