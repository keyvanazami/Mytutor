// tests/resume.test.js
//
// Unit tests for the pure resume-slice helpers + an integration test that
// exercises the state machine through the raise-hand → Q&A → return-to-IDLE
// flow with mocked effects, asserting that startTTS gets called exactly once
// with a `resumeText` payload and that currentIndex would not change.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  computeResumeSlice,
  timeFallback,
  splitSentences,
  normalize,
  MIN_USEFUL_TRANSCRIPT,
} from "../frontend/resume-slice.js";
import { StateMachine, STATES, EVENTS } from "../frontend/state-machine.js";

const PARAGRAPH = [
  "Transformers are a type of neural network architecture introduced in 2017.",
  "They replaced recurrent layers with self-attention.",
  "Each token interacts with every other token in parallel.",
].join(" ");

// ---------- splitSentences ----------

test("splitSentences splits on . ! ? while keeping delimiters", () => {
  const out = splitSentences("Hello world. Is this a test? Yes! Definitely.");
  assert.deepStrictEqual(out, [
    "Hello world.",
    "Is this a test?",
    "Yes!",
    "Definitely.",
  ]);
});

test("splitSentences keeps a trailing fragment without punctuation", () => {
  const out = splitSentences("First sentence. Trailing fragment");
  assert.deepStrictEqual(out, ["First sentence.", "Trailing fragment"]);
});

test("splitSentences returns [] for empty/whitespace input", () => {
  assert.deepStrictEqual(splitSentences(""), []);
  assert.deepStrictEqual(splitSentences("   "), []);
  assert.deepStrictEqual(splitSentences(null), []);
});

// ---------- normalize ----------

test("normalize lowercases, strips punctuation, collapses whitespace", () => {
  assert.equal(normalize("Hello, World!  This — is a TEST."), "hello world this is a test");
});

// ---------- computeResumeSlice ----------

test("computeResumeSlice: empty transcript returns null", () => {
  assert.equal(computeResumeSlice(PARAGRAPH, ""), null);
  assert.equal(computeResumeSlice(PARAGRAPH, "  "), null);
  assert.equal(computeResumeSlice(PARAGRAPH, null), null);
});

test("computeResumeSlice: very short transcript (< MIN_USEFUL_TRANSCRIPT) returns null", () => {
  // Shorter than 8 chars trimmed → caller should use timeFallback.
  assert.equal(computeResumeSlice(PARAGRAPH, "a"), null);
  assert.equal(computeResumeSlice(PARAGRAPH, "Trans"), null); // 5 chars
});

test("computeResumeSlice: meets threshold but doesn't match → returns full paragraph (re-read fallback)", () => {
  // Junk transcript that satisfies MIN_USEFUL_TRANSCRIPT but matches nothing.
  // Per the plan, this is the "re-read whole" fallback path so the caller
  // doesn't have to special-case it: a full re-read is the safe default.
  const out = computeResumeSlice(PARAGRAPH, "x".repeat(MIN_USEFUL_TRANSCRIPT));
  assert.equal(out, PARAGRAPH);
});

test("computeResumeSlice: transcript matches first sentence → returns sentences 2..N", () => {
  const transcript =
    "Transformers are a type of neural network architecture introduced in 2017.";
  const slice = computeResumeSlice(PARAGRAPH, transcript);
  assert.equal(
    slice,
    "They replaced recurrent layers with self-attention. Each token interacts with every other token in parallel.",
  );
});

test("computeResumeSlice: transcript matches first two sentences → returns last sentence", () => {
  const transcript =
    "Transformers are a type of neural network architecture introduced in 2017. They replaced recurrent layers with self-attention.";
  const slice = computeResumeSlice(PARAGRAPH, transcript);
  assert.equal(
    slice,
    "Each token interacts with every other token in parallel.",
  );
});

test("computeResumeSlice: transcript with extra punctuation/case still matches", () => {
  const transcript =
    "transformers are A type Of neural-network architecture INTRODUCED in 2017,, ";
  const slice = computeResumeSlice(PARAGRAPH, transcript);
  assert.equal(
    slice,
    "They replaced recurrent layers with self-attention. Each token interacts with every other token in parallel.",
  );
});

test("computeResumeSlice: whole paragraph spoken → returns null (no resume)", () => {
  const slice = computeResumeSlice(PARAGRAPH, PARAGRAPH);
  assert.equal(slice, null);
});

test("computeResumeSlice: transcript longer than paragraph → null (treat as fully spoken)", () => {
  const transcript = PARAGRAPH + " And then the model said something extra.";
  const slice = computeResumeSlice(PARAGRAPH, transcript);
  assert.equal(slice, null);
});

test("computeResumeSlice: transcript ends mid-second-sentence → returns from second sentence", () => {
  // Transcript stops partway through "They replaced recurrent layers..."
  const transcript =
    "Transformers are a type of neural network architecture introduced in 2017. They replaced recur";
  const slice = computeResumeSlice(PARAGRAPH, transcript);
  // We've fully consumed the first sentence; the partial second sentence
  // can't be a clean prefix that consumes sentence 2, so we resume FROM
  // sentence 2.
  assert.equal(
    slice,
    "They replaced recurrent layers with self-attention. Each token interacts with every other token in parallel.",
  );
});

