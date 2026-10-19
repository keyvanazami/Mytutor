// Tests for frontend/parent-trends.js: parent page trend numbers and chart.

import { test } from "node:test";
import assert from "node:assert/strict";
import { escapeHtml, formatDuration, independenceChartSvg, totalHints, trendSummary } from "../frontend/parent-trends.js";

const reports = [
  { id: "f", started_at: "2026-10-06", independence: 80, hint_totals: { pointer: 1 }, topics: ["fractions"], stats: { duration_sec: 600 } },
  { id: "e", started_at: "2026-10-05", independence: 70, hint_totals: {}, topics: ["fractions"], stats: { duration_sec: 600 } },
  { id: "d", started_at: "2026-10-04", independence: 60, hint_totals: {}, topics: [], stats: { duration_sec: 600 } },
  { id: "x", started_at: "2026-10-03", independence: null, analysis_error: "boom", stats: { duration_sec: 60 } },
  { id: "c", started_at: "2026-10-03", independence: 50, hint_totals: { concept: 2, example: 1 }, topics: ["decimals"], stats: { duration_sec: 600 } },
  { id: "b", started_at: "2026-10-02", independence: 40, hint_totals: {}, topics: [], stats: { duration_sec: 600 } },
  { id: "a", started_at: "2026-10-01", independence: 30, hint_totals: {}, topics: [], stats: { duration_sec: 600 } },
];

test("trend summary is oldest first and compares recent with earlier sessions", () => {
  const t = trendSummary(reports);
  assert.deepEqual(t.points.map((p) => p.id), ["a", "b", "c", "d", "e", "f"]);
  assert.equal(t.sessions, 7);
  assert.equal(t.totalMinutes, 61);
  assert.equal(t.avgIndependence, 55);
  assert.equal(t.independenceChange, 30);
  assert.equal(t.topTopics[0], "fractions");
  assert.equal(t.points[3].hints, 0);
  assert.equal(t.points[2].hints, 3);
});

test("no change shown without enough history", () => {
  assert.equal(trendSummary(reports.slice(0, 2)).independenceChange, null);
  assert.equal(trendSummary([]).avgIndependence, null);
});

test("helpers", () => {
  assert.equal(totalHints({ pointer: 1, breakdown: 2, junk: 9 }), 3);
  assert.equal(formatDuration(42), "42s");
  assert.equal(formatDuration(1500), "25 min");
  assert.equal(formatDuration(4000), "1 h 7 min");
  assert.equal(escapeHtml('<a href="x">'), "&lt;a href=&quot;x&quot;&gt;");
});

test("chart draws one dot per session", () => {
  const svg = independenceChartSvg(trendSummary(reports).points);
  assert.equal(svg.match(/<circle/g).length, 6);
  assert.equal(independenceChartSvg([]), "");
});
