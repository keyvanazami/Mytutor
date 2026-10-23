// Tests for frontend/latency-meter.js: speech and photo samples, turn
// boundaries, the sample cap, and the summary.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  createLatencyMeter,
  summarizeLatency,
  formatLatencySummary,
} from "../frontend/latency-meter.js";

test("speech latency is last voice to first audio of the next turn", () => {
  const m = createLatencyMeter();
  m.noteVoice(1000);
  m.noteVoice(1500);
  assert.deepEqual(m.noteModelAudio(2700, { provider: "gemini" }), [
    { kind: "speech", ms: 1200, provider: "gemini" },
  ]);
  // Later chunks of the same turn don't add samples.
  assert.deepEqual(m.noteModelAudio(2800), []);
});

test("audio still streaming from an open turn is not a reply", () => {
  const m = createLatencyMeter();
  m.noteModelAudio(0);
  m.noteVoice(100); // barge-in while the tutor talks
  assert.deepEqual(m.noteModelAudio(200), []);
  m.noteTurnEnd(); // interrupted
  assert.equal(m.noteModelAudio(900)[0].ms, 800);
});

test("photo latency is tool call to the next audio", () => {
  const m = createLatencyMeter();
  m.noteModelAudio(0); // "let me look"
  m.notePhotoRequest(500);
  m.noteTurnEnd();
  const out = m.noteModelAudio(2100);
  assert.deepEqual(out, [{ kind: "photo", ms: 1600 }]);
});

test("model speaking first (kickoff) records nothing", () => {
  const m = createLatencyMeter();
  assert.deepEqual(m.noteModelAudio(300), []);
});

test("samples are capped and can be seeded", () => {
  const m = createLatencyMeter({ maxSamples: 2, samples: [{ kind: "speech", ms: 1 }] });
  for (const t of [10, 20]) {
    m.noteTurnEnd();
    m.noteVoice(t);
    m.noteModelAudio(t + 5);
  }
  assert.deepEqual(m.samples.map((s) => s.ms), [5, 5]);
});

test("summary gives median and p90 per kind", () => {
  const samples = [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000].map((ms) => ({
    kind: "speech",
    ms,
  }));
  const s = summarizeLatency(samples);
  assert.deepEqual(s, { speech: { n: 10, median: 500, p90: 900 } });
  assert.equal(formatLatencySummary(s), "speech median 500 ms, p90 900 ms (n=10)");
  assert.equal(formatLatencySummary({}), "no samples yet");
});

test("writing latency is pen stop to the first audio of the next turn", () => {
  const m = createLatencyMeter();
  m.noteWritingNudge(1000);
  assert.deepEqual(m.noteModelAudio(3500), [{ kind: "writing", ms: 2500 }]);
  assert.deepEqual(m.noteModelAudio(3600), []);
  assert.equal(summarizeLatency(m.samples).writing.median, 2500);
});

test("writing nudge while the tutor talks waits for its next turn", () => {
  const m = createLatencyMeter();
  m.noteModelAudio(0);
  m.noteWritingNudge(100);
  assert.deepEqual(m.noteModelAudio(200), []);
  m.noteTurnEnd();
  assert.deepEqual(m.noteModelAudio(1100), [{ kind: "writing", ms: 1000 }]);
});
