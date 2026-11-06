// Tests for the practice-mode boards in frontend/board-render.js
// (practiceBoard, practicePick). Boards come from python_backend/practice.py.

import { test } from "node:test";
import assert from "node:assert/strict";
import { practiceBoard, practicePick } from "../frontend/board-render.js";

test("keeps course, unit and back tiles and drops bad ones", () => {
  const b = practiceBoard({
    kind: "practice_menu",
    title: "AP Calculus AB / BC",
    caption: "Pick a unit",
    items: [
      { unit: "calc-10", label: "Unit 10: Series", sub: "Geometric series", badge: "BC" },
      { course: "stats", label: "AP Statistics" },
      { back: true, label: "Other courses" },
      { unit: "<img onerror=x>", label: "evil" },
      { unit: "calc-1", label: "" },
    ],
  });
  assert.equal(b.kind, "practice_menu");
  assert.deepEqual(
    b.items.map((i) => i.unit ?? i.course ?? (i.back ? "back" : "?")),
    ["calc-10", "stats", "back"],
  );
  assert.equal(b.items[0].badge, "BC");
});

test("a menu with no usable tiles, or an unknown kind, is dropped", () => {
  assert.equal(practiceBoard({ kind: "practice_menu", items: [{ label: "x" }] }), null);
  assert.equal(practiceBoard({ kind: "svg", content: "<svg/>" }), null);
  assert.equal(practiceBoard(null), null);
});

test("problem boards need content", () => {
  const b = practiceBoard({
    kind: "practice_problem",
    heading: "AP Statistics · Unit 4",
    level: "warm-up",
    content: "Find $P(A \\text{ or } B)$.",
    caption: "Work it out on your paper.",
  });
  assert.equal(b.content, "Find $P(A \\text{ or } B)$.");
  assert.equal(b.level, "warm-up");
  assert.equal(practiceBoard({ kind: "practice_problem", content: "  " }), null);
});

test("a tap becomes the matching practice_pick message", () => {
  assert.deepEqual(practicePick({ practiceUnit: "stats-2" }), { type: "practice_pick", unit: "stats-2" });
  assert.deepEqual(practicePick({ practiceCourse: "calc" }), { type: "practice_pick", course: "calc" });
  assert.deepEqual(practicePick({ practiceBack: "1" }), { type: "practice_pick", back: true });
  assert.equal(practicePick({}), null);
});

// ---- course picker grouping, search and recent courses ----

import {
  courseOfUnit,
  groupPracticeItems,
  matchPracticeItem,
  rememberCourse,
  withRecentCourses,
  MAX_RECENT,
  RECENT_GROUP,
} from "../frontend/board-render.js";

const COURSES_MENU = {
  kind: "practice_menu",
  title: "Which AP course?",
  items: [
    { course: "calc", label: "Calculus AB / BC", sub: "Limits, derivatives", group: "Math", keywords: "AP Calculus AB / BC calc calculus" },
    { course: "stats", label: "Statistics", sub: "Data, probability", group: "Math", keywords: "AP Statistics stats" },
    { course: "physics-c-mech", label: "Physics C: Mechanics", sub: "Calculus-based mechanics", group: "Science", keywords: "AP Physics C: Mechanics" },
    { course: "physics-c-em", label: "Physics C: E&M", sub: "Calculus-based electricity and magnetism", group: "Science", keywords: "e&m" },
    { course: "chemistry", label: "Chemistry", sub: "Atoms, bonding", group: "Science", keywords: "AP Chemistry chem" },
    { course: "music-theory", label: "Music Theory", sub: "Scales, keys, chords", group: "Arts" },
  ],
};

test("group and keywords survive the board check", () => {
  const b = practiceBoard(COURSES_MENU);
  assert.equal(b.items[0].group, "Math");
  assert.match(b.items[0].keywords, /calculus/);
  assert.equal("group" in practiceBoard({ kind: "practice_menu", items: [{ unit: "calc-1", label: "U1" }] }).items[0], false);
});

