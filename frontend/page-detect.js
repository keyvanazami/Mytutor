// Find the page (or the open workbook) in an overhead camera photo and
// turn it upright, the way scanning apps do:
//
//   1. detectPage: the paper is the big bright shape on a darker desk.
//      Threshold a small greyscale copy (Otsu), keep the largest bright
//      blob, wrap it in a convex hull and boil the hull down to the four
//      corners of a quadrilateral. Checks reject anything that isn't
//      page-shaped, and then the caller just shows the plain photo.
//      A pale desk (white marble) is as bright as paper, so brightness
//      alone can't split them: paper is also smooth where marble is
//      veined. A second candidate keeps the largest bright AND smooth
//      blob (local contrast below smoothMax); a bright outline much bigger
//      than that blob has desk in it and is dropped. The smooth blob may
//      run off the photo (only part of the page in view): the part in
//      view is flattened and the rest comes out blank.
//   2. The caller flattens that quad with warpPage (paper-capture.js).
//   3. textOrientation: on the flattened page, written lines run
//      left-right, so the row profile of the ink is stripier than the
//      column profile (sideways or not). Up or down comes from two habits
//      of writing: lines start at a common left margin with a ragged
//      right end, and tall letters (b d h k l t, capitals) stick up more
//      often than g j p q y hang down.
//   4. PageOrienter keeps the answer steady: the camera sits on a stand,
//      so one confident reading is trusted and a change needs two in a
//      row. A manual turn locks it.
//
// Everything here works on plain arrays so it runs in node tests;
// PaperCamera (paper-capture.js) feeds it canvas pixels.

// Long side of the small copy the detector works on.
export const DETECT_SIDE = 360;
// Long side of the small copy the orientation check works on.
export const ORIENT_SIDE = 480;

// ---------- Greyscale helpers ----------

export function rgbaToGrey(rgba, width, height) {
  const grey = new Uint8Array(width * height);
  for (let i = 0; i < grey.length; i++) {
    grey[i] = (rgba[i * 4] * 77 + rgba[i * 4 + 1] * 150 + rgba[i * 4 + 2] * 29) >> 8;
  }
  return grey;
}

// Area-average downscale of a greyscale image to dw x dh.
export function resizeGrey(src, sw, sh, dw, dh) {
  const out = new Uint8Array(dw * dh);
  const fx = sw / dw;
  const fy = sh / dh;
  for (let y = 0; y < dh; y++) {
    const y0 = Math.floor(y * fy);
    const y1 = Math.max(y0 + 1, Math.min(sh, Math.floor((y + 1) * fy)));
    for (let x = 0; x < dw; x++) {
      const x0 = Math.floor(x * fx);
      const x1 = Math.max(x0 + 1, Math.min(sw, Math.floor((x + 1) * fx)));
      let sum = 0;
      for (let yy = y0; yy < y1; yy++) {
        const row = yy * sw;
        for (let xx = x0; xx < x1; xx++) sum += src[row + xx];
      }
      out[y * dw + x] = Math.round(sum / ((y1 - y0) * (x1 - x0)));
    }
  }
  return out;
}

// Size that fits within `side` on the long edge, never upscaling.
export function smallSize(width, height, side) {
  const s = Math.min(1, side / Math.max(width, height));
  return { width: Math.max(1, Math.round(width * s)), height: Math.max(1, Math.round(height * s)) };
}

// Clockwise rotation of a greyscale (or mask) image by 0/90/180/270.
export function rotateGrey(src, w, h, turn) {
  const t = ((turn % 360) + 360) % 360;
  if (t === 0) return { data: src, width: w, height: h };
  const ow = t === 180 ? w : h;
  const oh = t === 180 ? h : w;
  const out = new src.constructor(w * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      let nx, ny;
      if (t === 90) [nx, ny] = [h - 1 - y, x];
      else if (t === 180) [nx, ny] = [w - 1 - x, h - 1 - y];
      else [nx, ny] = [y, w - 1 - x];
      out[ny * ow + nx] = src[y * w + x];
    }
  }
  return { data: out, width: ow, height: oh };
}

// Summed-area table (width+1 x height+1) for fast box means.
function integral(grey, w, h) {
  const S = new Float64Array((w + 1) * (h + 1));
  for (let y = 0; y < h; y++) {
    let row = 0;
    for (let x = 0; x < w; x++) {
      row += grey[y * w + x];
      S[(y + 1) * (w + 1) + x + 1] = S[y * (w + 1) + x + 1] + row;
    }
  }
  return S;
}

function boxMean(S, w, h, x, y, r) {
  const x0 = Math.max(0, x - r);
  const y0 = Math.max(0, y - r);
  const x1 = Math.min(w, x + r + 1);
  const y1 = Math.min(h, y + r + 1);
  const W = w + 1;
  const sum = S[y1 * W + x1] - S[y0 * W + x1] - S[y1 * W + x0] + S[y0 * W + x0];
  return sum / ((x1 - x0) * (y1 - y0));
}

