// frontend/manipulatives.js
//
// Virtual manipulatives for the tutor's showManipulative tool: algebra
// tiles, base-ten blocks, fraction bars and circles, two-color counters,
// number lines, a balance scale, ten frames and area models. The model
// names the manipulative and gives a short value ("x^2 + 3x - 2",
// "347", "1/2, 3/4"); this module parses it and draws a clean SVG, so the
// pieces are always the right size and count, appear instantly, and look
// the same every time. Pure (no DOM), unit tested in
// tests/manipulatives.test.js. The SVG goes on the board like a
// showOnBoard svg (sandboxed iframe, see board-render.js).
//
// buildManipulative(args) -> { ok: true, svg, caption } | { ok: false, error }
// (the error goes back to the model so it can fix the value).

export const MANIPULATIVE_KINDS = Object.freeze([
  "algebra_tiles",
  "base_ten",
  "fraction_bars",
  "fraction_circles",
  "counters",
  "number_line",
  "balance",
  "ten_frame",
  "area_model",
]);
export const MANIPULATIVE_VARIANTS = Object.freeze(["plain", "zero_pairs", "frame_only", "show_products"]);

// Chalk colors that read on the green board.
const C = {
  chalk: "#f3f1e7",
  dim: "rgba(243,241,231,0.55)",
  xx: "#7fb3ff", // x² tile
  x: "#8fdc8f", // x tile
  one: "#ffd866", // unit tile, positive counter
  neg: "#ff7b72", // any negative piece
  blue: "#7fb3ff",
  orange: "#ffb86b",
  shade: "#ffd866",
};
const FONT = "font-family='Helvetica Neue, Arial, sans-serif'";

class SpecError extends Error {}
const fail = (msg) => {
  throw new SpecError(msg);
};

export function buildManipulative(args) {
  const kind = String(args?.kind ?? "").toLowerCase().trim();
  const value = String(args?.value ?? "").trim();
  const variant = String(args?.variant ?? "plain").toLowerCase().trim() || "plain";
  const caption = args?.caption == null ? "" : String(args.caption).trim().slice(0, 300);
  if (!MANIPULATIVE_KINDS.includes(kind)) {
    return { ok: false, error: `kind must be one of ${MANIPULATIVE_KINDS.join(", ")}` };
  }
  if (!value) return { ok: false, error: "value is empty" };
  if (value.length > 200) return { ok: false, error: "value is too long" };
  if (!MANIPULATIVE_VARIANTS.includes(variant)) {
    return { ok: false, error: `variant must be one of ${MANIPULATIVE_VARIANTS.join(", ")}` };
  }
  try {
    const svg = BUILDERS[kind](value, variant);
    return { ok: true, kind, svg, caption };
  } catch (err) {
    if (err instanceof SpecError) return { ok: false, error: `${kind}: ${err.message}` };
    throw err;
  }
}

// ---------- SVG helpers ----------

const r1 = (n) => Math.round(n * 10) / 10;

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function rect(x, y, w, h, fill, { label = "", stroke = "#1b2a20", rx = 3, fs = 16, dash = false, delay = null } = {}) {
  const anim = delay == null ? "" : ` style='animation-delay:${r1(delay)}s' class='pop'`;
  const d = dash ? " stroke-dasharray='6 5'" : "";
  let out = `<g${anim}><rect x='${r1(x)}' y='${r1(y)}' width='${r1(w)}' height='${r1(h)}' rx='${rx}' fill='${fill}' stroke='${stroke}' stroke-width='2'${d}/>`;
  if (label) out += text(x + w / 2, y + h / 2 + fs * 0.35, label, { fs, fill: "#14231a", weight: 700 });
  return out + "</g>";
}

function text(x, y, s, { fs = 22, fill = C.chalk, anchor = "middle", weight = 400 } = {}) {
  return `<text x='${r1(x)}' y='${r1(y)}' font-size='${fs}' fill='${fill}' text-anchor='${anchor}' font-weight='${weight}' ${FONT}>${esc(s)}</text>`;
}

function line(x1, y1, x2, y2, { stroke = C.chalk, width = 2, dash = false } = {}) {
  const d = dash ? " stroke-dasharray='6 6'" : "";
  return `<line x1='${r1(x1)}' y1='${r1(y1)}' x2='${r1(x2)}' y2='${r1(y2)}' stroke='${stroke}' stroke-width='${width}' stroke-linecap='round'${d}/>`;
}

