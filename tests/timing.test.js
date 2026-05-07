// Timing / synchronization tests using node:test fake timers (mock.timers).
//
// We model TTS playback as a setTimeout-driven completion event, the same way
// the real frontend will: when audio playback starts, schedule a "playback
// complete" event for `duration` ms later. Tests verify that:
//  - state stays SPEAKING for the full duration
//  - state flips to IDLE only after the timer fires (Next becomes enabled
//    exactly at the right moment)
//  - raise-hand mid-playback cancels the scheduled completion within 50ms
//  - a stale TTS-complete arriving after raise-hand does NOT flip state to IDLE

import { test, mock } from "node:test";
import assert from "node:assert/strict";
import {
  StateMachine,
  STATES,
  EVENTS,
} from "../frontend/state-machine.js";

// Helper: wire a "fake TTS player" into the state machine. It schedules a
// completion timer when startTTS is called and cancels it when stopTTS is
// called. Generation tokens guard against stale completions.
function wireFakeTTS(sm, durationMs) {
  let pendingTimer = null;
  let stopCalls = 0;
  sm.effects.startTTS = ({ generation }) => {
    pendingTimer = setTimeout(() => {
      pendingTimer = null;
      sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, { generation });
    }, durationMs);
  };
  sm.effects.stopTTS = () => {
    stopCalls += 1;
    if (pendingTimer !== null) {
      clearTimeout(pendingTimer);
      pendingTimer = null;
    }
  };
  return {
    getStopCalls: () => stopCalls,
    hasPendingTimer: () => pendingTimer !== null,
  };
}

test("state stays SPEAKING for the full TTS duration, then flips to IDLE", () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  try {
    const sm = new StateMachine();
    const tts = wireFakeTTS(sm, 3000);

    sm.send(EVENTS.CLICK_NEXT);
    assert.equal(sm.state, STATES.SPEAKING);
    assert.equal(sm.canClickNext, false);

    mock.timers.tick(2999);
    assert.equal(sm.state, STATES.SPEAKING, "still SPEAKING at t=2999ms");
    assert.equal(sm.canClickNext, false, "Next still disabled at t=2999ms");

    mock.timers.tick(1);
    assert.equal(sm.state, STATES.IDLE, "IDLE exactly at t=3000ms");
    assert.equal(sm.canClickNext, true, "Next re-enabled exactly at t=3000ms");
    assert.equal(tts.hasPendingTimer(), false);
  } finally {
    mock.timers.reset();
  }
});

test("raise-hand at t=1s into 3s playback cancels TTS within 50ms (synchronous cancel)", () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  try {
    const sm = new StateMachine();
    const tts = wireFakeTTS(sm, 3000);

    sm.send(EVENTS.CLICK_NEXT);
    mock.timers.tick(1000);
    assert.equal(sm.state, STATES.SPEAKING);
    assert.equal(tts.getStopCalls(), 0);

    sm.send(EVENTS.CLICK_RAISE_HAND);
    // The cancel callback was called synchronously as part of the transition;
    // we don't need wall-clock to verify "within 50ms" — verifying the call
    // happened before .send() returned is strictly stronger.
    assert.equal(tts.getStopCalls(), 1, "stopTTS called exactly once");
    assert.equal(tts.hasPendingTimer(), false, "scheduled completion cancelled");
    assert.equal(sm.state, STATES.LISTENING_QUESTION);
  } finally {
    mock.timers.reset();
  }
});

test("stale TTS-complete arriving AFTER raise-hand does NOT flip back to IDLE", () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  try {
    const sm = new StateMachine();
    // Don't use the helper here — we want to deliberately let the timer fire
    // even after raise-hand, simulating a buggy or async player whose cancel
    // didn't take effect in time.
    let capturedGeneration = null;
    sm.effects.startTTS = ({ generation }) => {
      capturedGeneration = generation;
      // Note: no actual timer scheduled — we'll fire the event manually.
    };
    sm.effects.stopTTS = () => {
      // Intentionally a no-op: simulate a player that didn't honor the stop
      // request before its completion event fired.
    };

    sm.send(EVENTS.CLICK_NEXT);
    const oldGeneration = capturedGeneration;
    sm.send(EVENTS.CLICK_RAISE_HAND);
    assert.equal(sm.state, STATES.LISTENING_QUESTION);

    // Now simulate the stale TTS-complete event arriving with the OLD generation.
    const accepted = sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, {
      generation: oldGeneration,
    });
    assert.equal(accepted, false, "stale event must be rejected");
    assert.equal(
      sm.state,
      STATES.LISTENING_QUESTION,
      "state must NOT flip back to IDLE",
    );
  } finally {
    mock.timers.reset();
  }
});

test("Next button enable timing matches IDLE state exactly across full cycle", () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  try {
    const sm = new StateMachine();
    wireFakeTTS(sm, 1500);
    const samples = [];
    const sample = (label) =>
      samples.push({ label, state: sm.state, canNext: sm.canClickNext });

    sample("init");
    sm.send(EVENTS.CLICK_NEXT);
    sample("after-click-next");
    mock.timers.tick(1499);
    sample("just-before-tts-complete");
    mock.timers.tick(1);
    sample("at-tts-complete");

    assert.deepEqual(samples, [
      { label: "init", state: STATES.IDLE, canNext: true },
      { label: "after-click-next", state: STATES.SPEAKING, canNext: false },
      {
        label: "just-before-tts-complete",
        state: STATES.SPEAKING,
        canNext: false,
      },
      { label: "at-tts-complete", state: STATES.IDLE, canNext: true },
    ]);
  } finally {
    mock.timers.reset();
  }
});

test("mic stop precedes answer playback start (half-duplex on the answer side)", () => {
  // No timers needed; this is a strict ordering test on a single transition.
  const calls = [];
  const sm = new StateMachine({
    effects: {
      stopMic: () => calls.push("stopMic"),
      startAnswerPlayback: () => calls.push("startAnswerPlayback"),
      sendActivityEnd: () => calls.push("sendActivityEnd"),
      startMic: () => calls.push("startMic"),
      sendActivityStart: () => calls.push("sendActivityStart"),
      startTTS: () => calls.push("startTTS"),
      stopTTS: () => calls.push("stopTTS"),
    },
  });
  sm.send(EVENTS.CLICK_NEXT);
  sm.send(EVENTS.CLICK_RAISE_HAND);
  const before = calls.length;
  sm.send(EVENTS.USER_DONE_SPEAKING);
  const after = calls.slice(before);
  assert.deepEqual(after, ["stopMic", "sendActivityEnd", "startAnswerPlayback"]);
});

test("generation increments on every state-changing transition (no two events share a generation)", () => {
  const sm = new StateMachine();
  const seen = new Set([sm.generation]);
  sm.send(EVENTS.CLICK_NEXT);
  seen.add(sm.generation);
  sm.send(EVENTS.CLICK_RAISE_HAND);
  seen.add(sm.generation);
  sm.send(EVENTS.USER_DONE_SPEAKING);
  seen.add(sm.generation);
  // After ANSWER_PLAYBACK_COMPLETE we go back to IDLE; generation does not
  // need to bump (no async work outstanding) but uniqueness up to here is what
  // protects the SPEAKING/LISTENING race that the test above validated.
  assert.equal(seen.size, 4, "each turn used a unique generation token");
});