export function boxBlur(grey, w, h, r) {
  const S = integral(grey, w, h);
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) out[y * w + x] = boxMean(S, w, h, x, y, r);
  return out;
}

// Otsu's threshold: the grey level that best splits the histogram in two.
export function otsu(grey) {
  const hist = new Float64Array(256);
  for (const v of grey) hist[v]++;
  const total = grey.length;
  let sumAll = 0;
  for (let i = 0; i < 256; i++) sumAll += i * hist[i];
  let wB = 0;
  let sumB = 0;
  let best = 0;
  let thr = 128;
  for (let t = 0; t < 256; t++) {
    wB += hist[t];
    if (!wB) continue;
    const wF = total - wB;
    if (!wF) break;
    sumB += t * hist[t];
    const mB = sumB / wB;
    const mF = (sumAll - sumB) / wF;
    const between = wB * wF * (mB - mF) ** 2;
    if (between > best) {
      best = between;
      thr = t;
    }
  }
  return thr;
}

// ---------- Geometry ----------

function cross(o, a, b) {
  return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

// Monotone-chain convex hull, counter-clockwise in maths terms (which is
// clockwise on screen, where y points down).
export function convexHull(points) {
  const pts = [...points].sort((a, b) => a.x - b.x || a.y - b.y);
  if (pts.length < 3) return pts;
  const lower = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper = [];
  for (let i = pts.length - 1; i >= 0; i--) {
    const p = pts[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}

export function polygonArea(poly) {
  let a = 0;
  for (let i = 0; i < poly.length; i++) {
    const p = poly[i];
    const q = poly[(i + 1) % poly.length];
    a += p.x * q.y - q.x * p.y;
  }
  return Math.abs(a) / 2;
}

function lineIntersect(p1, p2, p3, p4) {
  const d = (p1.x - p2.x) * (p3.y - p4.y) - (p1.y - p2.y) * (p3.x - p4.x);
  if (Math.abs(d) < 1e-9) return null;
  const a = p1.x * p2.y - p1.y * p2.x;
  const b = p3.x * p4.y - p3.y * p4.x;
  return {
    x: (a * (p3.x - p4.x) - (p1.x - p2.x) * b) / d,
    y: (a * (p3.y - p4.y) - (p1.y - p2.y) * b) / d,
  };
}

// Boil a convex polygon down to 4 corners. Each step does whichever is
// cheapest in area: drop a vertex (cuts a sliver off), or drop a short
// edge by extending its two neighbours until they meet (adds a sliver;
// this restores a page corner that the frame edge or a thumb clipped).
export function reduceToQuad(hull) {
  let poly = hull.map((p) => ({ x: p.x, y: p.y }));
  if (poly.length < 4) return null;
  const sign = Math.sign(cross(poly[0], poly[1], poly[2]) || 1);
  while (poly.length > 4) {
    const n = poly.length;
    let best = null;
    for (let i = 0; i < n; i++) {
      const prev = poly[(i - 1 + n) % n];
      const cur = poly[i];
      const next = poly[(i + 1) % n];
      const cut = Math.abs(cross(prev, cur, next)) / 2;
      if (!best || cut < best.cost) best = { cost: cut, kind: "drop", i };
      // Edge cur -> next, extended from prev->cur and next->after.
      const after = poly[(i + 2) % n];
      const meet = lineIntersect(prev, cur, next, after);
      if (meet && Math.sign(cross(cur, meet, next)) === sign) {
        const add = Math.abs(cross(cur, meet, next)) / 2;
        if (add < best.cost) best = { cost: add, kind: "merge", i, meet };
      }
    }
    if (best.kind === "drop") poly.splice(best.i, 1);
    else {
      const j = (best.i + 1) % n;
      poly[best.i] = best.meet;
      poly.splice(j, 1);
    }
  }
  return poly;
}

// Put 4 corners in page order: top-left, top-right, bottom-right,
// bottom-left (screen coordinates, y down).
export function orderCorners(quad) {
  const cx = quad.reduce((s, p) => s + p.x, 0) / 4;
  const cy = quad.reduce((s, p) => s + p.y, 0) / 4;
  const sorted = [...quad].sort((a, b) => Math.atan2(a.y - cy, a.x - cx) - Math.atan2(b.y - cy, b.x - cx));
  // atan2 order runs clockwise on screen starting from the left; start
  // from the corner nearest the top-left.
  let start = 0;
  let bestSum = Infinity;
  sorted.forEach((p, i) => {
    if (p.x + p.y < bestSum) {
      bestSum = p.x + p.y;
      start = i;
    }
  });
  return [0, 1, 2, 3].map((k) => sorted[(start + k) % 4]);
}

function angleAt(prev, cur, next) {
  const ax = prev.x - cur.x;
  const ay = prev.y - cur.y;
  const bx = next.x - cur.x;
  const by = next.y - cur.y;
  const c = (ax * bx + ay * by) / (Math.hypot(ax, ay) * Math.hypot(bx, by) || 1);
  return (Math.acos(Math.max(-1, Math.min(1, c))) * 180) / Math.PI;
}

// Width and height of the page in source pixels: mean of opposite sides.
export function quadSize(corners) {
  const d = (a, b) => Math.hypot(b.x - a.x, b.y - a.y);
  const [tl, tr, br, bl] = corners;
  return { width: (d(tl, tr) + d(bl, br)) / 2, height: (d(tl, bl) + d(tr, br)) / 2 };
}

// ---------- 1. Find the page ----------

export const DETECT_DEFAULTS = Object.freeze({
  minArea: 0.2, // page must cover at least this much of the frame
  fullArea: 0.9, // ...and above this it fills the frame: nothing to cut
  minFill: 0.82, // bright pixels / quad area: the blob must be quad-shaped
  minAngle: 50, // corner angles (degrees) a flat-ish page can have
  maxAngle: 130,
  maxOutside: 0.08, // corners may sit this far outside the frame (clipped)
  edgeBand: 0.02, // an outline side this close to a frame side is the frame's edge
  smoothR: 3, // local-contrast window radius (pixels of the small copy)
  smoothMax: 6, // grey-level spread that still counts as plain paper
  minPaper: 0.7, // smooth paper / bright outline area below this: the desk joined in
  clipOutside: 0.6, // how far a corner of a part-visible page may sit outside
  smoothFill: 0.7, // like minFill for the smooth blob (ink, rules and edges are holes in it)
  minContrast: 25, // paper vs desk, in grey levels
});

// grey: Uint8Array w x h (a small copy, see DETECT_SIDE). Returns
// { corners, area, fills } with corners in the same pixel coordinates
// in page order, or { corners: null, reason } when nothing page-shaped
// was found.
export function detectPage(grey, w, h, opts = {}) {
  const o = { ...DETECT_DEFAULTS, ...opts };
  const blur = boxBlur(grey, w, h, 1);
  const thr = otsu(blur);
  // Is there a real bright/dark split at all?
  let sumHi = 0;
  let nHi = 0;
  let sumLo = 0;
  let nLo = 0;
  for (const v of blur) {
    if (v > thr) {
      sumHi += v;
      nHi++;
    } else {
      sumLo += v;
      nLo++;
    }
  }
  if (!nHi) return { corners: null, reason: "blank" };
  if (nLo && sumHi / nHi - sumLo / nLo < o.minContrast) {
    return { corners: null, reason: "low contrast" };
  }

  // A hand, a sleeve or a pale desk can be nearly as bright as paper and
  // join the page's blob. Try the split point and two stricter levels
  // between it and the paper's brightness; keep the most page-shaped.
  const hiMean = sumHi / nHi;
  const loMean = nLo ? sumLo / nLo : 0;
  const paper = paperMask(blur, w, h, loMean + 0.5 * (thr - loMean), o);
  // The smooth paper blob: it may run off the photo, and its sides sit a
  // few pixels inside the page's own edges.
  const smooth = pageFromMask((i) => paper[i] === 1, w, h, o, true);
  // Brightness outlines first: their edges are the page's own. Most
  // page-shaped one wins, unless it is much bigger than the smooth paper
  // in it, which means a pale, veined desk joined the page.
  let best = null;
  let firstFail = null;
  for (const k of [0, 0.35, 0.6]) {
    const t = thr + k * (hiMean - thr);
    const r = pageFromMask((i) => blur[i] > t, w, h, o, false);
    if (!r.corners) {
      firstFail ??= r;
      continue;
    }
    if (smooth.corners && smooth.area < o.minPaper * r.area) {
      firstFail ??= { corners: null, reason: "desk joined the page" };
      continue;
    }
    if (!best || r.fill > best.fill + 0.02) best = r;
  }
  if (!best && smooth.corners) best = smooth;
  if (!best) return firstFail;
  return {
    corners: best.corners,
    area: best.area,
    fills: best.area >= o.fullArea && !best.clipped,
    clipped: !!best.clipped,
  };
}

// 1 where the small copy is bright enough and locally plain (paper, its
// faint rules included), 0 on veined marble, wood grain, ink and edges.
export function paperMask(blur, w, h, minGrey, o = DETECT_DEFAULTS) {
  const r = o.smoothR;
  const S = integral(blur, w, h);
  const sq = new Float64Array(w * h);
  for (let i = 0; i < w * h; i++) sq[i] = blur[i] * blur[i];
  const S2 = integral(sq, w, h);
  const out = new Uint8Array(w * h);
  const max2 = o.smoothMax * o.smoothMax;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      if (blur[i] <= minGrey) continue;
      const m = boxMean(S, w, h, x, y, r);
      if (boxMean(S2, w, h, x, y, r) - m * m <= max2) out[i] = 1;
    }
  }
  return out;
}

// Largest blob of pixels where on(i) (4-connected), as page corners.
// The page's own ink makes holes, which the convex hull ignores. With
// clipped, the page may run off the photo (a part-visible page): sides
// along the frame's edge and corners well outside it are allowed.
export function pageFromMask(on, w, h, o, clipped) {
  const frameArea = w * h;
  const labels = new Int32Array(frameArea);
  const stack = new Int32Array(frameArea);
  let bestLabel = 0;
  let bestSize = 0;
  let next = 0;
  for (let i = 0; i < frameArea; i++) {
    if (labels[i] || !on(i)) continue;
    next++;
    let size = 0;
    let sp = 0;
    stack[sp++] = i;
    labels[i] = next;
    while (sp) {
      const p = stack[--sp];
      size++;
      const x = p % w;
      const y = (p - x) / w;
      if (x > 0 && !labels[p - 1] && on(p - 1)) (labels[p - 1] = next), (stack[sp++] = p - 1);
      if (x < w - 1 && !labels[p + 1] && on(p + 1)) (labels[p + 1] = next), (stack[sp++] = p + 1);
      if (y > 0 && !labels[p - w] && on(p - w)) (labels[p - w] = next), (stack[sp++] = p - w);
      if (y < h - 1 && !labels[p + w] && on(p + w)) (labels[p + w] = next), (stack[sp++] = p + w);
    }
    if (size > bestSize) {
      bestSize = size;
      bestLabel = next;
    }
  }
  if (bestSize < o.minArea * frameArea * o.minFill) return { corners: null, reason: "no page" };

  // Row extremes of the blob, as pixel edges, feed the hull.
  const pts = [];
  for (let y = 0; y < h; y++) {
    let lo = -1;
    let hi = -1;
    for (let x = 0; x < w; x++) {
      if (labels[y * w + x] !== bestLabel) continue;
      if (lo < 0) lo = x;
      hi = x;
    }
    if (lo < 0) continue;
    pts.push({ x: lo, y }, { x: hi + 1, y }, { x: lo, y: y + 1 }, { x: hi + 1, y: y + 1 });
  }
  const hull = convexHull(pts);
  const quad = reduceToQuad(hull);
  if (!quad) return { corners: null, reason: "no page" };
  const corners = orderCorners(quad);
  const area = polygonArea(corners);
  if (area < o.minArea * frameArea) return { corners: null, reason: "too small" };
  if (bestSize / area < (clipped ? o.smoothFill : o.minFill)) return { corners: null, reason: "not page-shaped" };
  for (let i = 0; i < 4; i++) {
    const a = angleAt(corners[(i + 3) % 4], corners[i], corners[(i + 1) % 4]);
    if (a < o.minAngle || a > o.maxAngle) return { corners: null, reason: "not page-shaped" };
  }
  const outside = clipped ? o.clipOutside : o.maxOutside;
  const mx = outside * w;
  const my = outside * h;
  if (corners.some((p) => p.x < -mx || p.y < -my || p.x > w + mx || p.y > h + my)) {
    return { corners: null, reason: "page runs off the photo" };
  }
  if (clipped) {
    const cut = corners.some((p) => p.x < 0 || p.y < 0 || p.x > w || p.y > h) || touchesEdge(corners, w, h, o);
    return { corners, area: area / frameArea, fill: bestSize / area, clipped: cut };
  }
  // A side lying along the frame's edge means the bright blob was cut off
  // there: the page runs off the photo, or a pale desk (white marble)
  // joined the page and filled the frame. Its outline is not the page's
  // and changes from frame to frame, which made the page view jump.
  // (A page that fills the frame is reported as such: nothing to cut.)
  if (area < o.fullArea * frameArea && touchesEdge(corners, w, h, o)) {
    return { corners: null, reason: "page runs off the photo" };
  }
  return { corners, area: area / frameArea, fill: bestSize / area };
}

function touchesEdge(corners, w, h, o) {
  const ex = o.edgeBand * w;
  const ey = o.edgeBand * h;
  const alongEdge = (p, q) =>
    (p.x <= ex && q.x <= ex) ||
    (p.x >= w - ex && q.x >= w - ex) ||
    (p.y <= ey && q.y <= ey) ||
    (p.y >= h - ey && q.y >= h - ey);
  return corners.some((p, i) => alongEdge(p, corners[(i + 1) % 4]));
}

// ---------- 3. Which way is up ----------

// Ink mask: pixels clearly darker than their neighbourhood. Leaves out a
// thin border, where page edges and shadows live.
export function inkMask(grey, w, h) {
  const r = Math.max(4, Math.round(Math.min(w, h) / 30));
  const S = integral(grey, w, h);
  const mask = new Uint8Array(w * h);
  const bx = Math.round(w * 0.04);
  const by = Math.round(h * 0.04);
  let count = 0;
  for (let y = by; y < h - by; y++) {
    for (let x = bx; x < w - bx; x++) {
      const m = boxMean(S, w, h, x, y, r);
      const v = grey[y * w + x];
      if (m - v > Math.max(14, m * 0.12)) {
        mask[y * w + x] = 1;
        count++;
      }
    }
  }
  count -= dropBigInk(mask, w, h);
  return { mask, count };
}

// Writing is made of small marks. Clear out anything long or bulky: the
// workbook's spine shadow, ruled lines, table borders, a hand or pencil.
// Returns how many pixels were cleared.
function dropBigInk(mask, w, h) {
  const seen = new Uint8Array(w * h);
  const stack = new Int32Array(w * h);
  const members = new Int32Array(w * h);
  const maxArea = w * h * 0.015;
  let cleared = 0;
  for (let i = 0; i < mask.length; i++) {
    if (!mask[i] || seen[i]) continue;
    let sp = 0;
    let n = 0;
    stack[sp++] = i;
    seen[i] = 1;
    let x0 = w;
    let x1 = 0;
    let y0 = h;
    let y1 = 0;
    while (sp) {
      const p = stack[--sp];
      members[n++] = p;
      const x = p % w;
      const y = (p - x) / w;
      if (x < x0) x0 = x;
      if (x > x1) x1 = x;
      if (y < y0) y0 = y;
      if (y > y1) y1 = y;
      for (let dy = -1; dy <= 1; dy++) {
        const yy = y + dy;
        if (yy < 0 || yy >= h) continue;
        for (let dx = -1; dx <= 1; dx++) {
          const xx = x + dx;
          if (xx < 0 || xx >= w) continue;
          const q = yy * w + xx;
          if (mask[q] && !seen[q]) {
            seen[q] = 1;
            stack[sp++] = q;
          }
        }
      }
    }
    if (n > maxArea || x1 - x0 > w * 0.45 || y1 - y0 > h * 0.45) {
      for (let k = 0; k < n; k++) mask[members[k]] = 0;
      cleared += n;
    }
  }
  return cleared;
}

function smooth(profile, r) {
  const out = new Float64Array(profile.length);
  for (let i = 0; i < profile.length; i++) {
    let s = 0;
    let n = 0;
    for (let k = Math.max(0, i - r); k <= Math.min(profile.length - 1, i + r); k++) {
      s += profile[k];
      n++;
    }
    out[i] = s / n;
  }
  return out;
}

// How stripy a profile is: squared coefficient of variation.
function stripiness(profile) {
  let mean = 0;
  for (const v of profile) mean += v;
  mean /= profile.length || 1;
  if (!mean) return 0;
  let v2 = 0;
  for (const v of profile) v2 += (v - mean) ** 2;
  return v2 / profile.length / mean ** 2;
}

function profiles(mask, w, h) {
  const rows = new Float64Array(h);
  const cols = new Float64Array(w);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (mask[y * w + x]) {
        rows[y]++;
        cols[x]++;
      }
    }
  }
  return { rows, cols };
}