function svgDoc(w, h, body) {
  const pad = 20;
  return (
    `<svg xmlns='http://www.w3.org/2000/svg' viewBox='${-pad} ${-pad} ${r1(w + 2 * pad)} ${r1(h + 2 * pad)}'>` +
    "<style>.pop{opacity:0;animation:pop .35s ease-out forwards}" +
    "@keyframes pop{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}" +
    ".pulse{animation:pulse 1.4s ease-in-out infinite}@keyframes pulse{50%{opacity:.35}}</style>" +
    body +
    "</svg>"
  );
}

// Small staggered entrance, capped so big sets don't take forever.
const stagger = (i, n) => (i * Math.min(0.08, 2.4 / Math.max(n, 1)));

// ---------- Numbers ----------

function int(s, what, lo, hi) {
  const t = String(s).replace(/[−–]/g, "-").trim();
  if (!/^[+-]?\d+$/.test(t)) fail(`${what} must be a whole number, got "${s}"`);
  const n = Number(t);
  if (n < lo || n > hi) fail(`${what} must be between ${lo} and ${hi}, got ${n}`);
  return n;
}

function parseFraction(s) {
  const t = String(s).replace(/[−–]/g, "-").replace(/\s+/g, " ").trim();
  let m = t.match(/^(\d+) (\d+)\/(\d+)$/); // mixed number 1 3/4
  if (m) return { n: Number(m[1]) * Number(m[3]) + Number(m[2]), d: Number(m[3]), text: t };
  m = t.match(/^(\d+)\/(\d+)$/);
  if (m) return { n: Number(m[1]), d: Number(m[2]), text: t };
  m = t.match(/^\d+$/);
  if (m) return { n: Number(t), d: 1, text: t };
  return fail(`"${s}" is not a fraction like 3/4 or 1 1/2`);
}

function splitList(value) {
  return value
    .split(/[,;]|\band\b/)
    .map((s) => s.trim())
    .filter(Boolean);
}

// ---------- Algebra tiles ----------

// "x^2 + 3x - 2" -> { a: 1, b: 3, c: -2 }
export function parsePolynomial(src) {
  const s = String(src)
    .replace(/[−–]/g, "-")
    .replace(/²/g, "^2")
    .replace(/\*\*/g, "^")
    .replace(/\s+/g, "")
    .toLowerCase();
  if (!s) fail("empty expression");
  const out = { a: 0, b: 0, c: 0 };
  const re = /([+-]?)(\d*)(x(\^2)?)?/gy;
  let pos = 0;
  let terms = 0;
  while (pos < s.length) {
    re.lastIndex = pos;
    const m = re.exec(s);
    if (!m || m[0] === "" || m[0] === "+" || m[0] === "-" || (!m[2] && !m[3])) {
      fail(`can't read "${src}"; use terms like x^2, 3x, -2 in x only`);
    }
    if (terms > 0 && !m[1]) fail(`can't read "${src}"; put + or - between terms`);
    const sign = m[1] === "-" ? -1 : 1;
    const coef = m[2] === "" ? 1 : Number(m[2]);
    const key = m[4] ? "a" : m[3] ? "b" : "c";
    out[key] += sign * coef;
    pos = re.lastIndex;
    terms += 1;
  }
  for (const [k, lim] of [["a", 6], ["b", 12], ["c", 20]]) {
    if (Math.abs(out[k]) > lim) fail(`too many tiles (${k === "a" ? "x²" : k === "b" ? "x" : "unit"} at most ${lim})`);
  }
  return out;
}

const X = 64; // x length
const U = 20; // unit length
const GAP = 8;

// One side of the mat: x² tiles, then x tiles, then units; negatives red.
function tileGroup(p, x0, y0, startIdx, total) {
  let out = "";
  let y = y0;
  let w = 0;
  let idx = startIdx;
  const row = (count, tw, th, fill, label, perRow) => {
    if (!count) return;
    const n = Math.abs(count);
    const color = count < 0 ? C.neg : fill;
    for (let i = 0; i < n; i++) {
      const cx = x0 + (i % perRow) * (tw + GAP);
      const cy = y + Math.floor(i / perRow) * (th + GAP);
      out += rect(cx, cy, tw, th, color, { label: count < 0 ? `−${label}` : label, fs: label === "1" ? 11 : 16, delay: stagger(idx++, total) });
    }
    const rows = Math.ceil(n / perRow);
    w = Math.max(w, Math.min(n, perRow) * (tw + GAP) - GAP);
    y += rows * (th + GAP) + GAP;
  };
  row(p.a, X, X, C.xx, "x²", 4);
  row(p.b, U, X, C.x, "x", 8);
  row(p.c, U, U, C.one, "1", 10);
  return { svg: out, w: Math.max(w, X), h: Math.max(y - y0 - 2 * GAP, U), idx };
}

