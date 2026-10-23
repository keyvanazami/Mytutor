// Tests for frontend/focus-watch.js: when leaving and returning to the
// tutor window is reported.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createFocusWatch } from "../frontend/focus-watch.js";

const opts = { minAwayMs: 5000, noticeMs: 20000 };

test("short blips are ignored", () => {
  const w = createFocusWatch(opts);
  assert.equal(w.update(true, 1000), null);
  assert.equal(w.update(true, 4000), null);
  assert.equal(w.update(false, 5900), null);
  assert.equal(w.isAway, false);
});

test("a medium absence is reported on return only", () => {
  const w = createFocusWatch(opts);
  for (let t = 0; t <= 12000; t += 1000) assert.equal(w.update(true, t), null);
  assert.deepEqual(w.update(false, 12500), { type: "back", awaySec: 13, noticed: false });
});

test("a long absence tells the tutor once, then reports the return", () => {
  const w = createFocusWatch(opts);
  const events = [];
  for (let t = 0; t <= 45000; t += 1000) {
    const ev = w.update(true, t);
    if (ev) events.push(ev);
  }
  assert.deepEqual(events, [{ type: "away", awaySec: 20 }]);
  assert.deepEqual(w.update(false, 46000), { type: "back", awaySec: 46, noticed: true });
  // Being present is quiet, and the next absence starts fresh.
  assert.equal(w.update(false, 47000), null);
  assert.equal(w.update(true, 50000), null);
  assert.deepEqual(w.update(true, 70000), { type: "away", awaySec: 20 });
});