// Text lines in an upright-or-upside-down mask: runs of rows with ink.
function findLines(rows) {
  const sm = smooth(rows, 1);
  const peak = Math.max(...sm);
  const lines = [];
  let start = -1;
  for (let y = 0; y <= sm.length; y++) {
    const on = y < sm.length && sm[y] > peak * 0.12;
    if (on && start < 0) start = y;
    if (!on && start >= 0) {
      if (y - start >= 3) lines.push({ y0: start, y1: y });
      start = -1;
    }
  }
  return lines;
}

// Positive when the mask looks upright, negative when upside down.
// Both cues are in [-1, 1]; the result is their weighted mean.
export function uprightScore(mask, w, h) {
  const { rows } = profiles(mask, w, h);
  const lines = findLines(rows);
  let above = 0;
  let below = 0;
  const starts = [];
  const ends = [];
  for (const { y0, y1 } of lines) {
    // The line's core (x-height band): rows at or above half its peak.
    let peak = 0;
    for (let y = y0; y < y1; y++) peak = Math.max(peak, rows[y]);
    let c0 = y0;
    while (c0 < y1 && rows[c0] < peak * 0.5) c0++;
    let c1 = y1 - 1;
    while (c1 > c0 && rows[c1] < peak * 0.5) c1--;
    for (let y = y0; y < c0; y++) above += rows[y];
    for (let y = c1 + 1; y < y1; y++) below += rows[y];
    // Where the line starts and ends, ignoring stray specks.
    const cols = new Float64Array(w);
    let total = 0;
    for (let y = y0; y < y1; y++) {
      for (let x = 0; x < w; x++) {
        if (mask[y * w + x]) {
          cols[x]++;
          total++;
        }
      }
    }
    if (total < 6) continue;
    let acc = 0;
    let s = 0;
    while (s < w && (acc += cols[s]) < total * 0.02) s++;
    acc = 0;
    let e = w - 1;
    while (e > 0 && (acc += cols[e]) < total * 0.02) e--;
    starts.push(s / w);
    ends.push(e / w);
  }
  const asc = above + below > 0 ? (above - below) / (above + below) : 0;
  let align = 0;
  if (starts.length >= 3) {
    const sd = (a) => {
      const m = a.reduce((s, v) => s + v, 0) / a.length;
      return Math.sqrt(a.reduce((s, v) => s + (v - m) ** 2, 0) / a.length);
    };
    const ss = sd(starts);
    const se = sd(ends);
    align = ss + se > 0.01 ? (se - ss) / (se + ss) : 0;
  }
  // Alignment is the stronger cue on worksheets (numbered problems, a
  // left margin); ascenders help on prose and break ties.
  const wAlign = starts.length >= 3 ? 0.6 : 0;
  return { score: wAlign * align + (1 - wAlign) * asc, lines: lines.length, asc, align };
}

