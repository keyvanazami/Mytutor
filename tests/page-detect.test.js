// Tests for frontend/page-detect.js: finding the page in an overhead
// photo and deciding which way is up. Synthetic greyscale images stand in
// for camera frames; the browser glue (canvas warp) is in paper-capture.js.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  PageOrienter,
  PageTracker,
  quadDistance,
  convexHull,
  detectPage,
  orderCorners,
  polygonArea,
  quadSize,
  reduceToQuad,
  rotateGrey,
  textOrientation,
  marginOrientation,
  ORIENT_DEFAULTS,
} from "../frontend/page-detect.js";
import { warpPage } from "../frontend/paper-capture.js";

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

// Overhead photo (RGBA) of the worksheet twisted `deg` clockwise on a
// dark desk.
function twistedPhoto(page, pw, ph, deg, w = 480, h = 360) {
  const a = (deg * Math.PI) / 180;
  const [c, s] = [Math.cos(a), Math.sin(a)];
  const rgba = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const dx = x + 0.5 - w / 2;
      const dy = y + 0.5 - h / 2;
      const u = Math.floor(c * dx + s * dy + pw / 2);
      const v = Math.floor(-s * dx + c * dy + ph / 2);
      const g = u >= 0 && v >= 0 && u < pw && v < ph ? page[v * pw + u] : 50;
      rgba.set([g, g, g, 255], (y * w + x) * 4);
    }
  }
  return { data: rgba, width: w, height: h };
}

// detect + flatten + turn, like straightenFrame; returns the upright
// greyscale page.
function straighten(photo, orienter, { peek = false } = {}) {
  const { data, width, height } = photo;
  const grey = new Uint8Array(width * height).map((_, i) => data[i * 4]);
  const hit = detectPage(grey, width, height);
  assert.ok(hit.corners, hit.reason);
  const { width: w, height: h } = quadSize(hit.corners);
  const [fw, fh] = [Math.round(w), Math.round(h)];
  const flat = warpPage(photo, hit.corners, fw, fh);
  const fgrey = new Uint8Array(fw * fh).map((_, i) => flat[i * 4]);
  orienter.align(hit.corners);
  const turn = peek && (orienter.locked || orienter.trusted) ? orienter.turn : orienter.update(textOrientation(fgrey, fw, fh));
  return rotateGrey(fgrey, fw, fh, turn);
}

// Fraction of pixels that match the original worksheet.
function matches(up, page, pw, ph) {
  assert.ok(Math.abs(up.width / up.height - pw / ph) < 0.05, `shape ${up.width}x${up.height}`);
  let same = 0;
  let n = 0;
  for (let y = 0; y < up.height; y += 3) {
    for (let x = 0; x < up.width; x += 3) {
      const ref = page[Math.floor((y * ph) / up.height) * pw + Math.floor((x * pw) / up.width)];
      same += Math.abs(up.data[y * up.width + x] - ref) < 100 ? 1 : 0;
      n++;
    }
  }
  return same / n;
}

test("a page twisted past 45 degrees mid-session stays upright on the next photo", () => {
  const [pw, ph] = [240, 320];
  const page = worksheet(pw, ph);
  const at40 = twistedPhoto(page, pw, ph, 40);
  const at50 = twistedPhoto(page, pw, ph, 50);
  for (const peek of [false, true]) {
    const o = new PageOrienter();
    assert.ok(matches(straighten(at40, o), page, pw, ph) > 0.9, "upright at 40");
    assert.ok(matches(straighten(at50, o, { peek }), page, pw, ph) > 0.9, `upright at 50 (peek ${peek})`);
    assert.ok(matches(straighten(at40, o, { peek }), page, pw, ph) > 0.9, `back at 40 (peek ${peek})`);
  }
  // A manual turn is kept in desk terms too: lock the page upside down
  // at 40 and it is still upside down at 50.
  const o = new PageOrienter();
  straighten(at40, o);
  o.lock(180);
  const flipped = straighten(at50, o, { peek: true });
  assert.ok(matches(rotateGrey(flipped.data, flipped.width, flipped.height, 180), page, pw, ph) > 0.9, "lock kept at 50");
});

