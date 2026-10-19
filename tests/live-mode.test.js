// Tests for the pure helpers in frontend/live-mode.js: tool-call
// extraction, navigation resolution, response shape, and the research-
// payload flattener. The audio loop, WebSocket plumbing, and DOM side-
// effects live in app.js and are exercised end-to-end manually.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  LIVE_TOOL_NAMES,
  extractToolCalls,
  resolveNavigationCall,
  navigationToolResponse,
  searchToolResponse,
  flattenResearchPayload,
} from "../frontend/live-mode.js";

test("LIVE_TOOL_NAMES contains the live-mode tools", () => {
  assert.equal(LIVE_TOOL_NAMES.size, 6);
  for (const n of [
    "nextSlide",
    "prevSlide",
    "gotoSlide",
    "highlightBullet",
    "searchSources",
    "lookAtPaper",
  ]) {
    assert.ok(LIVE_TOOL_NAMES.has(n), `missing tool: ${n}`);
  }
});

test("extractToolCalls returns [] for non-toolCall frames", () => {
  assert.deepEqual(extractToolCalls(null), []);
  assert.deepEqual(extractToolCalls({}), []);
  assert.deepEqual(extractToolCalls({ serverContent: { modelTurn: { parts: [] } } }), []);
});

test("extractToolCalls normalizes id/name/args from toolCall.functionCalls", () => {
  const payload = {
    toolCall: {
      functionCalls: [
        { id: "a1", name: "nextSlide", args: {} },
        { id: "a2", name: "gotoSlide", args: { index: 3 } },
      ],
    },
  };
  const calls = extractToolCalls(payload);
  assert.equal(calls.length, 2);
  assert.equal(calls[0].name, "nextSlide");
  assert.equal(calls[1].args.index, 3);
});

test("extractToolCalls falls back to `arguments` if `args` is missing", () => {
  const payload = {
    toolCall: {
      functionCalls: [{ id: "x", name: "gotoSlide", arguments: { index: 2 } }],
    },
  };
  const calls = extractToolCalls(payload);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].args.index, 2);
});

test("extractToolCalls skips entries with no name", () => {
  const payload = {
    toolCall: {
      functionCalls: [
        { id: "a", args: {} },
        { id: "b", name: "nextSlide" },
      ],
    },
  };
  const calls = extractToolCalls(payload);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].name, "nextSlide");
});

test("resolveNavigationCall: nextSlide from middle advances", () => {
  const paragraphs = ["p1", "p2", "p3", "p4"];
  const r = resolveNavigationCall({ name: "nextSlide", args: {} }, 1, paragraphs);
  assert.equal(r.ok, true);
  assert.equal(r.newIndex, 2);
  assert.equal(r.indexOneBased, 3);
  assert.equal(r.paragraph, "p3");
});

test("resolveNavigationCall: nextSlide at end reports boundary", () => {
  const paragraphs = ["p1", "p2", "p3"];
  const r = resolveNavigationCall({ name: "nextSlide", args: {} }, 2, paragraphs);
  assert.equal(r.ok, false);
  assert.equal(r.atBoundary, "end");
});

test("resolveNavigationCall: prevSlide from middle moves back", () => {
  const paragraphs = ["p1", "p2", "p3"];
  const r = resolveNavigationCall({ name: "prevSlide", args: {} }, 2, paragraphs);
  assert.equal(r.ok, true);
  assert.equal(r.indexOneBased, 2);
});

test("resolveNavigationCall: prevSlide at start reports boundary", () => {
  const paragraphs = ["p1", "p2"];
  const r = resolveNavigationCall({ name: "prevSlide", args: {} }, 0, paragraphs);
  assert.equal(r.ok, false);
  assert.equal(r.atBoundary, "start");
});

test("resolveNavigationCall: gotoSlide honors 1-based index", () => {
  const paragraphs = ["a", "b", "c", "d"];
  const r = resolveNavigationCall({ name: "gotoSlide", args: { index: 3 } }, 0, paragraphs);
  assert.equal(r.ok, true);
  assert.equal(r.newIndex, 2);
  assert.equal(r.paragraph, "c");
});