// grey: Uint8Array w x h of the flattened page (any orientation). Returns
// { turn, sideways, updown } where turn (0/90/180/270) is how far to
// rotate it clockwise to read it, and sideways/updown are confidences
// (0 = a guess). turn is null when there is too little ink to tell.
// Ruled lines on a page with little or no writing yet. Rules running
// across make the brightness change mostly up-down, so compare vertical
// with horizontal gradient energy (each step capped, so a page edge or a
// punched hole counts like a faint rule). That says which way the lines
// run, never up from down (updown 0). Plain or grid paper: no answer.
export function ruleOrientation(grey, w, h) {
  const bx = Math.max(1, Math.round(w * 0.06));
  const by = Math.max(1, Math.round(h * 0.06));
  let ex = 0;
  let ey = 0;
  for (let y = by; y < h - by; y++) {
    for (let x = bx; x < w - bx; x++) {
      const i = y * w + x;
      ex += Math.min(30, Math.abs(grey[i + 1] - grey[i - 1]));
      ey += Math.min(30, Math.abs(grey[i + w] - grey[i - w]));
    }
  }
  const e = Math.log((ey + 1) / (ex + 1));
  if (Math.abs(e) < 0.15) return { turn: null, sideways: 0, updown: 0 };
  return { turn: e > 0 ? 0 : 90, sideways: Math.abs(e), updown: 0, rules: true };
}

