// Tests for frontend/silence-gate.js: silence is held back, speech is
// forwarded with its pre-roll, and one streamEnd follows the hangover.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createSilenceGate } from "../frontend/silence-gate.js";

const opts = { threshold: 0.01, preRollChunks: 2, hangoverMs: 500 };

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
