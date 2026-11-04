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
