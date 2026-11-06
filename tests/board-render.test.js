// Tests for frontend/board-render.js: blackboard tool argument checks.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  animationBoard,
  boardToReturnTo,
  hasInlineMath,
  latexToPlain,
  mathHtml,
  mathSource,
  normalizeBoardArgs,
  stripMathDelimiters,
  svgSrcdoc,
  textSegments,
} from "../frontend/board-render.js";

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

// --- LaTeX that ends up in board text ------------------------------------

const seg = (type, value) => ({ type, value });

test("plain board text is left alone", () => {
  assert.deepEqual(textSegments("2x + 3 = 7"), [seg("text", "2x + 3 = 7")]);
  assert.deepEqual(textSegments("What did you do\nto both sides?"), [seg("text", "What did you do\nto both sides?")]);
  // Prices aren't math.
  assert.deepEqual(textSegments("It costs $5 and $10"), [seg("text", "It costs $5 and $10")]);
});

test("a sentence written as \\text{} pieces becomes words and math", () => {
  // The board Keyvan saw on 2026-11-03.
  assert.deepEqual(textSegments("\\text{Choose } u \\text{ such that } du \\text{ is also in the integral.}"), [
    seg("text", "Choose "),
    seg("math", "u"),
    seg("text", " such that "),
    seg("math", "du"),
    seg("text", " is also in the integral."),
  ]);
  assert.deepEqual(textSegments("\\textbf{Step 1:} \\frac{x}{2} = 3"), [seg("text", "Step 1: "), seg("math", "\\frac{x}{2} = 3")]);
});

test("$...$, \\(...\\) and \\[...\\] pieces are math", () => {
  assert.deepEqual(textSegments("Choose $u$ such that $du$ is also in the integral."), [
    seg("text", "Choose "),
    seg("math", "u"),
    seg("text", " such that "),
    seg("math", "du"),
    seg("text", " is also in the integral."),
  ]);
  assert.deepEqual(textSegments("Use \\(a^2+b^2=c^2\\) here"), [seg("text", "Use "), seg("math", "a^2+b^2=c^2"), seg("text", " here")]);
  assert.deepEqual(textSegments("So $$\\int 2x\\,dx$$"), [seg("text", "So "), seg("math", "\\int 2x\\,dx")]);
});

test("bare LaTeX between words is found without delimiters", () => {
  assert.deepEqual(textSegments("Divide both sides by 2: \\frac{2x}{2} = \\frac{6}{2}"), [
    seg("text", "Divide both sides by 2: "),
    seg("math", "\\frac{2x}{2} = \\frac{6}{2}"),
  ]);
  assert.deepEqual(textSegments("Solve x^2 + 3x = 0 for x"), [
    seg("text", "Solve "),
    seg("math", "x^2 + 3x = 0"),
    seg("text", " for "),
    seg("math", "x"),
  ]);
  // Spaces inside braces don't split the math.
  assert.deepEqual(textSegments("Add \\frac{a + total}{2} to both"), [
    seg("text", "Add "),
    seg("math", "\\frac{a + total}{2}"),
    seg("text", " to both"),
  ]);
});

test("math boards lose stray delimiters", () => {
  assert.equal(stripMathDelimiters("$x^2$"), "x^2");
  assert.equal(stripMathDelimiters("$$ \\frac12 $$"), "\\frac12");
  assert.equal(stripMathDelimiters("\\[x = 3\\]"), "x = 3");
  assert.equal(stripMathDelimiters("\\(y\\)"), "y");
  assert.equal(stripMathDelimiters("x + 1"), "x + 1");
  // Two pieces in a sentence are not one wrapped expression...
  assert.equal(stripMathDelimiters("$a$ and $b$"), "$a$ and $b$");
  // ...and such a "math" board is shown as text with inline math.
  assert.equal(hasInlineMath("$a$ and $b$"), true);
  assert.equal(hasInlineMath("\\frac{1}{2}"), false);
});