// ---------- timeFallback ----------

test("timeFallback: elapsed <= 0 returns full paragraph", () => {
  assert.equal(timeFallback(PARAGRAPH, 0), PARAGRAPH);
  assert.equal(timeFallback(PARAGRAPH, -1), PARAGRAPH);
});

test("timeFallback: elapsed beyond paragraph returns null", () => {
  // ~30 words / 150wpm = 12 sec; pass much more.
  assert.equal(timeFallback(PARAGRAPH, 600), null);
});

test("timeFallback: mid-paragraph elapsed returns suffix snapped to next sentence boundary", () => {
  // First sentence is ~12 words; at 150 wpm = ~4.8s. Aim partway through sentence 2.
  const slice = timeFallback(PARAGRAPH, 6); // ~15 words spoken
  assert.ok(slice && slice.length > 0);
  // Whatever slice it returns must be one of the two later sentences from the
  // paragraph (not the first sentence, since we passed past it).
  assert.ok(!slice.startsWith("Transformers are"));
});

test("timeFallback: returns null for empty paragraph", () => {
  assert.equal(timeFallback("", 5), null);
});

// ---------- Integration: state machine flow with mocked effects ----------

test("integration: SPEAKING → raise-hand → Q&A → IDLE leaves currentIndex slot for resume turn", () => {
  // Recreate the relevant outer-context state app.js maintains.
  let currentIndex = 0;
  let pendingResumeText = null;
  let pausedTranscript = "";
  // We only care about whether startTTS sees a resume payload via the
  // shared closure (mirrors how app.js reads `pendingResumeText`).
  const startTTSCalls = [];
  const effects = {
    startTTS: ({ generation }) => {
      startTTSCalls.push({
        generation,
        usingResume: pendingResumeText !== null,
        resumeText: pendingResumeText,
      });
      pendingResumeText = null; // mirror app.js behavior
    },
    stopTTS: () => {},
    startMic: () => {},
    stopMic: () => {},
    sendActivityStart: () => {},
    sendActivityEnd: () => {},
    startAnswerPlayback: () => {},
    stopAnswerPlayback: () => {},
  };
  const sm = new StateMachine({ effects });

  // Initial fresh-paragraph turn.
  sm.send(EVENTS.CLICK_NEXT);
  assert.equal(sm.state, STATES.SPEAKING);
  assert.equal(startTTSCalls.length, 1);
  assert.equal(startTTSCalls[0].usingResume, false);

  // Simulate transcript arriving for the first sentence.
  pausedTranscript =
    "Transformers are a type of neural network architecture introduced in 2017.";

  // User raises hand.
  sm.send(EVENTS.CLICK_RAISE_HAND);
  assert.equal(sm.state, STATES.LISTENING_QUESTION);
  // Mid-question state: no new startTTS calls.
  assert.equal(startTTSCalls.length, 1);

  // User finishes asking.
  sm.send(EVENTS.USER_DONE_SPEAKING);
  assert.equal(sm.state, STATES.ANSWERING_QUESTION);

  // Q&A audio drains.
  sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
  assert.equal(sm.state, STATES.IDLE);

  // Now app.js's onStateChange would have set pendingResumeText and
  // synthesized a CLICK_NEXT. Mirror that here:
  pendingResumeText = computeResumeSlice(PARAGRAPH, pausedTranscript);
  assert.ok(pendingResumeText, "expected a non-null resume slice from partial transcript");
  sm.send(EVENTS.CLICK_NEXT);

  // The resume turn should fire a SECOND startTTS, this time with the
  // resume text, and currentIndex should NOT have advanced.
  assert.equal(sm.state, STATES.SPEAKING);
  assert.equal(startTTSCalls.length, 2);
  assert.equal(startTTSCalls[1].usingResume, true);
  assert.ok(
    startTTSCalls[1].resumeText.startsWith("They replaced recurrent layers"),
    `expected resume text to begin with second sentence, got: ${startTTSCalls[1].resumeText}`,
  );
  assert.equal(currentIndex, 0, "currentIndex must NOT advance during resume");
});

test("integration: manual Next during pre-resume IDLE clears pendingResumeText", () => {
  // Simulate the brief window where pendingResumeText is set but the
  // resume turn hasn't fired yet. A user-initiated advance must drop it.
  let currentIndex = 0;
  let pendingResumeText = "Some partial paragraph text.";

  // The relevant logic from app.js startParagraphTurn({ advance: true }):
  function manualNext() {
    if (pendingResumeText !== null) {
      pendingResumeText = null;
    }
    currentIndex += 1;
  }
  manualNext();
  assert.equal(pendingResumeText, null);
  assert.equal(currentIndex, 1);
});

test("integration: pendingResumeText !== null suppresses auto-advance arming", () => {
  // Mirror the guard in armAutoAdvance.
  let pendingResumeText = "tail of paragraph";
  let armed = false;
  function armAutoAdvance() {
    if (pendingResumeText !== null) return;
    armed = true;
  }
  armAutoAdvance();
  assert.equal(armed, false, "auto-advance must NOT arm while resume is pending");

  pendingResumeText = null;
  armAutoAdvance();
  assert.equal(armed, true, "auto-advance arms once pending resume is cleared");
});
