// Tests for frontend/paper-watch.js: send once the page has new ink and
// has gone still, not while the pen moves, not twice for the same page.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createPaperWatcher, diffFraction, shouldNudge } from "../frontend/paper-watch.js";

const N = 1000;
const page = (ink = 0) => {
  const a = new Uint8Array(N).fill(230);
  for (let i = 0; i < ink; i++) a[i] = 40;
  return a;
};
const opts = { settleMs: 1000, minIntervalMs: 0, motionFraction: 0.01, changeFraction: 0.002 };

// Feed the same thumbnail every 250 ms from t0 to t1; return the sends.
function hold(w, sig, t0, t1) {
  const sends = [];
  for (let t = t0; t <= t1; t += 250) {
    const r = w.push(sig, t);
    if (r.send) sends.push({ t, stoppedAt: r.stoppedAt });
  }
  return sends;
}

test("diffFraction counts pixels past the noise floor", () => {
  assert.equal(diffFraction(page(0), page(0)), 0);
  assert.equal(diffFraction(page(0), page(10)), 0.01);
  const noisy = page(0).map((v, i) => v + (i % 2 ? 5 : -5));
  assert.equal(diffFraction(page(0), noisy), 0);
  assert.equal(diffFraction(page(0), new Uint8Array(3)), 1);
});

test("first still page is sent once settled, then not again", () => {
  const w = createPaperWatcher(opts);
  const sends = hold(w, page(0), 0, 5000);
  assert.equal(sends.length, 1);
  // First sample has no previous one, so stillness starts at 250.
  assert.deepEqual(sends[0], { t: 1250, stoppedAt: 250 });
});

test("new ink is sent after the hand goes still, not while it moves", () => {
  const w = createPaperWatcher(opts);
  hold(w, page(0), 0, 2000);
  // Hand moving: every sample differs a lot from the one before.
  for (let t = 2250; t <= 4000; t += 250) {
    assert.equal(w.push(page(t % 500 ? 50 : 100), t).send, false);
  }
  const sends = hold(w, page(5), 4250, 7000);
  assert.equal(sends.length, 1);
  // The 4250 sample still differs from the last hand frame.
  assert.equal(sends[0].stoppedAt, 4500);
  assert.equal(sends[0].t, 5500);
});

test("a tiny change below changeFraction is ignored", () => {
  const w = createPaperWatcher(opts);
  hold(w, page(0), 0, 2000);
  assert.equal(hold(w, page(1), 2250, 6000).length, 0);
});

test("minIntervalMs spaces out sends", () => {
  const w = createPaperWatcher({ ...opts, minIntervalMs: 5000 });
  assert.equal(hold(w, page(0), 0, 2000)[0].t, 1250);
  const sends = hold(w, page(10), 2250, 9000);
  assert.equal(sends[0].t, 6250);
});

test("markSent makes a lookAtPaper photo the baseline", () => {
  const w = createPaperWatcher(opts);
  hold(w, page(0), 0, 2000);
  w.push(page(60), 2250); // motion
  w.markSent(page(10), 2300);
  assert.equal(hold(w, page(10), 2500, 6000).length, 0);
});

test("shouldNudge waits for quiet and a cooldown", () => {
  const base = { enabled: true, now: 10000, tutorBusy: false, studentTalking: false };
  assert.equal(shouldNudge(base), true);
  assert.equal(shouldNudge({ ...base, enabled: false }), false);
  assert.equal(shouldNudge({ ...base, tutorBusy: true }), false);
  assert.equal(shouldNudge({ ...base, studentTalking: true }), false);
  assert.equal(shouldNudge({ ...base, lastNudgeAt: 5000 }), false);
  assert.equal(shouldNudge({ ...base, lastNudgeAt: 2000 }), true);
});
