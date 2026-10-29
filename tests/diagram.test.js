// Tests for frontend/diagram.js: drawDiagram specs -> exact SVG.

import { test } from "node:test";
import assert from "node:assert/strict";
import { buildDiagram, compileExpr, solveTriangle, splitStatements } from "../frontend/diagram.js";
import { normalizeBoardArgs } from "../frontend/board-render.js";

const draw = (spec) => buildDiagram({ spec });
const near = (a, b, eps = 0.05) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

// Pixel position of a point's label in the SVG (text after the vertex name).
function labelPos(svg, name) {
  const m = svg.match(new RegExp(`<text x='([-\\d.]+)' y='([-\\d.]+)' font-size='20'[^>]*font-weight='700'[^>]*>${name}</text>`));
  assert.ok(m, `no label ${name}`);
  return { x: Number(m[1]), y: Number(m[2]) };
}

test("a valid spec gives one svg the board accepts", () => {
  const r = draw("triangle ABC AB=5 BC=4 CA=3");
  assert.equal(r.ok, true);
  assert.equal(normalizeBoardArgs({ kind: "svg", content: r.svg }).ok, true);
  assert.match(r.summary, /^Drawn to scale\./);
});

test("3-4-5 triangle is drawn to scale, AB along the bottom, C on top", () => {
  const r = draw("triangle ABC AB=5 BC=4 CA=3");
  const path = r.svg.match(/<path class='draw'[^>]* d='M([-\d.]+) ([-\d.]+) L([-\d.]+) ([-\d.]+) L([-\d.]+) ([-\d.]+) Z'/);
  const [ax, ay, bx, by, cx, cy] = path.slice(1).map(Number);
  near(ay, by, 0.11); // AB horizontal
  assert.ok(cy < ay, "C above AB (svg y grows down)");
  const ab = Math.hypot(bx - ax, by - ay);
  const bc = Math.hypot(cx - bx, cy - by);
  const ca = Math.hypot(ax - cx, ay - cy);
  near(bc / ab, 4 / 5, 0.01);
  near(ca / ab, 3 / 5, 0.01);
  assert.match(r.summary, /C=90°/);
  // Given sides are labelled; the right angle gets its square.
  for (const t of ["5", "4", "3"]) assert.match(r.svg, new RegExp(`>${t}</text>`));
});

test("labels sit outside the shape", () => {
  const r = draw("triangle ABC AB=6 BC=5 CA=5");
  const A = labelPos(r.svg, "A");
  const B = labelPos(r.svg, "B");
  const C = labelPos(r.svg, "C");
  assert.ok(C.y < A.y && C.y < B.y);
  assert.ok(A.x < B.x);
});

test("solver: SAS, ASA, SSA and angles only", () => {
  const sas = solveTriangle({ a: 7, b: null, c: 5 }, { A: null, B: 40, C: null });
  near(sas.side.b, Math.sqrt(49 + 25 - 70 * Math.cos((40 * Math.PI) / 180)), 1e-9);
  const asa = solveTriangle({ a: null, b: null, c: 10 }, { A: 30, B: 60, C: null });
  near(asa.ang.C, 90, 1e-9);
  near(asa.side.a, 5, 1e-9);
  const ssa = solveTriangle({ a: 5, b: 6, c: null }, { A: 50, B: null, C: null });
  assert.match(ssa.note, /two triangles/);
  const aa = solveTriangle({ a: null, b: null, c: null }, { A: 60, B: 60, C: null });
  near(aa.side.a, aa.side.b, 1e-9);
});

