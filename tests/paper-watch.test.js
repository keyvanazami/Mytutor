// Tests for frontend/paper-watch.js: one page per student response, sent
// as they start talking, never again until the tutor has spoken, and not
// at all if the page has not changed.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createResponseWatcher, diffFraction } from "../frontend/paper-watch.js";

const N = 1000;
const page = (ink = 0) => {
  const a = new Uint8Array(N).fill(230);
  for (let i = 0; i < ink; i++) a[i] = 40;
  return a;
};
const opts = { changeFraction: 0.002 };

// One watcher tick; sig is the page the camera would see.
const tick = (w, { student = false, tutor = false, sig = page(0) } = {}) =>
  w.update({ studentTalking: student, tutorTalking: tutor, signature: () => sig });

test("diffFraction counts pixels past the noise floor", () => {
  assert.equal(diffFraction(page(0), page(0)), 0);
  assert.equal(diffFraction(page(0), page(10)), 0.01);
  const noisy = page(0).map((v, i) => v + (i % 2 ? 5 : -5));
  assert.equal(diffFraction(page(0), noisy), 0);
  assert.equal(diffFraction(page(0), new Uint8Array(3)), 1);
});

test("nothing is sent while nobody talks, however much the page changes", () => {
  const w = createResponseWatcher(opts);
  for (let i = 0; i < 20; i++) assert.equal(tick(w, { sig: page(i * 10) }).send, false);
});

test("the first words of a response send the page once", () => {
  const w = createResponseWatcher(opts);
  assert.equal(tick(w, { student: true }).send, true);
  assert.equal(tick(w, { student: true, sig: page(50) }).send, false);
  // A pause and more words in the same response: still nothing.
  tick(w);
  assert.equal(tick(w, { student: true, sig: page(80) }).send, false);
});

test("the tutor speaking starts a new response", () => {
  const w = createResponseWatcher(opts);
  tick(w, { student: true });
  tick(w, { tutor: true });
  tick(w);
  assert.equal(tick(w, { student: true, sig: page(10) }).send, true);
});

test("an unchanged page is not sent again", () => {
  const w = createResponseWatcher(opts);
  tick(w, { student: true, sig: page(10) });
  tick(w, { tutor: true });
  const r = tick(w, { student: true, sig: page(11) }); // below changeFraction
  assert.equal(r.send, false);
  assert.equal(r.unchanged, true);
  // And that response is used up even though nothing went out.
  assert.equal(tick(w, { student: true, sig: page(60) }).send, false);
});

test("talking over the tutor counts as a new response", () => {
  const w = createResponseWatcher(opts);
  tick(w, { student: true });
  tick(w, { tutor: true });
  assert.equal(tick(w, { student: true, tutor: true, sig: page(10) }).send, true);
  // Still overlapping: no re-arm, no second photo.
  assert.equal(tick(w, { student: true, tutor: true, sig: page(40) }).send, false);
});

test("markSent makes a lookAtPaper photo the baseline", () => {
  const w = createResponseWatcher(opts);
  w.markSent(page(10));
  assert.equal(tick(w, { student: true, sig: page(10) }).send, false);
});

test("reset starts a fresh session", () => {
  const w = createResponseWatcher(opts);
  tick(w, { student: true });
  w.reset();
  assert.equal(tick(w, { student: true }).send, true);
});