test("resolveNavigationCall: gotoSlide rejects non-integer index", () => {
  const paragraphs = ["a", "b"];
  const r = resolveNavigationCall(
    { name: "gotoSlide", args: { index: "two" } },
    0,
    paragraphs,
  );
  assert.equal(r.ok, false);
  assert.match(r.error, /must be an integer/);
});

test("resolveNavigationCall: gotoSlide rejects out-of-bounds", () => {
  const paragraphs = ["a", "b", "c"];
  const r1 = resolveNavigationCall({ name: "gotoSlide", args: { index: 0 } }, 0, paragraphs);
  assert.equal(r1.ok, false);
  assert.equal(r1.atBoundary, "start");
  const r2 = resolveNavigationCall({ name: "gotoSlide", args: { index: 4 } }, 0, paragraphs);
  assert.equal(r2.ok, false);
  assert.equal(r2.atBoundary, "end");
});

test("resolveNavigationCall: unknown tool name returns error", () => {
  const r = resolveNavigationCall({ name: "deleteEverything", args: {} }, 0, ["p"]);
  assert.equal(r.ok, false);
  assert.match(r.error, /unknown tool/);
});

test("navigationToolResponse: success carries 1-based index, total, text", () => {
  const call = { id: "x", name: "nextSlide", args: {} };
  const result = { ok: true, newIndex: 1, indexOneBased: 2, total: 4, paragraph: "p2 text" };
  const wire = navigationToolResponse(call, result);
  assert.equal(wire.id, "x");
  assert.equal(wire.name, "nextSlide");
  assert.deepEqual(wire.response, {
    ok: true,
    currentSlide: 2,
    totalSlides: 4,
    text: "p2 text",
  });
});

test("navigationToolResponse: failure carries error and boundary info", () => {
  const call = { id: "x", name: "prevSlide", args: {} };
  const wire = navigationToolResponse(call, {
    ok: false,
    error: "already at the first slide",
    atBoundary: "start",
  });
  assert.deepEqual(wire.response, {
    ok: false,
    error: "already at the first slide",
    atBoundary: "start",
  });
});

test("searchToolResponse: maps excerpts and tags source", () => {
  const call = { id: "s1", name: "searchSources", args: { query: "x" } };
  const excerpts = [
    { source: "wikipedia", title: "T1", snippet: "snip1", url: "u1" },
    { source: "arxiv", title: "T2", summary: "snip2" },
  ];
  const wire = searchToolResponse(call, excerpts);
  assert.equal(wire.id, "s1");
  assert.equal(wire.response.ok, true);
  assert.equal(wire.response.excerpts.length, 2);
  assert.equal(wire.response.excerpts[1].snippet, "snip2");
  assert.equal(wire.response.excerpts[0].url, "u1");
  assert.equal(wire.response.excerpts[1].url, null);
});

test("flattenResearchPayload: interleaves entries across sources, respects cap", () => {
  const payload = {
    wikipedia: [
      { title: "W1", snippet: "s1" },
      { title: "W2", snippet: "s2" },
    ],
    arxiv: [
      { title: "A1", snippet: "s3" },
      { title: "A2", snippet: "s4" },
    ],
    openalex: [{ title: "O1", snippet: "s5" }],
  };
  const out = flattenResearchPayload(payload, 4);
  assert.equal(out.length, 4);
  // Interleaved (round-robin): W1, A1, O1, W2
  assert.equal(out[0].title, "W1");
  assert.equal(out[0].source, "wikipedia");
  assert.equal(out[1].title, "A1");
  assert.equal(out[1].source, "arxiv");
  assert.equal(out[2].title, "O1");
  assert.equal(out[3].title, "W2");
});

test("flattenResearchPayload: empty/non-object yields []", () => {
  assert.deepEqual(flattenResearchPayload(null), []);
  assert.deepEqual(flattenResearchPayload({}), []);
  assert.deepEqual(flattenResearchPayload({ wikipedia: [] }), []);
});

test("flattenResearchPayload: stops cleanly when buckets exhaust before cap", () => {
  const payload = { wikipedia: [{ title: "W1" }] };
  const out = flattenResearchPayload(payload, 10);
  assert.equal(out.length, 1);
  assert.equal(out[0].title, "W1");
});