const tileCount = (p) => Math.abs(p.a) + Math.abs(p.b) + Math.abs(p.c);

function algebraTiles(value, variant) {
  const v = value.replace(/[−–]/g, "-");
  const product = v.match(/^\s*\(([^()]+)\)\s*\*?\s*\(([^()]+)\)\s*$/);
  if (product) return tileRectangle(parsePolynomial(product[1]), parsePolynomial(product[2]), variant);
  const sides = v.split("=");
  if (sides.length > 2) fail("use at most one =");
  const ps = sides.map(parsePolynomial);
  const total = ps.reduce((n, p) => n + tileCount(p), 0);
  if (ps.length === 1) {
    const g = tileGroup(ps[0], 0, 0, 0, total);
    return svgDoc(g.w, g.h, g.svg + (variant === "zero_pairs" ? zeroPairNote(ps[0], g.h) : ""));
  }
  // Equation mat: left | = | right.
  const left = tileGroup(ps[0], 0, 0, 0, total);
  const gapX = 70;
  const right = tileGroup(ps[1], left.w + gapX, 0, left.idx, total);
  const h = Math.max(left.h, right.h);
  const mid = left.w + gapX / 2;
  const body = left.svg + right.svg + line(mid, -10, mid, h + 10, { stroke: C.dim, dash: true }) + text(mid, h / 2 + 12, "=", { fs: 40 });
  return svgDoc(left.w + gapX + right.w, h, body);
}

function zeroPairNote(p, h) {
  // Only meaningful when a sign mix is shown; keep it a gentle prompt.
  return text(0, h + 34, "Look for zero pairs: + and − of the same tile", { fs: 18, anchor: "start", fill: C.dim });
}

// (px + q)(rx + s): factor 1 down the left, factor 2 across the top,
// the inside filled with the product tiles (or left empty: frame_only).
function tileRectangle(f1, f2, variant) {
  for (const f of [f1, f2]) {
    if (f.a) fail("each factor must be like 2x + 3 (no x²)");
    if (Math.abs(f.b) > 4 || Math.abs(f.c) > 8) fail("factors must be small, like (2x + 3)(x - 4)");
    if (!f.b && !f.c) fail("a factor is zero");
  }
  const pieces = (f) => [
    ...Array.from({ length: Math.abs(f.b) }, () => ({ len: X, x: true, sign: Math.sign(f.b) })),
    ...Array.from({ length: Math.abs(f.c) }, () => ({ len: U, x: false, sign: Math.sign(f.c) })),
  ];
  const rows = pieces(f1);
  const cols = pieces(f2);
  const off = U + 14; // room for the factor tiles
  let out = "";
  let idx = 0;
  const total = rows.length + cols.length + rows.length * cols.length;
  let cx = off;
  for (const c of cols) {
    const fill = c.sign < 0 ? C.neg : c.x ? C.x : C.one;
    out += rect(cx, 0, c.len, U, fill, { label: c.x ? (c.sign < 0 ? "−x" : "x") : "", fs: 14, delay: stagger(idx++, total) });
    cx += c.len + 2;
  }
  let cy = off;
  for (const r of rows) {
    const fill = r.sign < 0 ? C.neg : r.x ? C.x : C.one;
    out += rect(0, cy, U, r.len, fill, { label: r.x ? (r.sign < 0 ? "−x" : "x") : "", fs: 14, delay: stagger(idx++, total) });
    cy += r.len + 2;
  }
  const w = cx - off - 2;
  const h = cy - off - 2;
  if (variant === "frame_only") {
    out += rect(off, off, w, h, "none", { stroke: C.chalk, dash: true, rx: 4 });
    out += text(off + w / 2, off + h / 2 + 12, "?", { fs: 40 });
  } else {
    cy = off;
    for (const r of rows) {
      cx = off;
      for (const c of cols) {
        const sign = r.sign * c.sign;
        const fill = sign < 0 ? C.neg : r.x && c.x ? C.xx : r.x || c.x ? C.x : C.one;
        const label = r.x && c.x ? "x²" : r.x || c.x ? "x" : "";
        out += rect(cx, cy, c.len, r.len, fill, { label: label && sign < 0 ? `−${label}` : label, fs: 14, delay: stagger(idx++, total) });
        cx += c.len + 2;
      }
      cy += r.len + 2;
    }
  }
  return svgDoc(off + w, off + h, out);
}