test("PageOrienter.align leaves the turn alone for a plain photo", () => {
  const o = new PageOrienter();
  o.update({ turn: 90, sideways: 1, updown: 1 });
  assert.equal(o.align(null), 90);
  assert.equal(o.facing, null);
});

test("PageOrienter: a confident reading that agrees settles the starting guess", () => {
  const o = new PageOrienter({ turn: 180 });
  const sure = (turn) => ({ turn, sideways: 1, updown: 0.5 });
  assert.equal(o.update(sure(180)), 180);
  assert.equal(o.trusted, true);
  // So a single odd reading (a hand over the page) no longer flips it.
  assert.equal(o.update(sure(0)), 180);
  assert.equal(o.update(sure(180)), 180);
});

// ---------- PageTracker ----------

const quad = (x, y, w = 400, h = 500) => [
  { x, y },
  { x: x + w, y },
  { x: x + w, y: y + h },
  { x, y: y + h },
];
const DIAG = Math.hypot(1280, 720);

test("quadDistance matches corners whichever one comes first", () => {
  const a = quad(100, 100);
  const b = [a[1], a[2], a[3], a[0]];
  assert.deepEqual(quadDistance(a, b), { dist: 0, shift: 3 });
});

test("PageTracker holds the outline through small wobbles and a swapped top-left", () => {
  const t = new PageTracker();
  const first = quad(100, 100);
  assert.deepEqual(t.update(first, DIAG).corners, first);
  // Jitter of a few pixels: exactly the same outline comes back.
  assert.equal(t.update(quad(108, 95), DIAG).corners, first);
  // Same page, corners listed from another starting corner (page near 45 degrees).
  const q = quad(104, 102);
  assert.equal(t.update([q[2], q[3], q[0], q[1]], DIAG).corners, first);
});

test("PageTracker moves to a new outline only after it shows up a few frames running", () => {
  const t = new PageTracker({ switchAfter: 3 });
  const first = quad(100, 100);
  t.update(first, DIAG);
  // One odd frame (a hand), then back: never used.
  assert.equal(t.update(quad(300, 50, 600, 600), DIAG).corners, first);
  assert.equal(t.update(quad(102, 101), DIAG).corners, first);
  // The page really moved: held for two frames, used on the third,
  // keeping the old corner order.
  const moved = quad(500, 150);
  const listed = [moved[1], moved[2], moved[3], moved[0]];
  assert.equal(t.update(listed, DIAG).corners, first);
  assert.equal(t.update(listed, DIAG).corners, first);
  const r = t.update(listed, DIAG);
  assert.equal(r.changed, true);
  assert.deepEqual(r.corners, moved);
});

test("PageTracker keeps the outline through missed frames, then lets go", () => {
  const t = new PageTracker({ loseAfter: 3 });
  const first = quad(100, 100);
  t.update(first, DIAG);
  assert.equal(t.update(null, DIAG).corners, first);
  assert.equal(t.update(null, DIAG).corners, first);
  assert.equal(t.update(null, DIAG).corners, null);
  // A found page after that is used at once.
  assert.deepEqual(t.update(quad(200, 200), DIAG).corners, quad(200, 200));
});

// Pale veined desk (marble-like): bright, but blotchy where paper is plain.
function marbleDesk(w, h) {
  const g = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const vein = Math.sin(x * 0.9 + Math.sin(y * 0.7) * 3) * Math.sin(y * 1.3 + x * 0.2);
      g[y * w + x] = 200 + Math.round(vein * 40);
    }
  }
  return g;
}

test("on a pale veined desk the smooth paper is found, not desk plus page", () => {
  const w = 360;
  const h = 240;
  const g = marbleDesk(w, h);
  // dark floor round the desk, so brightness alone sees desk + page as one blob
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (x < 30 || x > 330 || y < 20 || y > 220) g[y * w + x] = 40;
  const page = [
    { x: 100, y: 40 },
    { x: 270, y: 55 },
    { x: 260, y: 205 },
    { x: 90, y: 190 },
  ];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (inside(page, x + 0.5, y + 0.5)) g[y * w + x] = 235;
  const r = detectPage(g, w, h);
  assert.ok(r.corners, r.reason);
  r.corners.forEach((p, i) => {
    assert.ok(Math.hypot(p.x - page[i].x, p.y - page[i].y) < 8, `corner ${i}: ${JSON.stringify(p)}`);
  });
});

