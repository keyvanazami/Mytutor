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
// The camera's auto exposure brightens or darkens the whole picture from
// frame to frame, which made an untouched page look "changed" (so it was
// sent again each response); the overall shift is taken out first, so
// only local change such as new ink counts.
export function diffFraction(a, b, pixelDelta = WATCH_DEFAULTS.pixelDelta) {
  if (!a || !b || a.length !== b.length || !a.length) return 1;
  let sum = 0;
  for (let i = 0; i < a.length; i++) sum += b[i] - a[i];
  const shift = Math.round(sum / a.length);
  let n = 0;
  for (let i = 0; i < a.length; i++) if (Math.abs(b[i] - a[i] - shift) > pixelDelta) n++;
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

// ---------- Older frames to send with the latest ----------
//
// The board keeps a low-frame-rate live view of the page (the "Your
// page" pane). When the student starts talking, the newest photo goes
// to the tutor as above. Asking for more than one frame (?pageFrames=N
// or the Debug menu) also sends up to N-1 older frames from the live
// view, so the tutor can see what was written since it last looked
// (e.g. a line the hand now covers). Each extra frame costs about as
// many tokens as the photo itself; only the newest is read sharply.
//
// A frame is kept only when the page changed since the last kept one and
// at least minGapMs passed, so N frames span real writing, not the same
// page N times.

export const RECENT_DEFAULTS = {
  keep: 0, // older frames wanted (pageFrames - 1); 0 keeps nothing
  minGapMs: 2000,
  maxAgeMs: 30000, // older than this is no longer "what was just written"
  pixelDelta: WATCH_DEFAULTS.pixelDelta,
  changeFraction: WATCH_DEFAULTS.changeFraction,
};

export function createRecentFrames(opts = {}) {
  const o = { ...RECENT_DEFAULTS, ...opts };
  let frames = []; // { at, sig, data }, oldest first

  // Worth grabbing a frame now? (Lets the caller skip the straightening.)
  function due(now) {
    if (o.keep <= 0) return false;
    const last = frames[frames.length - 1];
    return !last || now - last.at >= o.minGapMs;
  }

  // Offer a frame; make() is only called when it will be kept. Returns
  // whether it was kept.
  function offer({ sig, now, make }) {
    if (!due(now)) return false;
    const last = frames[frames.length - 1];
    if (last && sig && last.sig && diffFraction(sig, last.sig, o.pixelDelta) <= o.changeFraction) return false;
    const data = make();
    if (!data) return false;
    frames.push({ at: now, sig, data });
    if (frames.length > o.keep) frames = frames.slice(-o.keep);
    return true;
  }

  // Older frames to send with a photo whose thumbnail is `latestSig`:
  // newer than `since` (the last photo the tutor got), not too old, and
  // visibly different from the photo itself. Oldest first.
  function take({ since = -Infinity, now, latestSig = null }) {
    return frames
      .filter((f) => f.at > since && now - f.at <= o.maxAgeMs)
      .filter((f) => !(latestSig && f.sig && diffFraction(f.sig, latestSig, o.pixelDelta) <= o.changeFraction))
      .slice(-o.keep)
      .map((f) => f.data);
  }

  function setKeep(n) {
    o.keep = Math.max(0, Math.floor(n) || 0);
    frames = o.keep ? frames.slice(-o.keep) : [];
  }

  function reset() {
    frames = [];
  }

  return {
    due,
    offer,
    take,
    setKeep,
    reset,
    get keep() {
      return o.keep;
    },
  };
}