// ---------- Base-ten blocks ----------

const PLACE_WORDS = { thousand: 1000, hundred: 100, ten: 10, one: 1, unit: 1, flat: 100, rod: 10, long: 10, cube: 1 };

// "347" or "2 hundreds 13 tens 5 ones" (for regrouping) -> counts
export function parseBaseTen(src) {
  const t = String(src).toLowerCase().replace(/,/g, "").trim();
  if (/^\d+$/.test(t)) {
    const n = int(t, "number", 0, 9999);
    return { 1000: Math.floor(n / 1000), 100: Math.floor(n / 100) % 10, 10: Math.floor(n / 10) % 10, 1: n % 10 };
  }
  const counts = { 1000: 0, 100: 0, 10: 0, 1: 0 };
  const re = /(\d+)\s*([a-z]+?)s?\b/g;
  let m;
  let any = false;
  while ((m = re.exec(t))) {
    const place = PLACE_WORDS[m[2]];
    if (!place) fail(`unknown place "${m[2]}"; use thousands, hundreds, tens, ones`);
    counts[place] += int(m[1], m[2], 0, 20);
    any = true;
  }
  if (!any) fail(`"${src}" should be a number like 347 or "2 hundreds 13 tens 5 ones"`);
  return counts;
}

function baseTenGroup(counts, x0, idx0, total) {
  const u = 9;
  let out = "";
  let x = x0;
  let idx = idx0;
  let h = 0;
  const flat = (fx, fy, d) => {
    let s = rect(fx, fy, 10 * u, 10 * u, C.blue, { rx: 1, delay: d });
    for (let k = 1; k < 10; k++) {
      s += line(fx + k * u, fy, fx + k * u, fy + 10 * u, { stroke: "#1b2a20", width: 1 });
      s += line(fx, fy + k * u, fx + 10 * u, fy + k * u, { stroke: "#1b2a20", width: 1 });
    }
    return s;
  };
  // Thousands: a stack of offset flats reads as a cube.
  for (let i = 0; i < counts[1000]; i++) {
    for (let k = 4; k >= 0; k--) out += flat(x + k * 4, k * -4 + 20, stagger(idx, total));
    idx++;
    x += 10 * u + 30;
    h = Math.max(h, 10 * u + 20);
  }
  for (let i = 0; i < counts[100]; i++) {
    out += flat(x, 20, stagger(idx++, total));
    x += 10 * u + 8;
    h = Math.max(h, 10 * u + 20);
  }
  if (counts[100]) x += 10;
  for (let i = 0; i < counts[10]; i++) {
    let s = rect(x, 20, u, 10 * u, C.x, { rx: 1, delay: stagger(idx++, total) });
    for (let k = 1; k < 10; k++) s += line(x, 20 + k * u, x + u, 20 + k * u, { stroke: "#1b2a20", width: 1 });
    out += s;
    x += u + 5;
    h = Math.max(h, 10 * u + 20);
  }
  if (counts[10]) x += 12;
  const perCol = 5;
  for (let i = 0; i < counts[1]; i++) {
    const col = Math.floor(i / perCol);
    out += rect(x + col * (u + 5), 20 + 10 * u - (i % perCol) * (u + 5) - u, u, u, C.one, { rx: 1, delay: stagger(idx++, total) });
  }
  if (counts[1]) x += Math.ceil(counts[1] / perCol) * (u + 5);
  return { svg: out, w: Math.max(x - x0, 10), h: Math.max(h, 10 * u + 20), idx };
}

function baseTen(value) {
  const parts = value.split(/\s*([+−–-])\s*(?=\d)/);
  const groups = [];
  const ops = [];
  for (let i = 0; i < parts.length; i++) {
    if (i % 2) ops.push(parts[i] === "+" ? "+" : "−");
    else if (parts[i].trim()) groups.push(parseBaseTen(parts[i]));
  }
  if (groups.length > 2) fail("show at most two numbers");
  const total = groups.reduce((n, g) => n + g[1000] + g[100] + g[10] + g[1], 0);
  if (total > 80) fail("too many blocks; regroup into fewer pieces");
  let out = "";
  let x = 0;
  let idx = 0;
  let h = 0;
  groups.forEach((g, i) => {
    if (i) {
      out += text(x + 20, 75, ops[i - 1] ?? "+", { fs: 44 });
      x += 50;
    }
    const r = baseTenGroup(g, x, idx, total);
    out += r.svg;
    x += r.w + 10;
    h = Math.max(h, r.h);
    idx = r.idx;
  });
  return svgDoc(x, h + 10, out);
}

