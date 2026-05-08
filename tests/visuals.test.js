// Tests for the URL helper that maps a paragraph index to its generated SVG
// path. Pure logic test — no DOM, no fetch, no network.

import { test } from "node:test";
import assert from "node:assert/strict";
import { visualUrlForIndex } from "../frontend/visual-url.js";

test("visualUrlForIndex zero-pads single-digit indices", () => {
  assert.equal(visualUrlForIndex(0), "visuals/paragraph-00.svg");
  assert.equal(visualUrlForIndex(1), "visuals/paragraph-01.svg");
  assert.equal(visualUrlForIndex(9), "visuals/paragraph-09.svg");
});

test("visualUrlForIndex preserves 2+ digit indices", () => {
  assert.equal(visualUrlForIndex(10), "visuals/paragraph-10.svg");
  assert.equal(visualUrlForIndex(42), "visuals/paragraph-42.svg");
});

test("visualUrlForIndex rejects non-integer / negative input", () => {
  assert.throws(() => visualUrlForIndex(-1), RangeError);
  assert.throws(() => visualUrlForIndex(1.5), RangeError);
  assert.throws(() => visualUrlForIndex("0"), RangeError);
  assert.throws(() => visualUrlForIndex(null), RangeError);
  assert.throws(() => visualUrlForIndex(undefined), RangeError);
});

test("visualUrlForIndex output matches the on-disk filename pattern from generate-visuals.js", () => {
  // The generator writes `frontend/visuals/paragraph-<NN>.svg`. The frontend
  // is served with `frontend/` as the static root, so the URL path drops the
  // `frontend/` prefix. This invariant must hold for the visuals to load.
  for (let i = 0; i < 5; i++) {
    const url = visualUrlForIndex(i);
    assert.match(url, /^visuals\/paragraph-\d{2}\.svg$/);
  }
});
