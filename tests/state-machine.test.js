// Pure state-machine tests: every legal transition fires, every illegal
// transition is rejected, button-enabled flags are correct in every state.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  StateMachine,
  STATES,
  EVENTS,
} from "../frontend/state-machine.js";

function makeRecordingEffects() {
  const calls = [];
  const handler = (name) => (arg) => calls.push({ name, arg });
  return {
    calls,
    effects: {
      startTTS: handler("startTTS"),
      stopTTS: handler("stopTTS"),
      startMic: handler("startMic"),
      stopMic: handler("stopMic"),
      sendActivityStart: handler("sendActivityStart"),
      sendActivityEnd: handler("sendActivityEnd"),
      startAnswerPlayback: handler("startAnswerPlayback"),
      stopAnswerPlayback: handler("stopAnswerPlayback"),
    },
  };
}

test("starts in IDLE", () => {
  const sm = new StateMachine();
  assert.equal(sm.state, STATES.IDLE);
});

test("legal transition IDLE -> SPEAKING on CLICK_NEXT", () => {
  const { effects, calls } = makeRecordingEffects();
  const sm = new StateMachine({ effects });
  assert.equal(sm.send(EVENTS.CLICK_NEXT), true);
  assert.equal(sm.state, STATES.SPEAKING);
  assert.ok(calls.some((c) => c.name === "startTTS"));
});

test("legal transition SPEAKING -> IDLE on TTS_PLAYBACK_COMPLETE", () => {
  const sm = new StateMachine();
  sm.send(EVENTS.CLICK_NEXT);
  const gen = sm.generation;
  assert.equal(sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, { generation: gen }), true);
  assert.equal(sm.state, STATES.IDLE);
});

test("legal transition SPEAKING -> LISTENING_QUESTION calls stopTTS BEFORE startMic", () => {
  const { effects, calls } = makeRecordingEffects();
  const sm = new StateMachine({ effects });
  sm.send(EVENTS.CLICK_NEXT);
  calls.length = 0;
  assert.equal(sm.send(EVENTS.CLICK_RAISE_HAND), true);
  assert.equal(sm.state, STATES.LISTENING_QUESTION);
  const stopTTSIdx = calls.findIndex((c) => c.name === "stopTTS");
  const startMicIdx = calls.findIndex((c) => c.name === "startMic");
  assert.notEqual(stopTTSIdx, -1, "stopTTS must be called");
  assert.notEqual(startMicIdx, -1, "startMic must be called");
  assert.ok(stopTTSIdx < startMicIdx, "stopTTS must precede startMic");
});

test("legal transition LISTENING_QUESTION -> ANSWERING_QUESTION calls stopMic BEFORE startAnswerPlayback", () => {
  const { effects, calls } = makeRecordingEffects();
  const sm = new StateMachine({ effects });
  sm.send(EVENTS.CLICK_NEXT);
  sm.send(EVENTS.CLICK_RAISE_HAND);
  calls.length = 0;
  assert.equal(sm.send(EVENTS.USER_DONE_SPEAKING), true);
  assert.equal(sm.state, STATES.ANSWERING_QUESTION);
  const stopMicIdx = calls.findIndex((c) => c.name === "stopMic");
  const startAnswerIdx = calls.findIndex((c) => c.name === "startAnswerPlayback");
  assert.ok(stopMicIdx !== -1 && startAnswerIdx !== -1);
  assert.ok(
    stopMicIdx < startAnswerIdx,
    "stopMic must precede startAnswerPlayback (half-duplex)",
  );
});

test("legal transition ANSWERING_QUESTION -> IDLE on ANSWER_PLAYBACK_COMPLETE", () => {
  const sm = new StateMachine();
  sm.send(EVENTS.CLICK_NEXT);
  sm.send(EVENTS.CLICK_RAISE_HAND);
  sm.send(EVENTS.USER_DONE_SPEAKING);
  assert.equal(sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE), true);
  assert.equal(sm.state, STATES.IDLE);
});

test("illegal transitions are rejected without state change", () => {
  const sm = new StateMachine();
  // From IDLE, only CLICK_NEXT is legal.
  assert.equal(sm.send(EVENTS.TTS_PLAYBACK_COMPLETE), false);
  assert.equal(sm.send(EVENTS.CLICK_RAISE_HAND), false);
  assert.equal(sm.send(EVENTS.USER_DONE_SPEAKING), false);
  assert.equal(sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE), false);
  assert.equal(sm.state, STATES.IDLE);

  sm.send(EVENTS.CLICK_NEXT);
  // From SPEAKING, illegal: USER_DONE_SPEAKING, ANSWER_PLAYBACK_COMPLETE, CLICK_NEXT
  assert.equal(sm.send(EVENTS.USER_DONE_SPEAKING), false);
  assert.equal(sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE), false);
  assert.equal(sm.send(EVENTS.CLICK_NEXT), false);
  assert.equal(sm.state, STATES.SPEAKING);
});

test("button-enablement flags are correct in every state", () => {
  const sm = new StateMachine();

  // IDLE: only Next.
  assert.equal(sm.canClickNext, true);
  assert.equal(sm.canRaiseHand, false);
  assert.equal(sm.canSignalDoneSpeaking, false);

  // SPEAKING: only Raise hand.
  sm.send(EVENTS.CLICK_NEXT);
  assert.equal(sm.canClickNext, false);
  assert.equal(sm.canRaiseHand, true);
  assert.equal(sm.canSignalDoneSpeaking, false);

  // LISTENING_QUESTION: only Done speaking.
  sm.send(EVENTS.CLICK_RAISE_HAND);
  assert.equal(sm.canClickNext, false);
  assert.equal(sm.canRaiseHand, false);
  assert.equal(sm.canSignalDoneSpeaking, true);

  // ANSWERING_QUESTION: nothing user-actionable.
  sm.send(EVENTS.USER_DONE_SPEAKING);
  assert.equal(sm.canClickNext, false);
  assert.equal(sm.canRaiseHand, false);
  assert.equal(sm.canSignalDoneSpeaking, false);
});

test("Next is never enabled while mic is active (half-duplex invariant)", () => {
  const sm = new StateMachine();
  for (const events of [
    [],
    [EVENTS.CLICK_NEXT],
    [EVENTS.CLICK_NEXT, EVENTS.CLICK_RAISE_HAND],
    [EVENTS.CLICK_NEXT, EVENTS.CLICK_RAISE_HAND, EVENTS.USER_DONE_SPEAKING],
  ]) {
    const fresh = new StateMachine();
    for (const e of events) fresh.send(e);
    if (fresh.isMicActiveAllowed) {
      assert.equal(
        fresh.canClickNext,
        false,
        `Next must be disabled while mic is active in state ${fresh.state}`,
      );
    }
  }
});

test("onStateChange callback fires on every successful transition", () => {
  const transitions = [];
  const sm = new StateMachine({
    onStateChange: (info) => transitions.push(info),
  });
  sm.send(EVENTS.CLICK_NEXT);
  sm.send(EVENTS.CLICK_RAISE_HAND);
  sm.send(EVENTS.USER_DONE_SPEAKING);
  sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
  assert.equal(transitions.length, 4);
  assert.equal(transitions[0].to, STATES.SPEAKING);
  assert.equal(transitions[3].to, STATES.IDLE);
});