// ---------- Fractions ----------

function fractionList(value) {
  const fr = splitList(value).map(parseFraction);
  if (!fr.length) fail("give fractions like 1/2, 3/4");
  if (fr.length > 6) fail("at most 6 fractions");
  for (const f of fr) {
    if (f.d < 1 || f.d > 24) fail(`denominator ${f.d} must be 1 to 24`);
    if (f.n > 3 * f.d) fail(`${f.text} is more than 3 wholes`);
  }
  return fr;
}

function fractionBars(value) {
  const fr = fractionList(value);
  const W = 480;
  const H = 44;
  const labelW = 90;
  let out = "";
  let y = 0;
  let idx = 0;
  const total = fr.reduce((n, f) => n + Math.max(1, Math.ceil(f.n / f.d)), 0);
  for (const f of fr) {
    const wholes = Math.max(1, Math.ceil(f.n / f.d));
    out += text(labelW - 20, y + H / 2 + 9, f.text, { fs: 26, anchor: "end" });
    for (let b = 0; b < wholes; b++) {
      const bx = labelW + b * (W + 16);
      let s = `<g class='pop' style='animation-delay:${r1(stagger(idx++, total))}s'>`;
      for (let k = 0; k < f.d; k++) {
        const filled = b * f.d + k < f.n;
        s += `<rect x='${r1(bx + (k * W) / f.d)}' y='${y}' width='${r1(W / f.d)}' height='${H}' fill='${filled ? C.shade : "none"}' stroke='${C.chalk}' stroke-width='2'/>`;
      }
      out += s + "</g>";
    }
    y += H + 18;
  }
  const maxW = Math.max(...fr.map((f) => Math.max(1, Math.ceil(f.n / f.d))));
  return svgDoc(labelW + maxW * (W + 16) - 16, y - 18, out);
}

function fractionCircles(value) {
  const fr = fractionList(value);
  const R = 70;
  let out = "";
  let x = R;
  let idx = 0;
  const total = fr.reduce((n, f) => n + Math.max(1, Math.ceil(f.n / f.d)), 0);
  for (const f of fr) {
    const wholes = Math.max(1, Math.ceil(f.n / f.d));
    const startX = x;
    for (let b = 0; b < wholes; b++) {
      let s = `<g class='pop' style='animation-delay:${r1(stagger(idx++, total))}s'>`;
      for (let k = 0; k < f.d; k++) {
        const filled = b * f.d + k < f.n;
        const fill = filled ? C.shade : "none";
        if (f.d === 1) {
          s += `<circle cx='${r1(x)}' cy='${R}' r='${R}' fill='${fill}' stroke='${C.chalk}' stroke-width='2'/>`;
          continue;
        }
        const a0 = -Math.PI / 2 + (2 * Math.PI * k) / f.d;
        const a1 = a0 + (2 * Math.PI) / f.d;
        const p0 = [x + R * Math.cos(a0), R + R * Math.sin(a0)];
        const p1 = [x + R * Math.cos(a1), R + R * Math.sin(a1)];
        const large = a1 - a0 > Math.PI ? 1 : 0;
        s += `<path d='M${r1(x)} ${R} L${r1(p0[0])} ${r1(p0[1])} A${R} ${R} 0 ${large} 1 ${r1(p1[0])} ${r1(p1[1])} Z' fill='${fill}' stroke='${C.chalk}' stroke-width='2'/>`;
      }
      out += s + "</g>";
      x += 2 * R + 14;
    }
    out += text((startX + x - 2 * R - 14) / 2, 2 * R + 38, f.text, { fs: 26 });
    x += 30;
  }
  return svgDoc(x - R - 44, 2 * R + 44, out);
}

// ---------- Two-color counters ----------