test("impossible or contradictory triangles come back as errors", () => {
  assert.match(draw("triangle ABC AB=1 BC=2 CA=5").error, /can't make a triangle/);
  assert.match(draw("triangle ABC AB=6 BC=4 CA=3 angle C=90").error, /angle C is 117.3°, not 90°/);
  assert.match(draw("triangle ABC angle A=100 angle B=90 AB=3").error, /add up/);
  assert.match(draw("triangle ABC AB=5").error, /three measures/);
  assert.match(draw("triangle ABC AB=x BC=4 CA=3").error, /label AB x/);
});

test("label replaces a given measure; '-' hides it", () => {
  const r = draw("triangle ABC AB=5 BC=12 angle B=90\nlabel CA x\nlabel AB -");
  assert.ok(r.ok, r.error);
  assert.match(r.svg, />x<\/text>/);
  assert.match(r.svg, />12<\/text>/);
  assert.doesNotMatch(r.svg, />5<\/text>/);
  assert.doesNotMatch(r.svg, />13<\/text>/); // computed hypotenuse not shown
  assert.match(r.summary, /CA=13/); // but the model is told
});

test("base= puts that side at the bottom", () => {
  const r = draw("triangle ABC AB=5 BC=4 CA=3 base=BC");
  assert.match(r.summary, /BC along the bottom, A at the top/);
  const B = labelPos(r.svg, "B");
  const C = labelPos(r.svg, "C");
  const A = labelPos(r.svg, "A");
  assert.ok(A.y < Math.min(B.y, C.y) - 40);
  assert.ok(B.x < C.x);
});

test("rectangles keep their ratio; opposite sides must match", () => {
  const r = draw("rectangle ABCD AB=8 BC=2");
  const vb = r.svg.match(/viewBox='([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)'/).slice(1).map(Number);
  const w = vb[2] - 88;
  const h = vb[3] - 88;
  assert.ok(w / h > 3, `wide rectangle came out ${w}x${h}`);
  assert.match(draw("rectangle ABCD AB=8 CD=6 BC=2").error, /opposite sides/);
  assert.ok(draw("square ABCD AB=3").ok);
  assert.ok(draw("parallelogram ABCD AB=6 AD=4 A=60").ok);
});

test("coordinate plane: y points up, curves and lines draw", () => {
  const r = draw("axes x=-5..5 y=-5..5 grid\npoint P (2, 3)\npoint Q (2, -3)\ncurve y = x^2 - 3\nline y = 2x + 1");
  assert.ok(r.ok, r.error);
  const P = r.svg.match(/<circle cx='([-\d.]+)' cy='([-\d.]+)' r='5'/g).map((c) => Number(c.match(/cy='([-\d.]+)'/)[1]));
  assert.ok(P[0] < P[1], "P (y=3) is drawn above Q (y=-3)");
  assert.match(r.svg, /clip-path/);
  assert.match(r.svg, /y = x² − 3/);
  assert.match(r.summary, /x to the right and y up/);
});

test("a tall graph with no shapes fits each axis", () => {
  const r = draw("curve y = x^3 x=-3..3");
  assert.ok(r.ok, r.error);
  assert.match(r.summary, /different scales/);
  assert.match(r.svg, /<path d='M/);
});

test("expression parser", () => {
  near(compileExpr("2x^2 - 3x + 1")(2), 3, 1e-12);
  near(compileExpr("-x^2")(3), -9, 1e-12);
  near(compileExpr("3(x+1)")(1), 6, 1e-12);
  near(compileExpr("sqrt(x) + |x - 5|")(4), 3, 1e-12);
  near(compileExpr("2sin(pi x / 2)")(1), 2, 1e-12);
  near(compileExpr("x²")(5), 25, 1e-12);
  assert.throws(() => compileExpr("alert(1)"));
  assert.throws(() => compileExpr("x +"));
});

test("statements split on lines and semicolons, not inside quotes", () => {
  assert.deepEqual(splitStatements('point A (0,0); point B (1,1)\ntext (0,0) "a; b"'), [
    "point A (0,0)",
    "point B (1,1)",
    'text (0,0) "a; b"',
  ]);
});

test("angles, right angles, ticks, highlight", () => {
  const r = draw("point A (5,0); point B (0,0); point C (3,4)\nsegment BA; segment BC highlight\nangle ABC x\nticks BA 2");
  assert.ok(r.ok, r.error);
  assert.match(r.svg, / A[\d.]+ [\d.]+ 0 0 [01] /); // arc
  assert.match(r.svg, />x<\/text>/);
  assert.match(r.svg, /stroke='#ffb86b'/);
  const right = draw("point A (4,0); point B (0,0); point C (0,3); polygon ABC; right ABC");
  assert.ok(right.ok, right.error);
});

test("helpful errors", () => {
  assert.match(draw("").error, /empty/);
  assert.match(draw("hexagon ABCDEF").error, /unknown statement/);
  assert.match(draw("segment AB").error, /point A isn't defined/);
  assert.match(draw("point A (1)").error, /like \(2, -3\)/);
  assert.match(draw("circle O").error, /radius/);
  assert.match(draw("curve y = 2^").error, /ends too early/);
});

test("text is escaped", () => {
  const r = draw('point A (0,0) label="<script>"\ntext (1,1) "a & b"');
  assert.doesNotMatch(r.svg, /<script>/);
  assert.match(r.svg, /a &amp; b/);
});