// The red margin line of ruled paper runs down the page's left side.
// rgba: the flattened page (small copy). Finds the strongest straight
// pink line, a little pinker than the paper either side of it, and
// returns the turn that puts it on the left, or { turn: null } when there
// is no clear one (plain, printed or graph paper, or a margin in the
// middle). Confident about up and down too, unlike the writing cues.
export function marginOrientation(rgba, w, h) {
  const n = w * h;
  const pink = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const r = rgba[i * 4];
    const g = rgba[i * 4 + 1];
    const b = rgba[i * 4 + 2];
    pink[i] = r - (g + b) / 2;
  }
  const k = Math.max(4, Math.round(Math.min(w, h) / 60));
  const cols = new Float64Array(w);
  const rows = new Float64Array(h);
  // Pinker than the mean of the k pixels on each side, across the line.
  for (let y = 0; y < h; y++) {
    for (let x = k; x < w - k; x++) {
      let side = 0;
      for (let d = 1; d <= k; d++) side += pink[y * w + x - d] + pink[y * w + x + d];
      if (pink[y * w + x] - side / (2 * k) > 6) cols[x]++;
    }
  }
  for (let x = 0; x < w; x++) {
    for (let y = k; y < h - k; y++) {
      let side = 0;
      for (let d = 1; d <= k; d++) side += pink[(y - d) * w + x] + pink[(y + d) * w + x];
      if (pink[y * w + x] - side / (2 * k) > 6) rows[y]++;
    }
  }
  const peak = (profile, len, across) => {
    const lo = Math.round(len * 0.04);
    const hi = len - lo;
    const vals = [];
    let best = lo;
    for (let i = lo; i < hi; i++) {
      vals.push(profile[i]);
      if (profile[i] > profile[best]) best = i;
    }
    vals.sort((a, b) => a - b);
    const median = vals[vals.length >> 1] || 0;
    const share = profile[best] / across;
    return { at: best / len, share, ratio: share / Math.max(median / across, 0.005) };
  };
  const c = peak(cols, w, h);
  const r = peak(rows, h, w);
  const pick = c.share * c.ratio >= r.share * r.ratio ? { ...c, vertical: true } : { ...r, vertical: false };
  if (pick.share < 0.08 || pick.ratio < 5) return { turn: null, sideways: 0, updown: 0 };
  let turn = null;
  // Turns are clockwise: 90 brings the bottom edge round to the left.
  if (pick.vertical) turn = pick.at < 0.3 ? 0 : pick.at > 0.7 ? 180 : null;
  else turn = pick.at > 0.7 ? 90 : pick.at < 0.3 ? 270 : null;
  if (turn == null) return { turn: null, sideways: 0, updown: 0 };
  return { turn, sideways: 1, updown: 1, margin: true };
}

