import { test } from "node:test";
import assert from "node:assert/strict";

import { chipName, learnerInitial, learnerMenuItems, learnerQuery, pickLearner, recentCoursesKey } from "../frontend/learner-menu.js";

const list = [
  { id: "aaaaaaaa", name: "Sam Lee" },
  { id: "bbbbbbbb", name: "ava" },
];

test("pickLearner keeps the stored pick, else the default, else the first", () => {
  assert.equal(pickLearner(list, "bbbbbbbb", "aaaaaaaa"), "bbbbbbbb");
  assert.equal(pickLearner(list, "gone0000", "bbbbbbbb"), "bbbbbbbb");
  assert.equal(pickLearner(list, null, "nope"), "aaaaaaaa");
  assert.equal(pickLearner([], "aaaaaaaa", "aaaaaaaa"), null);
  assert.equal(pickLearner(undefined, null, null), null);
});

test("chip text and initials", () => {
  assert.equal(learnerInitial("ava"), "A");
  assert.equal(learnerInitial(""), "?");
  assert.equal(chipName("  Sam   Lee "), "Sam");
});

test("menu items mark the current learner and drop bad ids", () => {
  const items = learnerMenuItems([...list, { id: "../x", name: "bad" }], "bbbbbbbb");
  assert.deepEqual(items.map((i) => [i.id, i.initial, i.current]), [
    ["aaaaaaaa", "S", false],
    ["bbbbbbbb", "A", true],
  ]);
});

test("session query and recent-courses key", () => {
  assert.equal(learnerQuery("aaaaaaaa"), "&learner=aaaaaaaa");
  assert.equal(learnerQuery("x&y=1"), "");
  assert.equal(recentCoursesKey("aaaaaaaa"), "mytutor.recentCourses.aaaaaaaa");
  assert.equal(recentCoursesKey(null), "mytutor.recentCourses");
});
