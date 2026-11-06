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

import { profileStatsHtml, progressChartSvg, skillMapSvg } from "../frontend/parent-skills.js";

test("profile stats and help bar", () => {
  const html = profileStatsHtml({
    problems: 7, independence: 40, days_active: 3,
    topics: { tried: 5, got: 2 },
    outcomes: { alone: 2, hints: 3, shown_steps: 0, skipped: 2 },
  });
  assert.match(html, /40%/);
  assert.match(html, /2<small> \/ 5/);
  assert.equal((html.match(/class="seg /g) || []).length, 3); // zero segments left out
  assert.doesNotMatch(profileStatsHtml({ outcomes: {} }), /help-bar/);
});

test("progress chart needs two days and labels the ends", () => {
  assert.equal(progressChartSvg([{ date: "2026-11-01", got: 1, tried: 2 }]), "");
  const svg = progressChartSvg([
    { date: "2026-11-01", got: 0, tried: 2, problems: 3 },
    { date: "2026-11-03", got: 3, tried: 5, problems: 4 },
  ]);
  assert.match(svg, /5 tried/);
  assert.match(svg, /3 got/);
  assert.equal((svg.match(/<circle/g) || []).length, 2);
});

test("skill map: a node per topic, skip-ahead links only, other courses listed", () => {
  const svg = skillMapSvg(
    {
      course: "calc",
      name: "AP Calc",
      units: [
        { number: 1, skills: [{ id: "calc/1.1", code: "1.1", title: "A", state: "got", attempts: 2, prereqs: ["precalc/1.2"] }, { id: "calc/1.2", code: "1.2", title: "B", prereqs: ["calc/1.1"] }] },
        { number: 2, skills: [{ id: "calc/2.1", code: "2.1", title: "C", state: "working", attempts: 1, prereqs: ["calc/1.2", "calc/1.1"] }, { id: "calc/2.2", code: "2.2", title: "D", prereqs: ["calc/1.2"] }] },
      ],
    },
    { precalc: "AP Precalculus" },
  );
  assert.equal((svg.match(/class="node /g) || []).length, 4);
  // 1.1->2.1 and 1.2->2.2; not 1.1->1.2 (topic before) or 1.2->2.1 (end of the unit before)
  assert.equal((svg.match(/class="link/g) || []).length, 2);
  assert.match(svg, /class="link is-live"/);
  assert.match(svg, /Builds on: AP Precalculus 1.2/);
  assert.match(svg, />U2</);
});
