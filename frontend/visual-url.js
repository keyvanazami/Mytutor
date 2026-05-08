// Tiny pure helper extracted so node:test can import it without the rest of
// app.js (which depends on browser globals like `document` and absolute-path
// module specifiers that only the static-served browser context resolves).
//
// Maps a paragraph index (0-based) to the URL path of its generated JS
// module, as emitted by `scripts/generate-visuals.js`. The static server
// roots `frontend/` so the URL drops that prefix.

export function visualUrlForIndex(i) {
  if (typeof i !== "number" || !Number.isInteger(i) || i < 0) {
    throw new RangeError(`visualUrlForIndex: expected non-negative integer, got ${i}`);
  }
  const idx = String(i).padStart(2, "0");
  return `visuals/paragraph-${idx}.js`;
}
