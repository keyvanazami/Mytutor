// frontend/paper-watch.js
//
// Sends the page to the tutor once per student response. Without it the
// tutor is blind until it calls lookAtPaper, which costs a second model
// turn. Watching the pen instead (send whenever the page went still) sent
// a photo after every line of writing, most of which nobody asked about.
//
// Here a "response" is the student talking after the tutor last spoke.
// The first moment the mic gate opens in a response, the board snaps the
// page and pushes it, so the 1-4 s page reading runs while the student is
// still talking. Further pauses and restarts in the same response send
// nothing; the tutor speaking starts the next response. A page that has
// not changed since the last photo is not sent again.
//
// Pure and DOM-free so it can be unit tested; PaperCamera.signature()
// makes the thumbnails.

export const WATCH_DEFAULTS = {
  sampleMs: 200, // how often board.js checks who is talking
  pixelDelta: 16, // grey-level change that counts; below is sensor noise
  changeFraction: 0.0015, // share of pixels changed since the last sent photo = new ink
};

// Share (0..1) of pixels whose grey level moved by more than pixelDelta.
export function diffFraction(a, b, pixelDelta = WATCH_DEFAULTS.pixelDelta) {
  if (!a || !b || a.length !== b.length || !a.length) return 1;
  let n = 0;
  for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > pixelDelta) n++;
  return n / a.length;
}

export function createResponseWatcher(opts = {}) {
  const o = { ...WATCH_DEFAULTS, ...opts };
  let armed = true; // no photo yet for the current response
  let sent = null;

  // Call a few times a second. signature() is only called when a photo
  // might go out. Returns { send, unchanged }; on send the caller takes a
  // full photo.
  function update({ studentTalking, tutorTalking, signature }) {
    if (tutorTalking && !studentTalking) {
      armed = true; // whatever the student says next is a new response
      return { send: false };
    }
    if (!studentTalking || !armed) return { send: false };
    armed = false;
    const sig = signature?.() ?? null;
    if (sig && sent && diffFraction(sig, sent, o.pixelDelta) <= o.changeFraction) {
      return { send: false, unchanged: true };
    }
    if (sig) sent = sig;
    return { send: true };
  }

  // A photo went out some other way (lookAtPaper): use it as the baseline
  // so the same page isn't sent twice.
  function markSent(sig) {
    if (sig) sent = sig;
  }

  function reset() {
    armed = true;
    sent = null;
  }

  return { update, markSent, reset };
}
