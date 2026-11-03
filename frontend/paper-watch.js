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
// still talking. The tutor speaking starts the next response. A page that
// has not changed since the last photo is not sent again.
//
// Starting to talk again after a pause in the same response ("hang on...
// ok, can you look now?") sends the page again if it changed and the last
// photo is at least regapMs old. Without that the tutor answered "can you
// look now?" from the photo taken before the student wrote the step
// (capture 20261103T020941Z, turns 43-44), since a board-only tutor turn
// has no speech and so never started a new response.
//
// Pure and DOM-free so it can be unit tested; PaperCamera.signature()
// makes the thumbnails.

export const WATCH_DEFAULTS = {
  sampleMs: 200, // how often board.js checks who is talking
  pixelDelta: 16, // grey-level change that counts; below is sensor noise
  changeFraction: 0.0015, // share of pixels changed since the last sent photo = new ink
  regapMs: 4000, // talking again mid-response re-checks the page after this long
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
  let sentAt = -Infinity; // when the last photo went out (any route)
  let wasTalking = false; // student talking on the previous tick

  // Call a few times a second. signature() is only called when a photo
  // might go out. Returns { send, unchanged }; on send the caller takes a
  // full photo. `now` is a millisecond clock (performance.now()).
  function update({ studentTalking, tutorTalking, signature, now = Date.now() }) {
    const startedTalking = studentTalking && !wasTalking;
    wasTalking = studentTalking;
    if (tutorTalking && !studentTalking) {
      armed = true; // whatever the student says next is a new response
      return { send: false };
    }
    if (!studentTalking) return { send: false };
    // Talking again later in the same response: look once more.
    const recheck = !armed && startedTalking && now - sentAt >= o.regapMs;
    if (!armed && !recheck) return { send: false };
    armed = false;
    const sig = signature?.() ?? null;
    if (sig && sent && diffFraction(sig, sent, o.pixelDelta) <= o.changeFraction) {
      return { send: false, unchanged: true };
    }
    if (sig) sent = sig;
    sentAt = now;
    return { send: true };
  }

  // A photo went out some other way (lookAtPaper): use it as the baseline
  // so the same page isn't sent twice.
  function markSent(sig, now = Date.now()) {
    if (sig) sent = sig;
    sentAt = now;
  }

  // The page still looks like the last photo sent (stricter than the
  // send check), so a lookAtPaper photo can reuse that photo's reading
  // instead of starting the 3-10 s read over.
  function looksUnchanged(sig) {
    return !!(sig && sent && diffFraction(sig, sent, o.pixelDelta) <= o.changeFraction / 2);
  }

  function reset() {
    armed = true;
    sent = null;
    sentAt = -Infinity;
    wasTalking = false;
  }

  return { update, markSent, looksUnchanged, reset };
}
