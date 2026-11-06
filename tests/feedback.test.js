// Tests for frontend/feedback.js: what a feedback item carries.

import { test } from "node:test";
import assert from "node:assert/strict";
import { dataUrlBase64, feedbackRecord, latestPageReading, recentTranscript, toolLines } from "../frontend/feedback.js";

const entries = [
  { who: "user", text: "hi" },
  { who: "tutor", text: "Hello! What are we working on?" },
  { who: "tool", text: "lookAtPaper → 1024×1024" },
  { who: "tool", text: "page read:\nProblem 3: 2x + 5 = 11" },
  { who: "user", text: "  " },
  { who: "tool", text: "page read:\nProblem 4: x² = 9" },
];

test("recentTranscript keeps the last turns and drops empty ones", () => {
  assert.deepEqual(recentTranscript(entries, 2).map((e) => e.text), [
    "page read:\nProblem 3: 2x + 5 = 11",
    "page read:\nProblem 4: x² = 9",
  ]);
  assert.equal(recentTranscript(entries).length, 5);
});

test("toolLines and latestPageReading come from the tool lines", () => {
  assert.equal(toolLines(entries).length, 3);
  assert.equal(latestPageReading(entries), "Problem 4: x² = 9");
  assert.equal(latestPageReading([{ who: "tutor", text: "page read:\nno" }]), null);
});

test("feedbackRecord merges context, trims the note and names the pane", () => {
  const rec = feedbackRecord({
    pane: "page",
    note: "  wrong way up  ",
    context: { captureId: "c1", course: "AP Calc AB", transcript: entries },
    now: new Date("2026-11-06T03:00:00Z"),
  });
  assert.equal(rec.schema, "mytutor.feedback/v1");
  assert.equal(rec.pane, "page");
  assert.equal(rec.note, "wrong way up");
  assert.equal(rec.createdAt, "2026-11-06T03:00:00.000Z");
  assert.equal(rec.captureId, "c1");
  assert.equal(rec.course, "AP Calc AB");
  assert.equal(rec.pageReading, "Problem 4: x² = 9");
  assert.equal(rec.toolCalls.length, 3);
  assert.equal(feedbackRecord({ pane: "x", note: "" }).pane, "board");
});

test("dataUrlBase64 only reads data URLs", () => {
  assert.equal(dataUrlBase64("data:image/jpeg;base64,QUJD"), "QUJD");
  assert.equal(dataUrlBase64("blob:http://x/1"), null);
  assert.equal(dataUrlBase64(undefined), null);
});