export function textOrientation(grey, w, h) {
  const { mask, count } = inkMask(grey, w, h);
  if (count < w * h * 0.002) return ruleOrientation(grey, w, h);
  const { rows, cols } = profiles(mask, w, h);
  const r = Math.max(1, Math.round(Math.min(w, h) / 200));
  const sRows = stripiness(smooth(rows, r));
  const sCols = stripiness(smooth(cols, r));
  const horizontal = sRows >= sCols;
  const sideways = Math.abs(Math.log((sRows + 1e-6) / (sCols + 1e-6)));
  const base = horizontal ? 0 : 90;
  const rot = rotateGrey(mask, w, h, base);
  const up = uprightScore(rot.data, rot.width, rot.height);
  const turn = up.score >= 0 ? base : (base + 180) % 360;
  const reading = { turn, sideways, updown: Math.abs(up.score), lines: up.lines };
  // Little writing yet (a line or three, or marks that are really a
  // column of punched holes and the binding): the ruled lines say which
  // way the lines run. Writing itself has mostly upright strokes, so with
  // more of it on the page the rules aren't asked.
  const few = (up.lines ?? 0) <= 3;
  if (sideways >= ORIENT_DEFAULTS.minSideways && !few) return reading;
  const rules = ruleOrientation(grey, w, h);
  if (rules.turn != null && (rules.sideways > sideways || (few && rules.sideways >= ORIENT_DEFAULTS.minSideways))) {
    // Same axis: keep the writing's up/down guess.
    if (rules.turn % 180 === base % 180) return { ...reading, sideways: Math.max(sideways, rules.sideways), rules: true };
    return rules;
  }
  return reading;
}