test("a page running off the photo is still found, marked clipped", () => {
  const w = 360;
  const h = 240;
  const g = marbleDesk(w, h);
  // the right part of the page is out of view
  const page = [
    { x: 150, y: 40 },
    { x: 420, y: 60 },
    { x: 410, y: 210 },
    { x: 140, y: 195 },
  ];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (inside(page, x + 0.5, y + 0.5)) g[y * w + x] = 235;
  const r = detectPage(g, w, h);
  assert.ok(r.corners, r.reason);
  assert.equal(r.clipped, true);
  assert.equal(r.fills, false);
  // left corners are the page's own
  assert.ok(Math.hypot(r.corners[0].x - 150, r.corners[0].y - 40) < 8, JSON.stringify(r.corners[0]));
  assert.ok(Math.hypot(r.corners[3].x - 140, r.corners[3].y - 195) < 8, JSON.stringify(r.corners[3]));
});

test("warpPage leaves the part of a page that is off the photo blank", () => {
  const sw = 20;
  const sh = 20;
  const data = new Uint8ClampedArray(sw * sh * 4).fill(100);
  // page corners: the right half lies beyond the photo
  const corners = [
    { x: 0, y: 0 },
    { x: 40, y: 0 },
    { x: 40, y: 20 },
    { x: 0, y: 20 },
  ];
  const out = warpPage({ data, width: sw, height: sh }, corners, 40, 20);
  assert.equal(out[(10 * 40 + 5) * 4], 100); // in view: the photo
  assert.equal(out[(10 * 40 + 35) * 4], 255); // off the photo: blank
});

test("a blank ruled page is turned so its lines run across", () => {
  const w = 300;
  const h = 400;
  const g = new Uint8Array(w * h).fill(225);
  for (let y = 40; y < h - 20; y += 18) for (let x = 0; x < w; x++) g[y * w + x] = 190; // faint rules
  assert.equal(textOrientation(g, w, h).turn % 180, 0);
  const side = rotateGrey(g, w, h, 90);
  const r = textOrientation(side.data, side.width, side.height);
  assert.equal(r.turn % 180, 90);
  assert.ok(r.sideways >= ORIENT_DEFAULTS.minSideways, String(r.sideways));
  // No rules, no writing: no answer.
  assert.equal(textOrientation(new Uint8Array(w * h).fill(225), w, h).turn, null);
});

test("the red margin line of ruled paper says which way is up", () => {
  const w = 300;
  const h = 400;
  const rgba = new Uint8Array(w * h * 4);
  for (let i = 0; i < w * h; i++) rgba.set([235, 228, 222, 255], i * 4); // warm paper
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (y % 18 === 0) rgba.set([175, 190, 215, 255], (y * w + x) * 4); // blue rules
      if (x === 50 || x === 51) rgba.set([235, 170, 175, 255], (y * w + x) * 4); // pink margin
    }
  }
  const turned = (t) => {
    const W = t % 180 ? h : w;
    const H = t % 180 ? w : h;
    const out = new Uint8Array(W * H * 4);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const [X, Y] = t === 90 ? [h - 1 - y, x] : t === 180 ? [w - 1 - x, h - 1 - y] : t === 270 ? [y, w - 1 - x] : [x, y];
        out.set(rgba.subarray((y * w + x) * 4, (y * w + x) * 4 + 4), (Y * W + X) * 4);
      }
    }
    return { data: out, w: W, h: H };
  };
  for (const t of [0, 90, 180, 270]) {
    const p = turned(t);
    const m = marginOrientation(p.data, p.w, p.h);
    assert.equal(m.turn, (360 - t) % 360, `page turned ${t}`);
    assert.equal(m.margin, true);
  }
  // No margin (plain or printed paper): no answer.
  const plain = new Uint8Array(w * h * 4).fill(230);
  assert.equal(marginOrientation(plain, w, h).turn, null);
});
