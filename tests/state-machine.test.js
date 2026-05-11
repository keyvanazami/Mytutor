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
  // From IDLE, only CLICK_NEXT and CLICK_RAISE_HAND are legal (raise-hand
  // gives the user a follow-up / between-paragraph question opportunity).
  assert.equal(sm.send(EVENTS.TTS_PLAYBACK_COMPLETE), false);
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

test("legal transition IDLE -> LISTENING_QUESTION on CLICK_RAISE_HAND (follow-up flow)", () => {
  const calls = [];
  const sm = new StateMachine({
    effects: {
      stopTTS: () => calls.push("stopTTS"),
      sendActivityStart: () => calls.push("sendActivityStart"),
      startMic: () => calls.push("startMic"),
    },
  });
  // From IDLE the user raises hand to ask a question (between paragraphs
  // or as a follow-up after a prior answer).
  assert.equal(sm.send(EVENTS.CLICK_RAISE_HAND), true);
  assert.equal(sm.state, STATES.LISTENING_QUESTION);
  // Same effect ordering as SPEAKING→LISTENING: tear down (defensively),
  // signal turn start, then open mic.
  assert.deepEqual(calls, ["stopTTS", "sendActivityStart", "startMic"]);
});

test("follow-up loop: IDLE -> LISTENING -> ANSWERING -> IDLE -> LISTENING again", () => {
  const sm = new StateMachine();
  // First Q&A from IDLE.
  assert.equal(sm.send(EVENTS.CLICK_RAISE_HAND), true);
  assert.equal(sm.state, STATES.LISTENING_QUESTION);
  sm.send(EVENTS.USER_DONE_SPEAKING);
  sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
  assert.equal(sm.state, STATES.IDLE);
  // User asks a follow-up. The same path must be available.
  assert.equal(sm.send(EVENTS.CLICK_RAISE_HAND), true);
  assert.equal(sm.state, STATES.LISTENING_QUESTION);
  sm.send(EVENTS.USER_DONE_SPEAKING);
  sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
  assert.equal(sm.state, STATES.IDLE);
});

test("button-enablement flags are correct in every state", () => {
  const sm = new StateMachine();

  // IDLE: Next AND Raise hand (the latter for follow-ups / between-paragraph
  // questions). Done speaking stays disabled — that's only legal during
  // LISTENING_QUESTION.
  assert.equal(sm.canClickNext, true);
  assert.equal(sm.canRaiseHand, true);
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

test("legal transition SPEAKING -> IDLE on CLICK_PAUSE calls stopTTS and bumps generation", () => {
  const { effects, calls } = makeRecordingEffects();
  const sm = new StateMachine({ effects });
  sm.send(EVENTS.CLICK_NEXT);
  const genBefore = sm.generation;
  calls.length = 0;
  assert.equal(sm.send(EVENTS.CLICK_PAUSE), true);
  assert.equal(sm.state, STATES.IDLE);
  // stopTTS must run so any scheduled audio is cut.
  assert.ok(calls.some((c) => c.name === "stopTTS"), "stopTTS must be called on pause");
  // Generation must advance so any in-flight TTS_PLAYBACK_COMPLETE for
  // the audio we just cut becomes stale.
  assert.equal(sm.generation, genBefore + 1);
});

test("CLICK_PAUSE is rejected outside SPEAKING", () => {
  const sm = new StateMachine();
  // From IDLE — illegal.
  assert.equal(sm.send(EVENTS.CLICK_PAUSE), false);
  assert.equal(sm.state, STATES.IDLE);
  // Drive to LISTENING_QUESTION.
  sm.send(EVENTS.CLICK_RAISE_HAND);
  assert.equal(sm.state, STATES.LISTENING_QUESTION);
  assert.equal(sm.send(EVENTS.CLICK_PAUSE), false);
  assert.equal(sm.state, STATES.LISTENING_QUESTION);
  // Drive to ANSWERING_QUESTION.
  sm.send(EVENTS.USER_DONE_SPEAKING);
  assert.equal(sm.state, STATES.ANSWERING_QUESTION);
  assert.equal(sm.send(EVENTS.CLICK_PAUSE), false);
  assert.equal(sm.state, STATES.ANSWERING_QUESTION);
});

test("late TTS_PLAYBACK_COMPLETE after CLICK_PAUSE is rejected as stale", () => {
  const sm = new StateMachine();
  sm.send(EVENTS.CLICK_NEXT);
  const genAtSpeakingStart = sm.generation;
  sm.send(EVENTS.CLICK_PAUSE);
  // The TTS_PLAYBACK_COMPLETE callback would normally fire from a
  // BufferSource.onended after the (now-cut) audio drained. Its captured
  // generation is the pre-pause one, so the state machine must reject it.
  assert.equal(sm.state, STATES.IDLE);
  // Send the stale completion with the OLD generation.
  const result = sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, {
    generation: genAtSpeakingStart,
  });
  // The transition table does allow SPEAKING→IDLE on TTS_PLAYBACK_COMPLETE,
  // but we're already in IDLE so the entry would be rejected anyway. The
  // important property: the state stays IDLE.
  assert.equal(sm.state, STATES.IDLE);
  // result is false either way (no legal transition from IDLE).
  assert.equal(result, false);
});

test("canPause is only true in SPEAKING", () => {
  const sm = new StateMachine();
  assert.equal(sm.canPause, false); // IDLE
  sm.send(EVENTS.CLICK_NEXT);
  assert.equal(sm.canPause, true); // SPEAKING
  sm.send(EVENTS.CLICK_RAISE_HAND);
  assert.equal(sm.canPause, false); // LISTENING
  sm.send(EVENTS.USER_DONE_SPEAKING);
  assert.equal(sm.canPause, false); // ANSWERING
  sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
  assert.equal(sm.canPause, false); // back to IDLE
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
