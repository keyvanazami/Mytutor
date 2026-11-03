// Tests for frontend/page-detect.js: finding the page in an overhead
// photo and deciding which way is up. Synthetic greyscale images stand in
// for camera frames; the browser glue (canvas warp) is in paper-capture.js.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  PageOrienter,
  convexHull,
  detectPage,
  orderCorners,
  polygonArea,
  quadSize,
  reduceToQuad,
  rotateGrey,
  textOrientation,
} from "../frontend/page-detect.js";

// Point-in-convex-polygon (screen coordinates).
function inside(poly, x, y) {
  let sign = 0;
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i];
    const b = poly[(i + 1) % poly.length];
    const c = Math.sign((b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x));
    if (!c) continue;
    if (!sign) sign = c;
    else if (c !== sign) return false;
  }
  return true;
}

// Dark desk with a bright quad on it.
function deskWithPage(w, h, corners, { desk = 50, paper = 220 } = {}) {
  const g = new Uint8Array(w * h).fill(desk);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (inside(corners, x + 0.5, y + 0.5)) g[y * w + x] = paper;
  return g;
}

// An upright "worksheet": lines that start at a common left margin with
// ragged right ends; each word has an x-height body and some ascenders.
function worksheet(w = 300, h = 400) {
  const g = new Uint8Array(w * h).fill(235);
  const ends = [0.8, 0.55, 0.7, 0.4, 0.75, 0.5, 0.65, 0.35, 0.85, 0.6];
  ends.forEach((end, i) => {
    const top = 30 + i * 34;
    for (let x = 30; x < w * end; x++) {
      const inWord = x % 26 < 20;
      if (!inWord) continue;
      for (let y = top + 6; y < top + 14; y++) if (x % 3) g[y * w + x] = 30; // body
      if (x % 9 === 0) for (let y = top; y < top + 6; y++) g[y * w + x] = 30; // ascender
      if (x % 31 === 0) for (let y = top + 14; y < top + 17; y++) g[y * w + x] = 30; // rarer descender
    }
  });
  return g;
}

test("detectPage finds a tilted page and orders its corners", () => {
  const w = 360;
  const h = 203;
  const quad = [
    { x: 110, y: 20 },
    { x: 260, y: 35 },
    { x: 245, y: 185 },
    { x: 95, y: 170 },
  ];
  const r = detectPage(deskWithPage(w, h, quad), w, h);
  assert.ok(r.corners, r.reason);
  assert.equal(r.fills, false);
  r.corners.forEach((p, i) => {
    assert.ok(Math.hypot(p.x - quad[i].x, p.y - quad[i].y) < 4, `corner ${i}: ${JSON.stringify(p)}`);
  });
});

test("detectPage ignores a hand that is nearly as bright as the paper", () => {
  const w = 360;
  const h = 240;
  const quad = [
    { x: 100, y: 20 },
    { x: 260, y: 20 },
    { x: 260, y: 220 },
    { x: 100, y: 220 },
  ];
  const g = deskWithPage(w, h, quad);
  // A mid-grey "hand" over the page's right edge, spilling onto the desk.
  for (let y = 150; y < 200; y++) for (let x = 230; x < 330; x++) g[y * w + x] = 150;
  const r = detectPage(g, w, h);
  assert.ok(r.corners, r.reason);
  const size = quadSize(r.corners);
  assert.ok(Math.abs(size.width - 160) < 10, `width ${size.width}`);
  assert.ok(Math.abs(size.height - 200) < 10, `height ${size.height}`);
});

test("detectPage reports a page that fills the frame, and gives up on a blank photo", () => {
  const w = 200;
  const h = 150;
  const full = deskWithPage(w, h, [
    { x: 2, y: 2 },
    { x: 198, y: 2 },
    { x: 198, y: 148 },
    { x: 2, y: 148 },
  ]);
  assert.equal(detectPage(full, w, h).fills, true);
  assert.equal(detectPage(new Uint8Array(w * h).fill(120), w, h).corners, null);
});

test("reduceToQuad restores a corner clipped off by the frame edge", () => {
  // A square with its top-right corner cut off: five vertices.
  const pent = convexHull([
    { x: 0, y: 0 },
    { x: 80, y: 0 },
    { x: 100, y: 20 },
    { x: 100, y: 100 },
    { x: 0, y: 100 },
  ]);
  const quad = orderCorners(reduceToQuad(pent));
  assert.ok(Math.abs(polygonArea(quad) - 10000) < 1);
  assert.deepEqual(
    quad.map((p) => [Math.round(p.x) + 0, Math.round(p.y) + 0]),
    [
      [0, 0],
      [100, 0],
      [100, 100],
      [0, 100],
    ],
  );
});

test("rotateGrey turns clockwise", () => {
  // 2x1 image [a b] turned 90° clockwise is a 1x2 column [a; b].
  const r = rotateGrey(Uint8Array.from([1, 2]), 2, 1, 90);
  assert.deepEqual([r.width, r.height, ...r.data], [1, 2, 1, 2]);
  const u = rotateGrey(Uint8Array.from([1, 2, 3, 4]), 2, 2, 180);
  assert.deepEqual([...u.data], [4, 3, 2, 1]);
});

test("textOrientation works out how far to turn the page", () => {
  const w = 300;
  const h = 400;
  const page = worksheet(w, h);
  for (const shown of [0, 90, 180, 270]) {
    // The camera sees the page turned `shown` clockwise; undo it.
    const r = rotateGrey(page, w, h, shown);
    const o = textOrientation(r.data, r.width, r.height);
    assert.equal(o.turn, (360 - shown) % 360, `page shown at ${shown}°`);
    assert.ok(o.sideways > 0.25 && o.updown > 0.12, JSON.stringify(o));
  }
});

test("textOrientation has no opinion on a blank page", () => {
  assert.equal(textOrientation(new Uint8Array(200 * 200).fill(230), 200, 200).turn, null);
});

test("PageOrienter trusts the first confident reading, then wants two in a row", () => {
  const o = new PageOrienter({ turn: 180 });
  const sure = (turn) => ({ turn, sideways: 1, updown: 0.5 });
  assert.equal(o.update(sure(0)), 0);
  assert.equal(o.update(sure(180)), 0, "one odd reading is ignored");
  assert.equal(o.update(sure(0)), 0);
  assert.equal(o.update(sure(90)), 0);
  assert.equal(o.update(sure(90)), 90, "two in a row switch it");
  // Unsure up/down keeps the current one; unsure sideways changes nothing.
  assert.equal(o.update({ turn: 270, sideways: 1, updown: 0.01 }), 90);
  assert.equal(o.update({ turn: 0, sideways: 0.05, updown: 0.9 }), 90);
  assert.equal(o.update({ turn: null }), 90);
});

test("PageOrienter lock wins until unlocked", () => {
  const o = new PageOrienter();
  o.lock(450);
  assert.equal(o.turn, 90);
  assert.equal(o.update({ turn: 0, sideways: 2, updown: 1 }), 90);
  o.unlock();
  o.update({ turn: 0, sideways: 2, updown: 1 });
  assert.equal(o.update({ turn: 0, sideways: 2, updown: 1 }), 0);
});
