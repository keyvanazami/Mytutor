import { test } from "node:test";
import assert from "node:assert/strict";

import { courseSkillsHtml, historyHtml, workingOn } from "../frontend/parent-skills.js";

const course = {
  course: "calc",
  name: "AP Calculus AB and BC",
  units: [
    {
      number: 3,
      title: "Composite <Functions>",
      state: "getting",
      tried: 2,
      got: 1,
      topics: 3,
      skills: [
        { id: "calc/3.1", code: "3.1", title: "The Chain Rule", state: "got", attempts: 4, p: 0.9 },
        { id: "calc/3.2", code: "3.2", title: "Implicit Differentiation", state: "working", attempts: 1, p: 0.2 },
        { id: "calc/3.3", code: "3.3", title: "Inverse Functions", state: "bogus", attempts: 0, p: null },
      ],
    },
  ],
};

test("a dot per topic, escaped titles, unknown states shown as not started", () => {
  const html = courseSkillsHtml(course);
  assert.equal((html.match(/class="skill-dot /g) || []).length, 3);
  assert.match(html, /skill-dot is-got/);
  assert.match(html, /skill-dot is-new/);
  assert.match(html, /Composite &lt;Functions&gt;/);
  assert.match(html, /1 of 3 topics got/);
  assert.match(html, /Getting there/);
});

test("working on: tried, not got, weakest first", () => {
  const list = workingOn([course]);
  assert.deepEqual(list.map((s) => s.id), ["calc/3.2"]);
});

test("history lists results with topic names", () => {
  const html = historyHtml(
    [
      { kind: "result", skills: ["calc/3.1"], outcome: "hints", t: "2026-11-06T10:00:00Z" },
      { kind: "served", skills: ["calc/3.1"] },
      { kind: "homework", skills: ["calc/3.2"], outcome: "alone" },
    ],
    { "calc/3.1": "The Chain Rule" },
  );
  assert.match(html, /Practice: The Chain Rule/);
  assert.match(html, /with hints/);
  assert.match(html, /Homework: calc\/3.2/);
  assert.equal((html.match(/<li>/g) || []).length, 2);
  assert.match(historyHtml([]), /No practice yet/);
});