// Keeps the page's orientation steady between photos. The camera is on
// a stand, so one confident reading is trusted, and a change needs two
// confident readings in a row. lock(turn) pins it (manual turn button);
// unlock() goes back to automatic.
//
// The turn is relative to the flattened page, and which detected corner
// counts as top-left flips when the page is twisted past 45 degrees on
// the desk. So once a turn is settled the orienter also remembers which
// way "up" faces in the photo (`facing`), and align(corners) maps that
// onto each new photo's corners before anything else looks at the turn.
export const ORIENT_DEFAULTS = Object.freeze({ minSideways: 0.25, minUpdown: 0.12 });

export class PageOrienter {
  constructor({ turn = 0, locked = false, ...opts } = {}) {
    this.turn = turn;
    this.locked = locked;
    this.opts = { ...ORIENT_DEFAULTS, ...opts };
    this.pending = null;
    this.trusted = false;
    // Photo angle (degrees, y down) of the upright page's top edge, and
    // of the current photo's flattened top edge; null without corners.
    this.facing = null;
    this.edge = null;
  }

  // Call with each photo's ordered page corners (null for a plain photo,
  // which keeps the turn as it was). Returns the turn to use.
  align(corners) {
    this.edge = corners ? topEdgeAngle(corners) : null;
    if (this.edge == null || this.facing == null) return this.turn;
    const turn = quarterTurn(this.edge - this.facing);
    if (turn !== this.turn) {
      if (this.pending != null) this.pending = norm360(this.pending + turn - this.turn);
      this.turn = turn;
    }
    return this.turn;
  }

  _remember() {
    if (this.edge != null && (this.trusted || this.locked)) this.facing = norm360(this.edge - this.turn);
  }

  lock(turn) {
    this.turn = norm360(turn);
    this.locked = true;
    this.pending = null;
    this._remember();
  }

  unlock() {
    this.locked = false;
    this.pending = null;
  }

  // Feed one textOrientation() result; returns the turn to use.
  update(reading) {
    const turn = this._update(reading);
    this._remember();
    return turn;
  }

