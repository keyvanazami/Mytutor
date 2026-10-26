// Tests for frontend/manipulatives.js: showManipulative values -> SVG.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  MANIPULATIVE_KINDS,
  MANIPULATIVE_VARIANTS,
  buildManipulative,
  parseBaseTen,
  parseNumberLine,
  parsePolynomial,
} from "../frontend/manipulatives.js";

const count = (svg, re) => (svg.match(re) || []).length;
const build = (kind, value, variant) => buildManipulative({ kind, value, variant });

test("every kind draws a single svg the board accepts", () => {
  const samples = {
    algebra_tiles: "x^2 + 3x - 2",
    base_ten: "347",
    fraction_bars: "1/2, 3/4",
    fraction_circles: "2/3",
    counters: "5, -3",
    number_line: "-5..5; points -1",
    balance: "2x + 3 = 7",
    ten_frame: "8 + 5",
    area_model: "23 x 14",
  };
  assert.deepEqual(Object.keys(samples).sort(), [...MANIPULATIVE_KINDS].sort());
  for (const [kind, value] of Object.entries(samples)) {
    const r = build(kind, value);
    assert.equal(r.ok, true, `${kind}: ${r.error}`);
    assert.match(r.svg, /^<svg[\s>]/);
    assert.equal(count(r.svg, /<svg/g), 1);
    assert.doesNotMatch(r.svg, /<script|NaN|undefined/);
  }
});

test("kinds and variants match the tool declaration in tutor_mode.py", () => {
  const py = readFileSync(new URL("../python_backend/tutor_mode.py", import.meta.url), "utf8");
  const tuple = (name) => [...py.match(new RegExp(`${name} = \\(([^)]*)\\)`))[1].matchAll(/"([a-z_]+)"/g)].map((m) => m[1]);
  assert.deepEqual(tuple("MANIPULATIVE_KINDS"), [...MANIPULATIVE_KINDS]);
  assert.deepEqual(tuple("MANIPULATIVE_VARIANTS"), [...MANIPULATIVE_VARIANTS]);
});

test("polynomials parse into tile counts", () => {
  assert.deepEqual(parsePolynomial("x^2 + 3x - 2"), { a: 1, b: 3, c: -2 });
  assert.deepEqual(parsePolynomial("-2x² − x + 4"), { a: -2, b: -1, c: 4 });
  assert.deepEqual(parsePolynomial("5"), { a: 0, b: 0, c: 5 });
  assert.throws(() => parsePolynomial("3y + 1"));
  assert.throws(() => parsePolynomial("x 3"));
  assert.throws(() => parsePolynomial("40x"));
});

test("algebra tiles draw one tile per unit, negatives red", () => {
  const r = build("algebra_tiles", "x^2 + 2x - 3");
  assert.equal(count(r.svg, /<rect /g), 1 + 2 + 3);
  assert.equal(count(r.svg, /#ff7b72/g), 3);
  const mat = build("algebra_tiles", "2x + 1 = 7");
  assert.equal(count(mat.svg, /<rect /g), 2 + 1 + 7);
});

test("factored rectangle: sides plus product tiles, or only the frame", () => {
  const full = build("algebra_tiles", "(x+2)(x+3)");
  // sides 3 + 4, inside 3 x 4
  assert.equal(count(full.svg, /<rect /g), 3 + 4 + 12);
  assert.equal(count(full.svg, />x²</g), 1);
  const frame = build("algebra_tiles", "(x+2)(x+3)", "frame_only");
  assert.equal(count(frame.svg, />x²</g), 0);
  assert.match(frame.svg, />\?</);
  assert.equal(build("algebra_tiles", "(x^2+1)(x+1)").ok, false);
});

test("base-ten blocks, including regrouping counts", () => {
  assert.deepEqual(parseBaseTen("1347"), { 1000: 1, 100: 3, 10: 4, 1: 7 });
  assert.deepEqual(parseBaseTen("2 hundreds 13 tens 5 ones"), { 1000: 0, 100: 2, 10: 13, 1: 5 });
  assert.equal(build("base_ten", "47 + 38").ok, true);
  assert.equal(build("base_ten", "12345").ok, false);
  assert.equal(build("base_ten", "3 bananas").ok, false);
});

test("fractions shade the right number of parts", () => {
  const r = build("fraction_bars", "3/4");
  assert.equal(count(r.svg, /fill='#ffd866'/g), 3);
  assert.equal(count(r.svg, /fill='none'/g), 1);
  const improper = build("fraction_bars", "7/4");
  assert.equal(count(improper.svg, /fill='#ffd866'/g), 7);
  assert.equal(build("fraction_circles", "1 1/2").ok, true);
  assert.equal(build("fraction_bars", "1/50").ok, false);
});

test("counters and zero pairs", () => {
  const r = build("counters", "5 + (-3)", "zero_pairs");
  assert.equal(count(r.svg, /<circle /g), 8);
  assert.equal(count(r.svg, /class='pulse'/g), 3);
  assert.equal(count(build("counters", "5, -3").svg, /class='pulse'/g), 0);
});

test("number lines: ranges, fraction steps, points and jumps", () => {
  const nl = parseNumberLine("-5..5; points -1, 3; jumps from 2: +3, -4");
  assert.deepEqual([nl.lo, nl.hi, nl.points, nl.jumps], [-5, 5, [-1, 3], { from: 2, list: [3, -4] }]);
  const frac = build("number_line", "0..2 step 1/4; points 3/4");
  assert.equal(frac.ok, true);
  assert.match(frac.svg, />3\/4</);
  assert.equal(build("number_line", "0..10; jumps from 8: +5").ok, false); // lands outside
  assert.equal(build("number_line", "0..1000").ok, false); // too many ticks
});

test("balance, ten frame and area model", () => {
  assert.equal(build("balance", "2x - 3 = 7").ok, false); // negatives go on tiles
  assert.equal(count(build("ten_frame", "8 + 5").svg, /<circle /g), 13);
  const hidden = build("area_model", "23 x 14");
  assert.doesNotMatch(hidden.svg, />200</);
  assert.match(build("area_model", "23 x 14", "show_products").svg, />200</);
});

test("bad args come back as errors, not exceptions", () => {
  assert.equal(build("abacus", "3").ok, false);
  assert.equal(build("counters", "").ok, false);
  assert.equal(build("counters", "3", "sparkles").ok, false);
  assert.equal(buildManipulative(undefined).ok, false);
  // Caption text is escaped by the board; values never reach the svg raw.
  const r = build("fraction_bars", "1/2");
  assert.doesNotMatch(r.svg, /<img|onload/);
});