function counters(value, variant) {
  const nums = value
    .replace(/[−–]/g, "-")
    .replace(/\(\s*([+-]?\d+)\s*\)/g, " $1 ")
    .match(/[+-]?\s*\d+/g);
  if (!nums) fail('give integers like "5, -3" or "5 + (-3)"');
  let pos = 0;
  let neg = 0;
  for (const raw of nums) {
    const n = int(raw.replace(/\s+/g, ""), "count", -30, 30);
    if (n >= 0) pos += n;
    else neg -= n;
  }
  if (pos + neg === 0) fail("no counters");
  const R = 16;
  const step = 2 * R + 10;
  const per = 10;
  const rowsP = Math.ceil(pos / per);
  const rowsN = Math.ceil(neg / per);
  let out = "";
  const total = pos + neg;
  const chip = (i, n, y0, fill, sign, idx) => {
    const cx = R + (i % per) * step;
    const cy = y0 + R + Math.floor(i / per) * step;
    return `<g class='pop' style='animation-delay:${r1(stagger(idx, total))}s'><circle cx='${cx}' cy='${cy}' r='${R}' fill='${fill}' stroke='#1b2a20' stroke-width='2'/>${text(cx, cy + 8, sign, { fs: 24, fill: "#14231a", weight: 700 })}</g>`;
  };
  for (let i = 0; i < pos; i++) out += chip(i, pos, 0, C.one, "+", i);
  const yN = rowsP * step + 16;
  for (let i = 0; i < neg; i++) out += chip(i, neg, yN, C.neg, "−", pos + i);
  if (variant === "zero_pairs") {
    // Loop each + over the − below it (same column, matching rows).
    const pairs = Math.min(pos, neg);
    for (let i = 0; i < pairs; i++) {
      if (Math.floor(i / per) >= rowsP) break;
      const cx = R + (i % per) * step;
      const y1 = Math.floor(i / per) * step;
      const y2 = yN + Math.floor(i / per) * step + 2 * R;
      out += `<rect class='pulse' x='${cx - R - 4}' y='${y1 - 4}' width='${2 * R + 8}' height='${y2 - y1 + 8}' rx='${R + 4}' fill='none' stroke='${C.chalk}' stroke-width='2.5'/>`;
    }
  }
  const w = Math.min(Math.max(pos, neg), per) * step - 10;
  return svgDoc(w, yN + rowsN * step - 10, out);
}

// ---------- Number line ----------

// "-5..5", "0..2 step 1/4", "-5..5; points -1, 3; jumps from 2: +3, -4"
export function parseNumberLine(src) {
  const t = String(src).replace(/[−–]/g, "-").toLowerCase();
  const range = t.match(/(-?\d+(?:\.\d+)?)\s*(?:\.\.|to)\s*(-?\d+(?:\.\d+)?)/);
  if (!range) fail('start with a range like "-5..5" or "0 to 2"');
  const lo = Number(range[1]);
  const hi = Number(range[2]);
  if (!(hi > lo)) fail("the range must go from low to high");
  let step = 1;
  let den = 1;
  const st = t.match(/step\s*(\d+)\s*\/\s*(\d+)|step\s*(\d+(?:\.\d+)?)/);
  if (st) {
    if (st[1]) {
      den = Number(st[2]);
      step = Number(st[1]) / den;
    } else step = Number(st[3]);
  }
  if (!(step > 0)) fail("step must be positive");
  const ticks = Math.round((hi - lo) / step);
  if (ticks > 40) fail("too many ticks; use a bigger step or a smaller range");
  const nums = (s) => (s ? s.match(/-?\d+(?:\.\d+)?(?:\/\d+)?/g) || [] : []).map(toNum);
  const points = nums((t.match(/points?\s*:?\s*([^;]*)/) || [])[1]);
  let jumps = null;
  const j = t.match(/jumps?\s*(?:from\s*(-?\d+(?:\.\d+)?(?:\/\d+)?))?\s*:?\s*([^;]*)/);
  if (j) {
    const list = (j[2].match(/[+-]\s*\d+(?:\.\d+)?(?:\/\d+)?/g) || []).map((s) => toNum(s.replace(/\s+/g, "")));
    if (!list.length) fail('jumps need signed sizes, like "jumps from 2: +3, -4"');
    jumps = { from: j[1] != null ? toNum(j[1]) : points[0] ?? 0, list };
    if (jumps.list.length > 8) fail("at most 8 jumps");
  }
  return { lo, hi, step, den, points, jumps };
}

function toNum(s) {
  const m = String(s).match(/^(-?\d+)\/(\d+)$/);
  return m ? Number(m[1]) / Number(m[2]) : Number(s);
}

function tickLabel(v, den) {
  if (den === 1) return String(Math.round(v * 1000) / 1000).replace("-", "−");
  const k = Math.round(v * den);
  if (k % den === 0) return String(k / den).replace("-", "−");
  return `${k < 0 ? "−" : ""}${Math.abs(k)}/${den}`;
}

