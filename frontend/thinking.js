// frontend/thinking.js
//
// Tracks whether the tutor is "thinking": the student finished talking
// (or a photo / tool round trip is in flight, or a lesson is building)
// and no tutor audio is playing yet. board.js feeds it events; the tracker
// reports changes through `onChange(thinking, reason)`, which board.js turns
// into the buzzing-brain indicator and a `tutor:thinking` DOM event that
// other features (e.g. a latency stopwatch) can listen to.
//
// Pure and DOM-free so it can be unit tested.

// If the model never answers (the mic picked up noise, a dropped frame),
// don't leave the brain buzzing forever.
export const AWAIT_TIMEOUT_MS = 20000;

export function createThinkingTracker({
  onChange = () => {},
  setTimer = setTimeout,
  clearTimer = clearTimeout,
  awaitTimeoutMs = AWAIT_TIMEOUT_MS,
} = {}) {
  let awaiting = false; // student turn ended, no reply audio yet
  let pendingTools = 0; // tool calls (lookAtPaper, searchSources) in flight
  let building = false; // lesson generation
  let speaking = false; // tutor audio queued or playing
  let timer = null;
  let last = false;
  let lastReason = null;

  function current() {
    if (building) return "building";
    if (speaking) return null;
    if (pendingTools > 0) return "tool";
    if (awaiting) return "reply";
    return null;
  }

  function emit() {
    const reason = current();
    const thinking = reason !== null;
    if (thinking === last && reason === lastReason) return;
    last = thinking;
    lastReason = reason;
    onChange(thinking, reason);
  }

  function clearAwait() {
    awaiting = false;
    if (timer !== null) clearTimer(timer);
    timer = null;
  }

  function startAwait() {
    clearAwait();
    awaiting = true;
    timer = setTimer(() => {
      timer = null;
      awaiting = false;
      emit();
    }, awaitTimeoutMs);
  }

  return {
    // Student finished a turn (speech ended, widget submitted, text sent).
    expectReply() {
      startAwait();
      emit();
    },
    // First chunk of tutor audio (or any chunk) was scheduled.
    audioStarted() {
      clearAwait();
      speaking = true;
      emit();
    },
    // All scheduled tutor audio finished or was cut.
    audioDrained() {
      speaking = false;
      emit();
    },
    // Model ended its turn, or the student barged in.
    turnEnded() {
      clearAwait();
      emit();
    },
    toolStarted() {
      pendingTools += 1;
      emit();
    },
    // The tool response is on its way back; the model still has to answer.
    toolFinished() {
      pendingTools = Math.max(0, pendingTools - 1);
      if (pendingTools === 0) startAwait();
      emit();
    },
    setBuilding(on) {
      building = Boolean(on);
      emit();
    },
    reset() {
      clearAwait();
      pendingTools = 0;
      speaking = false;
      emit();
    },
    get thinking() {
      return last;
    },
    get reason() {
      return lastReason;
    },
  };
}
