// Tests for frontend/silence-gate.js: silence is held back, speech is
// forwarded with its pre-roll, and one streamEnd follows the hangover.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createSilenceGate } from "../frontend/silence-gate.js";

// Single-chunk onset and a fixed bar for the basic timing tests; the
// noise tests below use the defaults.
const opts = { threshold: 0.01, preRollChunks: 2, hangoverMs: 500, minVoicedChunks: 1, maxThreshold: 0.01 };

test("silence alone sends nothing and never ends a stream", () => {
  const g = createSilenceGate(opts);
  for (let t = 0; t < 10_000; t += 100) {
    const r = g.push(`s${t}`, 0.001, t);
    assert.deepEqual(r, { send: [], streamEnd: false });
  }
});

test("speech onset flushes the pre-roll first", () => {
  const g = createSilenceGate(opts);
  g.push("a", 0, 0);
  g.push("b", 0, 100);
  g.push("c", 0, 200);
  assert.deepEqual(g.push("v", 0.2, 300).send, ["b", "c", "v"]);
  assert.deepEqual(g.push("w", 0.2, 400).send, ["w"]);
});

test("hangover keeps quiet chunks flowing, then one streamEnd", () => {
  const g = createSilenceGate(opts);
  g.push("v", 0.2, 0);
  assert.deepEqual(g.push("q1", 0, 300).send, ["q1"]);
  assert.deepEqual(g.push("q2", 0, 500).send, ["q2"]);
  assert.deepEqual(g.push("q3", 0, 600), { send: [], streamEnd: true });
  assert.deepEqual(g.push("q4", 0, 700), { send: [], streamEnd: false });
  assert.equal(g.isOpen, false);
});

test("reset closes the gate and drops buffered pre-roll", () => {
  const g = createSilenceGate(opts);
  g.push("a", 0, 0);
  g.push("v", 0.2, 100);
  g.reset();
  assert.equal(g.isOpen, false);
  assert.deepEqual(g.push("x", 0.2, 200).send, ["x"]);
});

test("a lone loud chunk (pencil drop, cough) does not open the gate", () => {
  const g = createSilenceGate({ hangoverMs: 500 });
  g.push("a", 0.001, 0);
  assert.deepEqual(g.push("bang", 0.3, 170), { send: [], streamEnd: false });
  for (let t = 340; t < 2000; t += 170) {
    assert.deepEqual(g.push(`s${t}`, 0.001, t), { send: [], streamEnd: false });
  }
  assert.equal(g.isOpen, false);
});

test("two voiced chunks in three open it and keep the onset", () => {
  const g = createSilenceGate({ hangoverMs: 500 });
  g.push("a", 0.001, 0);
  assert.deepEqual(g.push("v1", 0.05, 170).send, []);
  g.push("gap", 0.002, 340);
  assert.deepEqual(g.push("v2", 0.05, 510).send, ["a", "v1", "gap", "v2"]);
  assert.equal(g.isOpen, true);
});

test("steady room noise raises the bar, but never past the cap", () => {
  const g = createSilenceGate({ hangoverMs: 500 });
  // A fan at RMS 0.008: under the 0.01 minimum, so it trains the floor.
  for (let t = 0; t < 20_000; t += 170) g.push("fan", 0.008, t);
  assert.ok(g.threshold > 0.018 && g.threshold <= 0.03, `bar ${g.threshold}`);
  // Noise just over the old fixed bar no longer opens the gate...
  g.push("tv", 0.015, 20_000);
  assert.deepEqual(g.push("tv", 0.015, 20_170).send, []);
  // ...but a quiet child at 0.035 still does.
  g.push("kid", 0.035, 20_340);
  assert.ok(g.push("kid", 0.035, 20_510).send.length > 0);
});

test("a loud steady room is capped so quiet speech still gets through", () => {
  const g = createSilenceGate({ hangoverMs: 500 });
  for (let t = 0; t < 20_000; t += 170) g.push("noise", 0.009, t);
  for (let t = 0; t < 20_000; t += 170) g.push("noise", 0.02, 20_000 + t);
  assert.ok(g.threshold <= 0.03);
});

test("echo guard drops the tutor's voice and its tail, then lets the student in", async () => {
  const { createEchoGuard } = await import("../frontend/silence-gate.js");
  const e = createEchoGuard();
  assert.equal(e.isEcho(0.05, 0.1, 0), true); // tutor speaking
  assert.equal(e.isEcho(0.05, 0, 170), true); // gap between words / reverb
  assert.equal(e.isEcho(0.025, 0, 340), true); // tail still echoing
  assert.equal(e.isEcho(0.2, 0.1, 510), false); // student talks over it
  assert.equal(e.isEcho(0.02, 0, 1500), false); // a second after: free
});

test("echo guard is idle with no playback", async () => {
  const { createEchoGuard } = await import("../frontend/silence-gate.js");
  const e = createEchoGuard();
  for (let t = 0; t < 2000; t += 170) assert.equal(e.isEcho(0.02, 0, t), false);
});