test("latexToPlain never leaves backslashes", () => {
  assert.equal(latexToPlain("\\text{Choose } u \\text{ such that } du"), "Choose u such that du");
  assert.equal(latexToPlain("\\frac{x+1}{2} \\cdot 3 \\le \\sqrt{x}"), "(x+1)/2 · 3 ≤ √x");
  assert.equal(latexToPlain("\\color{orange}{2x} + 3 \\\\ y^{10}"), "2x + 3\ny¹⁰");
  assert.equal(latexToPlain("x^2 \\times \\pi"), "x² × π");
  assert.equal(latexToPlain("\\left( \\dfrac{a}{b} \\right)"), "( a/b )");
  for (const s of ["\\int_{0}^{1} \\sin x \\, dx", "\\frac{\\sqrt{2}}{\\frac{1}{3}}", "\\unknowncmd{z}"]) {
    assert.doesNotMatch(latexToPlain(s), /[\\{}]/, s);
  }
});

test("mathHtml uses KaTeX and falls back on errors", () => {
  const calls = [];
  const katex = {
    renderToString(src, opts) {
      calls.push([src, opts.displayMode]);
      return src.includes("bad") ? '<span class="katex-error">bad</span>' : `<span class="katex">${src}</span>`;
    },
  };
  assert.equal(mathHtml("u", katex), '<span class="katex">u</span>');
  assert.equal(mathHtml("a \\\\ b", katex, { display: true }), '<span class="katex">\\begin{gathered}a \\\\ b\\end{gathered}</span>');
  assert.deepEqual(calls.map((c) => c[1]), [false, true]);
  assert.equal(mathHtml("bad", katex), null);
  assert.equal(mathHtml("u", undefined), null);
  assert.equal(mathHtml("u", { renderToString() { throw new Error("x"); } }), null);
});

// Streaming voice captions: math whose closing delimiter hasn't arrived.
import { splitOpenMath, openMathPlain } from "../frontend/board-render.js";

test("splitOpenMath keeps closed math and holds back an unclosed tail", () => {
  assert.deepEqual(splitOpenMath("So $x^2$ plus $\\frac{1"), { done: "So $x^2$ plus ", open: "$\\frac{1" });
  assert.deepEqual(splitOpenMath("Try \\(a+b"), { done: "Try ", open: "\\(a+b" });
  assert.deepEqual(splitOpenMath("Then $$\\int x"), { done: "Then ", open: "$$\\int x" });
  assert.deepEqual(splitOpenMath("So $x^2$ is it"), { done: "So $x^2$ is it", open: "" });
  assert.deepEqual(splitOpenMath("It costs $5 now"), { done: "It costs $5 now", open: "" });
  assert.deepEqual(splitOpenMath(""), { done: "", open: "" });
});

test("openMathPlain shows unfinished math without delimiters or backslashes", () => {
  assert.ok(!openMathPlain("$\\frac{x}{2").includes("\\"));
  assert.ok(!openMathPlain("\\(\\sqrt{x").includes("\\"));
  assert.equal(openMathPlain("$x^2"), "x²");
});

test("Back to the problem returns to the board before the clip", () => {
  const problem = { kind: "math", content: "2x + 3 = 7" };
  const clip = { kind: "video", src: "/api/animations/0123456789abcdef.mp4" };
  const clip2 = { kind: "video", src: "/api/animations/fedcba9876543210.mp4" };
  // First clip: remember the problem.
  assert.equal(boardToReturnTo(null, problem, clip), problem);
  // A second clip right after keeps the way back to the problem.
  assert.equal(boardToReturnTo(problem, clip, clip2), problem);
  // Anything else on the board drops it.
  assert.equal(boardToReturnTo(problem, clip, { kind: "text", content: "Next step" }), null);
  // Nothing before the clip: no way back.
  assert.equal(boardToReturnTo(null, null, clip), null);
});
