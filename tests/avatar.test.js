// Tests for frontend/avatar.js: which face the tutor shows, and the mouth.

import { test } from "node:test";
import assert from "node:assert/strict";
import { MOOD_LABELS, MOODS, avatarMood, nextMouth } from "../frontend/avatar.js";

const base = { live: true, speaking: false, listening: false, thinking: false, looking: false };

test("asleep until a session is live", () => {
  assert.equal(avatarMood({ ...base, live: false, speaking: true }), "sleep");
  assert.equal(avatarMood(base), "idle");
});

test("the tutor's own voice wins over the mic (echo while it talks)", () => {
  assert.equal(avatarMood({ ...base, speaking: true, listening: true }), "speaking");
});

test("thinking, or looking at the page after lookAtPaper", () => {
  assert.equal(avatarMood({ ...base, thinking: true }), "thinking");
  assert.equal(avatarMood({ ...base, thinking: true, looking: true }), "looking");
  // A stale looking flag alone doesn't change the face.
  assert.equal(avatarMood({ ...base, looking: true }), "idle");
});

test("listening while the student talks", () => {
  assert.equal(avatarMood({ ...base, listening: true }), "listening");
});

test("every mood has a label entry", () => {
  for (const m of MOODS) assert.ok(m in MOOD_LABELS, m);
});

test("mouth opens fast, closes slower, stays in [0, 1]", () => {
  const open = nextMouth(0, 0.2);
  assert.ok(open > 0.5 && open <= 1);
  const closing = nextMouth(1, 0);
  assert.ok(closing > 0.5 && closing < 1);
  assert.equal(nextMouth(0, 0), 0);
  let m = 0;
  for (let i = 0; i < 50; i++) m = nextMouth(m, 5);
  assert.ok(m <= 1);
});
