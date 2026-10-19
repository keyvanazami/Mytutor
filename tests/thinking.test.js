// Tests for frontend/thinking.js: when the buzzing-brain indicator shows.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createThinkingTracker } from "../frontend/thinking.js";

function setup() {
  const changes = [];
  const timers = [];
  const t = createThinkingTracker({
    onChange: (on, reason) => changes.push([on, reason]),
    setTimer: (fn) => {
      timers.push(fn);
      return timers.length - 1;
    },
    clearTimer: (id) => {
      timers[id] = null;
    },
  });
  return { t, changes, timers };
}

test("thinks from end of student speech until tutor audio starts", () => {
  const { t, changes } = setup();
  t.expectReply();
  assert.equal(t.thinking, true);
  t.audioStarted();
  assert.equal(t.thinking, false);
  // Gaps between streamed chunks don't bring the brain back.
  t.audioDrained();
  assert.equal(t.thinking, false);
  assert.deepEqual(changes, [[true, "reply"], [false, null]]);
});

test("tool round trip shows the brain once tutor audio drains", () => {
  const { t } = setup();
  t.audioStarted();
  t.toolStarted();
  assert.equal(t.thinking, false, "hidden while the tutor is speaking");
  t.audioDrained();
  assert.equal(t.reason, "tool");
  t.toolFinished();
  assert.equal(t.reason, "reply", "still waiting for the model to answer");
  t.audioStarted();
  assert.equal(t.thinking, false);
});

test("turn end or barge-in clears the wait", () => {
  const { t } = setup();
  t.expectReply();
  t.turnEnded();
  assert.equal(t.thinking, false);
});

test("wait times out if the model never answers", () => {
  const { t, timers } = setup();
  t.expectReply();
  timers.at(-1)();
  assert.equal(t.thinking, false);
});

test("lesson building shows regardless of audio", () => {
  const { t } = setup();
  t.setBuilding(true);
  assert.equal(t.reason, "building");
  t.setBuilding(false);
  assert.equal(t.thinking, false);
});

test("reset clears pending tools and waits", () => {
  const { t } = setup();
  t.toolStarted();
  t.expectReply();
  t.reset();
  assert.equal(t.thinking, false);
});