function numberLine(value) {
  const nl = parseNumberLine(value);
  const W = 760;
  const sx = (v) => ((v - nl.lo) / (nl.hi - nl.lo)) * W;
  const y = 150;
  let out = line(-10, y, W + 10, y, { width: 3 });
  out += `<path d='M${W + 18} ${y} l-12 -7 v14 z' fill='${C.chalk}'/><path d='M-18 ${y} l12 -7 v14 z' fill='${C.chalk}'/>`;
  const ticks = Math.round((nl.hi - nl.lo) / nl.step);
  const every = ticks > 20 ? 2 : 1;
  for (let k = 0; k <= ticks; k++) {
    const v = nl.lo + k * nl.step;
    const x = sx(v);
    out += line(x, y - 10, x, y + 10, { width: 2 });
    if (k % every === 0) out += text(x, y + 38, tickLabel(v, nl.den), { fs: nl.den > 1 ? 18 : 22 });
  }
  const inRange = (v) => v >= nl.lo - 1e-9 && v <= nl.hi + 1e-9;
  if (nl.jumps) {
    let at = nl.jumps.from;
    if (!inRange(at)) fail("jumps start outside the range");
    out += `<circle cx='${r1(sx(at))}' cy='${y}' r='8' fill='${C.orange}'/>`;
    nl.jumps.list.forEach((d, i) => {
      const to = at + d;
      if (!inRange(to)) fail("a jump lands outside the range");
      const x1 = sx(at);
      const x2 = sx(to);
      const hgt = 40 + Math.min(60, Math.abs(x2 - x1) / 3);
      const delay = r1(0.3 + i * 0.6);
      out += `<g class='pop' style='animation-delay:${delay}s'><path d='M${r1(x1)} ${y - 6} Q${r1((x1 + x2) / 2)} ${r1(y - 6 - 2 * hgt)} ${r1(x2)} ${y - 6}' fill='none' stroke='${C.orange}' stroke-width='3'/>`;
      out += `<path d='M${r1(x2)} ${y - 6} l${d > 0 ? -12 : 12} -10 l${d > 0 ? 2 : -2} 12 z' fill='${C.orange}'/>`;
      out += text((x1 + x2) / 2, y - 12 - hgt, `${d > 0 ? "+" : "−"}${tickLabel(Math.abs(d), nl.den)}`, { fs: 22, fill: C.orange }) + "</g>";
      at = to;
    });
  }
  for (const p of nl.points) {
    if (!inRange(p)) fail(`point ${p} is outside the range`);
    out += `<circle class='pop' cx='${r1(sx(p))}' cy='${y}' r='9' fill='${C.blue}' stroke='#1b2a20' stroke-width='2'/>`;
  }
  return svgDoc(W, y + 50, out);
}

// ---------- Balance scale ----------

function balance(value) {
  const sides = value.split("=");
  if (sides.length !== 2) fail('give an equation like "2x + 3 = 7"');
  const ps = sides.map(parsePolynomial);
  for (const p of ps) {
    if (p.a) fail("no x² on a balance");
    if (p.b < 0 || p.c < 0) fail("a balance can't show negatives; use algebra_tiles");
    if (p.b + p.c > 15) fail("too many weights (at most 15 per side)");
  }
  const W = 700;
  const panW = 290;
  const beamY = 150;
  let out = "";
  // Stand + beam.
  out += `<path d='M${W / 2 - 50} 330 L${W / 2 + 50} 330 L${W / 2} ${beamY} Z' fill='none' stroke='${C.chalk}' stroke-width='3'/>`;
  out += line(40, beamY, W - 40, beamY, { width: 4 });
  const pan = (cx, p, idx0) => {
    let s = line(cx - panW / 2 + 10, beamY, cx - panW / 2 + 20, beamY + 120, { width: 2 });
    s += line(cx + panW / 2 - 10, beamY, cx + panW / 2 - 20, beamY + 120, { width: 2 });
    s += `<path d='M${cx - panW / 2} ${beamY + 120} Q${cx} ${beamY + 150} ${cx + panW / 2} ${beamY + 120} Z' fill='none' stroke='${C.chalk}' stroke-width='3'/>`;
    // Items sit in the pan, x boxes first, stacked in rows.
    const items = [
      ...Array.from({ length: p.b }, () => "x"),
      ...Array.from({ length: p.c }, () => "1"),
    ];
    const per = 5;
    const total = items.length;
    const box = 44;
    items.forEach((it, i) => {
      const col = i % per;
      const row = Math.floor(i / per);
      const x = cx - (per * (box + 6)) / 2 + col * (box + 6);
      const yb = beamY + 124 - row * (box + 6);
      s +=
        it === "x"
          ? rect(x, yb - box, box, box, C.blue, { label: "x", fs: 24, delay: stagger(idx0 + i, total) })
          : `<g class='pop' style='animation-delay:${r1(stagger(idx0 + i, total))}s'><circle cx='${x + box / 2}' cy='${yb - 19}' r='19' fill='${C.one}' stroke='#1b2a20' stroke-width='2'/>${text(x + box / 2, yb - 11, "1", { fs: 22, fill: "#14231a", weight: 700 })}</g>`;
    });
    return s;
  };
  out += pan(40 + panW / 2, ps[0], 0);
  out += pan(W - 40 - panW / 2, ps[1], ps[0].b + ps[0].c);
  return svgDoc(W, 330, out);
}