  _update(reading) {
    if (this.locked || !reading || reading.turn == null) return this.turn;
    const { minSideways, minUpdown } = this.opts;
    // Sideways confidence alone is enough to fix a quarter turn; keep
    // the current up/down guess unless that is confident too.
    let want = reading.turn;
    if (reading.updown < minUpdown) {
      const curAxis = this.turn % 180;
      const newAxis = want % 180;
      if (curAxis === newAxis) want = this.turn;
    }
    if (reading.sideways < minSideways && want % 180 !== this.turn % 180) return this.turn;
    if (want === this.turn) {
      // A confident reading that agrees settles the guess too; until
      // then a single odd reading (a hand, a blank ruled page) could
      // flip it.
      this.pending = null;
      this.trusted = true;
      return this.turn;
    }
    if (!this.trusted || this.pending === want) {
      this.turn = want;
      this.pending = null;
      this.trusted = true;
      return this.turn;
    }
    this.pending = want;
    return this.turn;
  }
}

function norm360(deg) {
  return ((deg % 360) + 360) % 360;
}

// Nearest quarter turn (0/90/180/270) to an angle in degrees.
function quarterTurn(deg) {
  return norm360(Math.round(deg / 90) * 90);
}

// Photo angle (degrees, y down) of the top edge of ordered corners.
export function topEdgeAngle(corners) {
  const [tl, tr] = corners;
  return norm360((Math.atan2(tr.y - tl.y, tr.x - tl.x) * 180) / Math.PI);
}

// ---------- Holding the page still between frames ----------
//
// On a real desk the outline found in each frame wobbles: a pale desk,
// a page running off the edge of the photo or a hand gives a slightly
// (or very) different quad every time, and a page twisted near 45
// degrees can swap which corner counts as top-left. Flattened one frame
// at a time the live page view jumps about with every frame (Keyvan's
// first live run, 2026-11-04). The camera and page sit still, so keep
// the outline we have and only move to a new one after it has been seen
// in several frames in a row. Corners keep the held outline's order so
// "top-left" never swaps.
export const TRACK_DEFAULTS = Object.freeze({
  sameTol: 0.06, // mean corner move (share of the photo's diagonal) that is still the same page
  switchAfter: 3, // frames in a row a new outline must show up before it is used
  loseAfter: 8, // frames in a row with no outline before falling back to the plain photo
});

// Mean distance between two ordered quads, trying each starting corner
// of b; returns { dist, shift } for the best one.
export function quadDistance(a, b) {
  let best = { dist: Infinity, shift: 0 };
  for (let k = 0; k < 4; k++) {
    let d = 0;
    for (let i = 0; i < 4; i++) d += Math.hypot(a[i].x - b[(i + k) % 4].x, a[i].y - b[(i + k) % 4].y);
    if (d / 4 < best.dist) best = { dist: d / 4, shift: k };
  }
  return best;
}

function shiftQuad(q, k) {
  return [0, 1, 2, 3].map((i) => q[(i + k) % 4]);
}

export class PageTracker {
  constructor(opts = {}) {
    this.opts = { ...TRACK_DEFAULTS, ...opts };
    this.reset();
  }

  reset() {
    this.held = null; // ordered corners in use, or null (plain photo)
    this.candidate = null; // a different outline seen lately
    this.count = 0; // frames in a row the candidate was seen
    this.misses = 0; // frames in a row with no outline
  }

  // corners: this frame's ordered page corners, or null when no page was
  // found. diag: the photo's diagonal in the same pixels. Returns
  // { corners, changed, held } where corners is what to flatten with
  // (null = plain photo) and held says this frame's own outline was not used.
  update(corners, diag) {
    const o = this.opts;
    const tol = o.sameTol * (diag || 1);
    if (!corners) {
      this.candidate = null;
      this.count = 0;
      this.misses += 1;
      if (this.held && this.misses >= o.loseAfter) {
        this.held = null;
        return { corners: null, changed: true, held: false };
      }
      return { corners: this.held, changed: false, held: !!this.held };
    }
    this.misses = 0;
    if (!this.held) {
      this.held = corners;
      return { corners, changed: true, held: false };
    }
    const near = quadDistance(this.held, corners);
    if (near.dist <= tol) {
      // Same page: keep the held outline exactly, so the view is still.
      this.candidate = null;
      this.count = 0;
      return { corners: this.held, changed: false, held: true };
    }
    // Something else: wait until it shows up a few frames running.
    const aligned = shiftQuad(corners, near.shift);
    if (this.candidate && quadDistance(this.candidate, aligned).dist <= tol) this.count += 1;
    else {
      this.candidate = aligned;
      this.count = 1;
    }
    if (this.count >= o.switchAfter) {
      this.held = aligned;
      this.candidate = null;
      this.count = 0;
      return { corners: aligned, changed: true, held: false };
    }
    return { corners: this.held, changed: false, held: true };
  }
}
