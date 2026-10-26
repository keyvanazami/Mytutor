// Tests for frontend/board-render.js: blackboard tool argument checks.

import { test } from "node:test";
import assert from "node:assert/strict";
import { animationBoard, mathSource, normalizeBoardArgs, svgSrcdoc } from "../frontend/board-render.js";

test("accepts text, math and svg", () => {
  assert.deepEqual(normalizeBoardArgs({ kind: "text", content: " 2x + 3 = 7 " }), {
    ok: true,
    kind: "text",
    content: "2x + 3 = 7",
    caption: "",
  });
  assert.equal(normalizeBoardArgs({ kind: "MATH", content: "\\frac{1}{2}" }).kind, "math");
  const svg = normalizeBoardArgs({ kind: "svg", content: '<svg viewBox="0 0 10 10"></svg>', caption: "a box" });
  assert.equal(svg.ok, true);
  assert.equal(svg.caption, "a box");
});

test("rejects unknown kinds, empty content and non-svg markup", () => {
  assert.equal(normalizeBoardArgs({ kind: "html", content: "<b>x</b>" }).ok, false);
  assert.equal(normalizeBoardArgs({ kind: "text", content: "   " }).ok, false);
  assert.equal(normalizeBoardArgs({ kind: "svg", content: "<img src=x>" }).ok, false);
  assert.equal(normalizeBoardArgs(undefined).ok, false);
});

test("allows an xml prolog before the svg", () => {
  assert.equal(normalizeBoardArgs({ kind: "svg", content: '<?xml version="1.0"?>\n<svg></svg>' }).ok, true);
});

test("srcdoc wraps the svg in a full document", () => {
  const doc = svgSrcdoc("<svg></svg>");
  assert.match(doc, /^<!doctype html>/);
  assert.ok(doc.includes("<body><svg></svg></body>"));
});

test("multi-line math is wrapped so line breaks render", () => {
  assert.equal(mathSource("a \\\\ b"), "\\begin{gathered}a \\\\ b\\end{gathered}");
  assert.equal(mathSource("x^2"), "x^2");
  const aligned = "\\begin{aligned}a &= b \\\\ c &= d\\end{aligned}";
  assert.equal(mathSource(aligned), aligned);
});

test("animation boards only play our own animation URLs", () => {
  assert.deepEqual(animationBoard({ url: "/api/animations/0123456789abcdef.mp4", concept: " halves " }), {
    kind: "video",
    src: "/api/animations/0123456789abcdef.mp4",
    caption: "halves",
  });
  assert.equal(animationBoard({ url: "https://evil.example/x.mp4" }), null);
  assert.equal(animationBoard({ url: "/api/animations/../x.mp4" }), null);
  assert.equal(animationBoard(undefined), null);
  // The model can't put a video on the board through showOnBoard.
  assert.equal(normalizeBoardArgs({ kind: "video", content: "/x.mp4" }).ok, false);
});