test("all 18 courses fit on one board", () => {
  const items = Array.from({ length: 30 }, (_, i) => ({ course: `c${i}`, label: `Course ${i}`, group: "Math" }));
  assert.equal(practiceBoard({ kind: "practice_menu", items }).items.length, 30);
});

test("items group by subject in first-seen order", () => {
  const groups = groupPracticeItems(practiceBoard(COURSES_MENU).items);
  assert.deepEqual(groups.map((g) => g.group), ["Math", "Science", "Arts"]);
  assert.deepEqual(groups[1].items.map((i) => i.course), ["physics-c-mech", "physics-c-em", "chemistry"]);
  assert.deepEqual(groupPracticeItems([{ unit: "calc-1", label: "x" }]).map((g) => g.group), [""]);
});

test("search matches word starts across label, blurb, subject and keywords", () => {
  const items = practiceBoard(COURSES_MENU).items;
  const find = (q) => items.filter((i) => matchPracticeItem(i, q)).map((i) => i.course);
  assert.deepEqual(find("phys c"), ["physics-c-mech", "physics-c-em"]);
  assert.deepEqual(find("chem"), ["chemistry"]);
  assert.deepEqual(find("CALC"), ["calc", "physics-c-mech", "physics-c-em"]); // calculus-based too
  assert.deepEqual(find("e&m"), ["physics-c-em"]);
  assert.deepEqual(find("science"), ["physics-c-mech", "physics-c-em", "chemistry"]);
  assert.deepEqual(find("hemistry"), []); // word starts only
  assert.equal(find("").length, items.length);
  assert.equal(find("   ").length, items.length);
});

test("a unit id names its course", () => {
  assert.equal(courseOfUnit("physics-c-mech-3"), "physics-c-mech");
  assert.equal(courseOfUnit("calc-10"), "calc");
  assert.equal(courseOfUnit("calc"), "");
  assert.equal(courseOfUnit(undefined), "");
});

test("recent courses: newest first, no repeats, capped, bad ids dropped", () => {
  let r = [];
  for (const id of ["calc", "stats", "calc", "chemistry", "biology"]) r = rememberCourse(r, id);
  assert.deepEqual(r, ["biology", "chemistry", "calc"]);
  assert.equal(r.length, MAX_RECENT);
  assert.deepEqual(rememberCourse(["<x>", "stats"], "bad id!"), ["stats"]);
  assert.deepEqual(rememberCourse("junk", "calc"), ["calc"]);
});

test("recent courses are pinned on top of the course picker only", () => {
  const b = practiceBoard(COURSES_MENU);
  const pinned = withRecentCourses(b, ["chemistry", "gone", "calc"]);
  assert.deepEqual(
    pinned.items.slice(0, 2).map((i) => [i.course, i.group, i.recent]),
    [["chemistry", RECENT_GROUP, true], ["calc", RECENT_GROUP, true]],
  );
  assert.equal(pinned.items.length, b.items.length + 2); // still in their subject too
  assert.equal(b.items.length, COURSES_MENU.items.length); // input untouched
  assert.equal(withRecentCourses(b, []), b);
  // pinning again doesn't stack copies
  assert.equal(withRecentCourses(pinned, ["calc"]).items.length, b.items.length + 1);
  const units = practiceBoard({ kind: "practice_menu", items: [{ unit: "calc-1", label: "Unit 1" }] });
  assert.equal(withRecentCourses(units, ["calc"]), units);
  assert.equal(withRecentCourses(null, ["calc"]), null);
});

test("unit tiles keep a known mastery state, nothing else", () => {
  const b = practiceBoard({
    kind: "practice_menu",
    title: "AP Calculus",
    items: [
      { unit: "calc-1", label: "Limits", state: "got" },
      { unit: "calc-2", label: "Derivatives", state: "new" },
      { unit: "calc-3", label: "Chain rule", state: "<img>" },
      { course: "calc", label: "Calc", state: "got" },
    ],
  });
  assert.deepEqual(b.items.map((i) => i.state), ["got", undefined, undefined, undefined]);
});
