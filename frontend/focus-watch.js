// frontend/focus-watch.js
//
// Notices when the student leaves the tutor window (another app, another
// tab, Chrome minimised) and comes back. The browser only says whether
// this page is visible and focused, never what else is on screen, and
// only for the device the page runs on.
//
// board.js polls update(away, now) about once a second and forwards what
// it returns: "away" once the student has been gone noticeMs (the tutor
// gets a quiet note), "back" when they return after at least minAwayMs
// (logged for the parent report; the tutor welcomes them back if "away"
// was sent). Shorter blips, like a glance at a notification, are ignored.
//
// Pure and DOM-free so it can be unit tested.

export const FOCUS_DEFAULTS = {
  pollMs: 1000,
  minAwayMs: 5000, // shorter absences are not counted
  noticeMs: 20000, // tell the tutor after this long
};

export function createFocusWatch(opts = {}) {
  const o = { ...FOCUS_DEFAULTS, ...opts };
  let awaySince = null;
  let noticed = false;

  // Returns null, { type: "away", awaySec } or { type: "back", awaySec, noticed }.
  function update(away, now) {
    if (away) {
      awaySince ??= now;
      if (!noticed && now - awaySince >= o.noticeMs) {
        noticed = true;
        return { type: "away", awaySec: Math.round((now - awaySince) / 1000) };
      }
      return null;
    }
    if (awaySince === null) return null;
    const ms = now - awaySince;
    const wasNoticed = noticed;
    awaySince = null;
    noticed = false;
    if (ms < o.minAwayMs) return null;
    return { type: "back", awaySec: Math.round(ms / 1000), noticed: wasNoticed };
  }

  function reset() {
    awaySince = null;
    noticed = false;
  }

  return { update, reset, get isAway() { return awaySince !== null; } };
}