// ---------- Ten frames ----------

function tenFrame(value) {
  const nums = (value.match(/\d+/g) || []).map((s) => int(s, "count", 0, 40));
  if (!nums.length) fail('give a number like "7" or "8 + 5"');
  if (nums.length > 2) fail("at most two numbers");
  const total = nums.reduce((a, b) => a + b, 0);
  if (total > 40) fail("at most 40 dots (4 frames)");
  const frames = Math.max(1, Math.ceil(total / 10));
  const cell = 56;
  let out = "";
  for (let f = 0; f < frames; f++) {
    const y0 = f * (2 * cell + 24);
    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 5; c++) {
        out += `<rect x='${c * cell}' y='${y0 + r * cell}' width='${cell}' height='${cell}' fill='none' stroke='${C.chalk}' stroke-width='2'/>`;
      }
    }
  }
  for (let i = 0; i < total; i++) {
    const f = Math.floor(i / 10);
    const k = i % 10;
    const cx = (k % 5) * cell + cell / 2;
    const cy = f * (2 * cell + 24) + Math.floor(k / 5) * cell + cell / 2;
    const fill = i < nums[0] ? C.one : C.blue;
    out += `<circle class='pop' style='animation-delay:${r1(stagger(i, total))}s' cx='${cx}' cy='${cy}' r='${cell / 2 - 9}' fill='${fill}' stroke='#1b2a20' stroke-width='2'/>`;
  }
  return svgDoc(5 * cell, frames * (2 * cell + 24) - 24, out);
}

// ---------- Area model ----------

// Split 347 into [300, 40, 7] (zeros dropped).
function placeParts(n) {
  const parts = [];
  let p = 1;
  while (n > 0) {
    const d = n % 10;
    if (d) parts.unshift(d * p);
    n = Math.floor(n / 10);
    p *= 10;
  }
  return parts.length ? parts : [0];
}

function areaModel(value, variant) {
  const m = value.match(/^\s*(\d+)\s*[x×*]\s*(\d+)\s*$/i);
  if (!m) fail('give a product like "23 x 14"');
  const a = int(m[1], "first number", 1, 9999);
  const b = int(m[2], "second number", 1, 9999);
  const top = placeParts(a);
  const left = placeParts(b);
  if (top.length * left.length > 16) fail("too many parts");
  // Widths grow with the part's size but stay readable.
  const size = (v) => 60 + 40 * Math.log10(Math.max(v, 1));
  const ws = top.map(size);
  const hs = left.map(size);
  const off = 70;
  let out = "";
  let x = off;
  top.forEach((v, i) => {
    out += text(x + ws[i] / 2, off - 20, String(v), { fs: 26 });
    x += ws[i];
  });
  let y = off;
  let idx = 0;
  left.forEach((v, j) => {
    out += text(off - 14, y + hs[j] / 2 + 9, String(v), { fs: 26, anchor: "end" });
    x = off;
    top.forEach((t, i) => {
      const label = variant === "show_products" ? String(t * v) : "?";
      out += `<g class='pop' style='animation-delay:${r1(stagger(idx++, top.length * left.length))}s'><rect x='${r1(x)}' y='${r1(y)}' width='${r1(ws[i])}' height='${r1(hs[j])}' fill='rgba(127,179,255,${0.15 + 0.12 * ((i + j) % 2)})' stroke='${C.chalk}' stroke-width='2'/>`;
      out += text(x + ws[i] / 2, y + hs[j] / 2 + 9, label, { fs: 24, fill: variant === "show_products" ? C.chalk : C.dim }) + "</g>";
      x += ws[i];
    });
    y += hs[j];
  });
  return svgDoc(x, y, out);
}

const BUILDERS = {
  algebra_tiles: algebraTiles,
  base_ten: baseTen,
  fraction_bars: fractionBars,
  fraction_circles: fractionCircles,
  counters,
  number_line: numberLine,
  balance,
  ten_frame: tenFrame,
  area_model: areaModel,
};
