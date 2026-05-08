// Tests for the URL helper that maps a paragraph index to its generated JS
// module path, plus a contract test that verifies a sample generated
// module satisfies the shape every paragraph-NN.js must satisfy. Pure
// logic test — no DOM, no fetch, no network.

import { test } from "node:test";
import assert from "node:assert/strict";
import { visualUrlForIndex } from "../frontend/visual-url.js";

test("visualUrlForIndex zero-pads single-digit indices", () => {
  assert.equal(visualUrlForIndex(0), "visuals/paragraph-00.js");
  assert.equal(visualUrlForIndex(1), "visuals/paragraph-01.js");
  assert.equal(visualUrlForIndex(9), "visuals/paragraph-09.js");
});

test("visualUrlForIndex preserves 2+ digit indices", () => {
  assert.equal(visualUrlForIndex(10), "visuals/paragraph-10.js");
  assert.equal(visualUrlForIndex(42), "visuals/paragraph-42.js");
});

test("visualUrlForIndex rejects non-integer / negative input", () => {
  assert.throws(() => visualUrlForIndex(-1), RangeError);
  assert.throws(() => visualUrlForIndex(1.5), RangeError);
  assert.throws(() => visualUrlForIndex("0"), RangeError);
  assert.throws(() => visualUrlForIndex(null), RangeError);
  assert.throws(() => visualUrlForIndex(undefined), RangeError);
});

test("visualUrlForIndex output matches the on-disk filename pattern from generate-visuals.js", () => {
  // The generator writes `frontend/visuals/paragraph-<NN>.js`. The frontend
  // is served with `frontend/` as the static root, so the URL path drops the
  // `frontend/` prefix. This invariant must hold for the visuals to load.
  for (let i = 0; i < 5; i++) {
    const url = visualUrlForIndex(i);
    assert.match(url, /^visuals\/paragraph-\d{2}\.js$/);
  }
});

// Contract test: every generated module must `export function init(container)`
// such that calling init with a container does not throw and returns either
// undefined or a function (the cleanup). We don't try to test the actual
// generated modules — they may use SVG namespaces or DOM APIs we can't fake
// here. We verify the contract via a hand-written fixture that demonstrates
// the shape we expect Gemini to produce.
test("sample visual module satisfies the init/cleanup contract", async () => {
  const mod = await import("./fixtures/sample-visual.js");
  assert.equal(
    typeof mod.init,
    "function",
    "module must export `init` as a function",
  );

  // Build a fake container with just enough surface for trivial DOM ops.
  // Generated modules are forbidden from touching document.body/window, so
  // anything they need must be reachable via the container we pass in.
  const fakeContainer = {
    innerHTML: "",
    appendChild() {},
    removeChild() {},
    addEventListener() {},
    removeEventListener() {},
  };

  let cleanup;
  assert.doesNotThrow(() => {
    cleanup = mod.init(fakeContainer);
  });

  // init may return undefined (no cleanup needed) or a function.
  assert.ok(
    cleanup === undefined || typeof cleanup === "function",
    `init must return undefined or a function, got ${typeof cleanup}`,
  );

  // If it returned a cleanup, calling it must not throw.
  if (typeof cleanup === "function") {
    assert.doesNotThrow(() => cleanup());
  }
});
