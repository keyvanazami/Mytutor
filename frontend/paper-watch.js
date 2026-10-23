// frontend/paper-watch.js
//
// "Done writing" detector for the overhead paper camera. Without it the
// tutor is blind until it calls lookAtPaper, which only happens after the
// student speaks, so every check costs speech + end-of-turn + one model
// turn to decide to look + a second model turn to read the photo. The
// watcher compares tiny greyscale thumbnails a few times a second and
// says "send" once the page has new ink and nothing has moved for
// settleMs (the hand lifted or paused). The board then pushes that photo
// to the model ahead of time, and can nudge it to comment.
//
// Pure and DOM-free so it can be unit tested; PaperCamera.signature()
// makes the thumbnails.

export const WATCH_DEFAULTS = {
  sampleMs: 250, // how often board.js takes a thumbnail
  pixelDelta: 16, // grey-level change that counts; below is sensor noise
  motionFraction: 0.004, // share of pixels changed since the last sample = still moving
  changeFraction: 0.0015, // share of pixels changed since the last sent photo = new ink
  settleMs: 1200, // stillness needed before sending
  minIntervalMs: 2500, // at most one photo per this long
  nudgeCooldownMs: 8000, // at most one "comment on it" nudge per this long
};

// Share (0..1) of pixels whose grey level moved by more than pixelDelta.
export function diffFraction(a, b, pixelDelta = WATCH_DEFAULTS.pixelDelta) {
  if (!a || !b || a.length !== b.length || !a.length) return 1;
  let n = 0;
  for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > pixelDelta) n++;
  return n / a.length;
}

export function createPaperWatcher(opts = {}) {
  const o = { ...WATCH_DEFAULTS, ...opts };
  let prev = null;
  let sent = null;
  let stillSince = null;
  let lastSentAt = -Infinity;

  // Feed one thumbnail. Returns { send, moving, stoppedAt }; on send the
  // caller takes a full photo and the thumbnail becomes the new baseline.
  // stoppedAt is when the page went still.
  function push(sig, now) {
    const motion = prev ? diffFraction(sig, prev, o.pixelDelta) : 1;
    prev = sig;
    if (motion > o.motionFraction) {
      stillSince = null;
      return { send: false, moving: true };
    }
    stillSince ??= now;
    if (now - stillSince < o.settleMs || now - lastSentAt < o.minIntervalMs) {
      return { send: false, moving: false };
    }
    if (sent && diffFraction(sig, sent, o.pixelDelta) <= o.changeFraction) {
      return { send: false, moving: false };
    }
    sent = sig;
    lastSentAt = now;
    return { send: true, moving: false, stoppedAt: stillSince };
  }

  // A photo went out some other way (lookAtPaper): use it as the baseline
  // so the same page isn't sent twice.
  function markSent(sig, now) {
    if (sig) sent = sig;
    lastSentAt = now;
  }

  function reset() {
    prev = sent = stillSince = null;
    lastSentAt = -Infinity;
  }

  return { push, markSent, reset };
}

// Whether to also ask the tutor to react to a freshly sent page. Never
// talk over anyone, and leave thinking time between nudges.
export function shouldNudge({
  enabled,
  now,
  lastNudgeAt = -Infinity,
  tutorBusy,
  studentTalking,
  cooldownMs = WATCH_DEFAULTS.nudgeCooldownMs,
}) {
  return !!enabled && !tutorBusy && !studentTalking && now - lastNudgeAt >= cooldownMs;
}
