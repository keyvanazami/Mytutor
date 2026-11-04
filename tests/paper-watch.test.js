// Tests for frontend/paper-watch.js: one page per student response, sent
// as they start talking, never again until the tutor has spoken, and not
// at all if the page has not changed.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createRecentFrames, createResponseWatcher, diffFraction } from "../frontend/paper-watch.js";

const N = 1000;
const page = (ink = 0) => {
  const a = new Uint8Array(N).fill(230);
  for (let i = 0; i < ink; i++) a[i] = 40;
  return a;
};
const opts = { changeFraction: 0.002 };

// One watcher tick; sig is the page the camera would see.
const tick = (w, { student = false, tutor = false, sig = page(0), now } = {}) =>
  w.update({ studentTalking: student, tutorTalking: tutor, signature: () => sig, ...(now != null ? { now } : {}) });

test("diffFraction counts pixels past the noise floor", () => {
  assert.equal(diffFraction(page(0), page(0)), 0);
  assert.equal(diffFraction(page(0), page(10)), 0.01);
  const noisy = page(0).map((v, i) => v + (i % 2 ? 5 : -5));
  assert.equal(diffFraction(page(0), noisy), 0);
  assert.equal(diffFraction(page(0), new Uint8Array(3)), 1);
});

test("diffFraction ignores the camera brightening or darkening the whole page", () => {
  // Auto exposure: every pixel 25 grey levels darker, page untouched.
  const darker = page(0).map((v) => v - 25);
  assert.equal(diffFraction(page(0), darker), 0);
  // New ink still counts on a darker frame.
  const inked = page(10).map((v) => v - 25);
  assert.ok(diffFraction(page(0), inked) >= 0.01);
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

test("talking again later in the same response re-sends a changed page", () => {
  // "Hang on... ok, can you look now?" after writing, with only a board
  // call (no speech) from the tutor in between.
  const w = createResponseWatcher(opts);
  assert.equal(tick(w, { student: true, now: 0 }).send, true);
  tick(w, { now: 1000 });
  // Too soon after the last photo: nothing.
  assert.equal(tick(w, { student: true, sig: page(50), now: 2000 }).send, false);
  tick(w, { now: 3000 });
  assert.equal(tick(w, { student: true, sig: page(50), now: 6500 }).send, true);
  // Still the same utterance: no more photos.
  assert.equal(tick(w, { student: true, sig: page(90), now: 12000 }).send, false);
});

test("talking again with an unchanged page sends nothing", () => {
  const w = createResponseWatcher(opts);
  tick(w, { student: true, sig: page(10), now: 0 });
  tick(w, { now: 1000 });
  const r = tick(w, { student: true, sig: page(10), now: 9000 });
  assert.equal(r.send, false);
  assert.equal(r.unchanged, true);
});

test("a lookAtPaper photo counts as recent", () => {
  const w = createResponseWatcher(opts);
  tick(w, { student: true, now: 0 });
  tick(w, { now: 1000 });
  w.markSent(page(30), 8000);
  assert.equal(tick(w, { student: true, sig: page(60), now: 9000 }).send, false);
});

test("looksUnchanged lets lookAtPaper reuse the pushed photo's reading", () => {
  const w = createResponseWatcher(opts);
  assert.equal(w.looksUnchanged(page(10)), false); // nothing sent yet
  tick(w, { student: true, sig: page(10) });
  assert.equal(w.looksUnchanged(page(10)), true);
  assert.equal(w.looksUnchanged(page(11)), true); // noise-level change
  assert.equal(w.looksUnchanged(page(13)), false); // stricter than the send check
  assert.equal(w.looksUnchanged(null), false);
});

// ---------- createRecentFrames ----------

test("one frame (the default) keeps no older frames", () => {
  const r = createRecentFrames({ ...opts });
  assert.equal(r.due(0), false);
  assert.equal(r.offer({ sig: page(10), now: 0, make: () => "a" }), false);
  assert.deepEqual(r.take({ now: 100 }), []);
});

test("older frames are kept only when the page changed and time passed", () => {
  const r = createRecentFrames({ ...opts, keep: 2, minGapMs: 1000 });
  const offer = (ink, now) => r.offer({ sig: page(ink), now, make: () => `f${ink}@${now}` });
  assert.equal(offer(10, 0), true);
  assert.equal(offer(30, 500), false); // too soon
  assert.equal(offer(10, 1500), false); // same page
  assert.equal(offer(30, 2000), true);
  assert.equal(offer(60, 3000), true);
  // Only the newest `keep` survive, oldest first.
  assert.deepEqual(r.take({ now: 3500 }), ["f30@2000", "f60@3000"]);
});

test("take skips frames the tutor already saw, stale ones, and copies of the photo", () => {
  const r = createRecentFrames({ ...opts, keep: 3, minGapMs: 0, maxAgeMs: 10000 });
  r.offer({ sig: page(10), now: 0, make: () => "old" });
  r.offer({ sig: page(30), now: 8000, make: () => "mid" });
  r.offer({ sig: page(60), now: 9000, make: () => "same" });
  // Photo at 11000 shows page(60): "same" adds nothing, "old" is stale.
  assert.deepEqual(r.take({ now: 11000, latestSig: page(60) }), ["mid"]);
  // Tutor last looked at 8500: "mid" was before that.
  assert.deepEqual(r.take({ since: 8500, now: 11000, latestSig: page(90) }), ["same"]);
});

test("setKeep changes how many frames are kept", () => {
  const r = createRecentFrames({ ...opts, keep: 3, minGapMs: 0 });
  for (let i = 1; i <= 3; i++) r.offer({ sig: page(i * 20), now: i, make: () => `f${i}` });
  r.setKeep(1);
  assert.deepEqual(r.take({ now: 10 }), ["f3"]);
  r.setKeep(0);
  assert.equal(r.due(20), false);
  assert.deepEqual(r.take({ now: 20 }), []);
});
