// frontend/diagram.js
//
// Exact diagrams for the tutor's drawDiagram tool: triangles and other
// shapes from their measurements, points, segments, circles, angles and
// a coordinate plane with lines and curves. The live model is bad at
// hand-writing SVG coordinates (sides off by half, triangles upside down,
// a graph with y pointing down), so instead it describes the figure in a
// few short lines ("triangle ABC AB=5 BC=4 angle B=90", "curve y = x^2 - 3")
// and this module does the trigonometry, keeps x and y on the same scale
// (so proportions are always true), puts y up, and lays out the labels.
// Pure (no DOM), unit tested in tests/diagram.test.js. The SVG goes on the
// board like a showOnBoard svg (sandboxed iframe, see board-render.js).
//
// buildDiagram(args) -> { ok: true, svg, caption, summary }
//                     | { ok: false, error }
// summary is a short plain-text account of what was drawn (computed sides
// and angles, which side is at the bottom), sent back to the model so it
// knows exactly what the student sees. Errors go back too, so it can fix
// the spec.

const MAX_SPEC = 4000;
const MAX_STATEMENTS = 60;
const W = 640; // largest drawing area in px; x and y share one scale
const H = 440;
const PAD = 44; // room around the drawing for labels

const C = {
  chalk: "#f3f1e7",
  dim: "rgba(243,241,231,0.18)",
  axis: "rgba(243,241,231,0.7)",
  blue: "#7fb3ff",
  green: "#8fdc8f",
  yellow: "#ffd866",
  red: "#ff7b72",
  orange: "#ffb86b",
  white: "#f3f1e7",
};
const FONT = "font-family='Helvetica Neue, Arial, sans-serif'";

class SpecError extends Error {}
const fail = (msg) => {
  throw new SpecError(msg);
};

export function buildDiagram(args) {
  const spec = String(args?.spec ?? "").trim();
  const caption = args?.caption == null ? "" : String(args.caption).trim().slice(0, 300);
  if (!spec) return { ok: false, error: "spec is empty" };
  if (spec.length > MAX_SPEC) return { ok: false, error: "spec is too long" };
  try {
    const statements = splitStatements(spec);
    if (statements.length > MAX_STATEMENTS) fail(`at most ${MAX_STATEMENTS} lines`);
    const d = newDiagram();
    for (const s of statements) {
      try {
        runStatement(d, s);
      } catch (err) {
        if (err instanceof SpecError) fail(`"${s}": ${err.message}`);
        throw err;
      }
    }
    if (!d.items.length && !d.axes) fail("nothing to draw");
    const svg = render(d);
    return { ok: true, svg, caption, summary: summarize(d) };
  } catch (err) {
    if (err instanceof SpecError) return { ok: false, error: err.message };
    throw err;
  }
}

// ---------- Spec parsing ----------

// Lines or ';' separate statements, except inside quotes.
export function splitStatements(spec) {
  const out = [];
  let cur = "";
  let quote = null;
  for (const ch of spec) {
    if (quote) {
      if (ch === quote) quote = null;
      cur += ch;
    } else if (ch === '"') {
      quote = ch;
      cur += ch;
    } else if (ch === "\n" || ch === ";") {
      if (cur.trim()) out.push(cur.trim());
      cur = "";
    } else {
      cur += ch;
    }
  }
  if (cur.trim()) out.push(cur.trim());
  return out.filter((s) => !s.startsWith("#") && !s.startsWith("//"));
}

// Tokens: "quoted", (x, y), key=value, word.
function tokenize(s) {
  const re = /"([^"]*)"|\(([^()]*(?:\([^()]*\)[^()]*)*)\)|([A-Za-z_][\w']*)\s*=\s*("[^"]*"|[^\s"]+)|(\S+)/g;
  const out = [];
  let m;
  while ((m = re.exec(s))) {
    if (m[1] != null) out.push({ t: "str", v: m[1] });
    else if (m[2] != null) out.push({ t: "coord", v: m[2] });
    else if (m[3] != null) out.push({ t: "kv", k: m[3], v: m[4].replace(/^"|"$/g, "") });
    else out.push({ t: "word", v: m[5] });
  }
  return out;
}

const POINT_NAME = /^[A-Z][0-9]*'*$/;

// "ABC" -> ["A", "B", "C"]; "A1B1" -> ["A1", "B1"]
function splitNames(tok, n) {
  const names = tok.match(/[A-Z][0-9]*'*/g) || [];
  if (names.join("") !== tok) fail(`"${tok}" should be capital-letter point names, like ABC`);
  if (n != null && names.length !== n) fail(`"${tok}" should name ${n} points`);
  if (new Set(names).size !== names.length) fail(`"${tok}" repeats a point`);
  return names;
}

function num(s, what) {
  const t = String(s).replace(/°/g, "").replace(/deg$/i, "");
  let v;
  try {
    v = compileExpr(t)(0);
  } catch {
    v = NaN;
  }
  if (!Number.isFinite(v)) fail(`${what} must be a number, got "${s}"`);
  if (Math.abs(v) > 1e6) fail(`${what} is too big`);
  return v;
}

// "5", "5cm", "2.5 m" -> { v: 5, text: "5 cm" }; "x" -> null
function measure(s) {
  const m = String(s).trim().match(/^(-?\d+(?:\.\d+)?|\d*\.\d+)\s*([a-zA-Z°]*)$/);
  if (!m) return null;
  const unit = m[2] === "°" ? "°" : m[2] ? ` ${m[2]}` : "";
  return { v: Number(m[1]), text: m[1] + unit };
}

function coord(tok) {
  const parts = splitTopLevel(tok.v, ",");
  if (parts.length !== 2) fail(`"(${tok.v})" should be a point like (2, -3)`);
  return { x: num(parts[0], "x"), y: num(parts[1], "y") };
}

function splitTopLevel(s, sep) {
  const out = [];
  let depth = 0;
  let cur = "";
  for (const ch of s) {
    if (ch === "(") depth++;
    if (ch === ")") depth--;
    if (ch === sep && depth === 0) {
      out.push(cur);
      cur = "";
    } else cur += ch;
  }
  out.push(cur);
  return out;
}

function range(s, what) {
  const m = String(s).match(/^(.+?)\.\.(.+)$/);
  if (!m) fail(`${what} range should look like -5..5`);
  const a = num(m[1], what);
  const b = num(m[2], what);
  if (!(b > a)) fail(`${what} range must go from low to high`);
  return [a, b];
}

// ---------- Diagram model ----------

function newDiagram() {
  return {
    points: new Map(), // name -> { x, y, dot, color }
    items: [], // drawn shapes, in order
    sideLabels: new Map(), // "A|B" -> text ("" hides)
    ticks: new Map(), // "A|B" -> count
    angles: new Map(), // "A|B|C" (vertex in middle) -> { a, v, b, label, right, color }
    polys: [], // { names, centroid } for label placement
    axes: null,
    facts: [],
  };
}

const sideKey = (a, b) => [a, b].sort().join("|");
const angleKey = (a, v, b) => [a, b].sort().join(`|${v}|`);

function pt(d, name) {
  const p = d.points.get(name);
  if (!p) fail(`point ${name} isn't defined yet; give it with "point ${name} (x, y)" or a shape first`);
  return p;
}

// A point reference: a name or a literal coordinate.
function ref(d, tok) {
  if (!tok) fail("a point is missing");
  if (tok.t === "coord") return coord(tok);
  if (tok.t === "word" && POINT_NAME.test(tok.v)) return pt(d, tok.v);
  fail(`expected a point name or (x, y), got "${tok.v ?? tok.k}"`);
}

function style(opts) {
  const color = opts.color ? C[String(opts.color).toLowerCase()] : null;
  if (opts.color && !color) fail(`color must be one of ${Object.keys(C).filter((k) => !["chalk", "dim", "axis"].includes(k)).join(", ")}`);
  return {
    color: color || (opts.highlight ? C.orange : C.chalk),
    width: opts.highlight ? 4 : 2.5,
    dashed: !!opts.dashed,
  };
}

// Split tokens into positional ones and options (flags + key=value).
const FLAGS = new Set(["highlight", "dashed", "grid", "flip", "radius", "diameter", "hidden"]);
function parts(tokens) {
  const pos = [];
  const opts = {};
  const kv = [];
  for (const t of tokens) {
    if (t.t === "word" && FLAGS.has(t.v.toLowerCase())) opts[t.v.toLowerCase()] = true;
    else if (t.t === "kv") kv.push(t);
    else pos.push(t);
  }
  return { pos, opts, kv };
}

function takeOpt(kv, key) {
  const i = kv.findIndex((t) => t.k.toLowerCase() === key);
  if (i < 0) return undefined;
  return kv.splice(i, 1)[0].v;
}

function noLeftovers(kv, pos) {
  if (kv.length) fail(`don't know "${kv[0].k}=${kv[0].v}" here`);
  if (pos.length) fail(`don't know "${pos[0].v}" here`);
}

function definePoint(d, name, x, y, dot = false) {
  if (!POINT_NAME.test(name)) fail(`"${name}" isn't a point name; use a capital letter like A or P1`);
  if (d.points.has(name)) fail(`point ${name} is already defined`);
  if (!Number.isFinite(x) || !Number.isFinite(y)) fail(`point ${name} has no position`);
  const p = { x, y, dot, name };
  d.points.set(name, p);
  return p;
}

const STATEMENTS = {
  axes: stAxes,
  grid: stAxes,
  point: stPoint,
  points: stPoint,
  triangle: stTriangle,
  rectangle: stQuad,
  square: stQuad,
  parallelogram: stQuad,
  polygon: stPolygon,
  segment: stSegment,
  ray: stSegment,
  line: stLine,
  curve: stCurve,
  graph: stCurve,
  plot: stCurve,
  circle: stCircle,
  label: stLabel,
  angle: stAngle,
  right: stRight,
  ticks: stTicks,
  text: stText,
};

function runStatement(d, s) {
  const head = s.split(/\s+/, 1)[0].toLowerCase();
  const fn = STATEMENTS[head];
  if (!fn) fail(`unknown statement "${head}"; start each line with one of ${Object.keys(STATEMENTS).join(", ")}`);
  fn(d, s.slice(head.length).trim(), head);
}

const defaultAxes = () => ({ x: null, y: null, grid: false, step: null, names: ["x", "y"], scale: "auto" });

// axes [x=-5..5] [y=-3..8] [grid] [step=1] [labels=x,y]
function stAxes(d, rest, head) {
  const { pos, opts, kv } = parts(tokenize(rest));
  const ax = { ...defaultAxes(), grid: !!opts.grid || head === "grid" };
  const xr = takeOpt(kv, "x");
  const yr = takeOpt(kv, "y");
  if (xr != null) ax.x = range(xr, "x");
  if (yr != null) ax.y = range(yr, "y");
  const step = takeOpt(kv, "step");
  if (step != null) {
    ax.step = num(step, "step");
    if (!(ax.step > 0)) fail("step must be positive");
  }
  const scale = takeOpt(kv, "scale");
  if (scale != null) {
    if (!["equal", "fit", "auto"].includes(scale)) fail("scale must be equal or fit");
    ax.scale = scale;
  }
  const labels = takeOpt(kv, "labels");
  if (labels != null) ax.names = labels.split(",").map((s) => s.trim()).concat(["", ""]).slice(0, 2);
  noLeftovers(kv, pos);
  d.axes = ax;
}

// point A (1, 2) [label="..."] [color=..]   |  points A (0,0) B (3,1) ...
function stPoint(d, rest) {
  const { pos, opts, kv } = parts(tokenize(rest));
  const label = takeOpt(kv, "label");
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  noLeftovers(kv, []);
  if (!pos.length || pos.length % 2) fail('write "point A (x, y)"');
  for (let i = 0; i < pos.length; i += 2) {
    const name = pos[i].v;
    if (pos[i].t !== "word") fail('write "point A (x, y)"');
    const c = coord(pos[i + 1]);
    const p = definePoint(d, name, c.x, c.y, !opts.hidden);
    p.color = st.color;
    if (label != null) p.label = label;
  }
}

// ---------- Triangles ----------

// triangle ABC AB=5 BC=4 CA=3 | AB=5 BC=7 angle B=40 | angle A=50 angle B=60
// options: base=BC (that side drawn along the bottom), flip, rotate=deg, at=(x,y)
function stTriangle(d, rest) {
  const { pos, opts, kv } = parts(tokenize(rest).filter((t) => !(t.t === "word" && /^angles?$/i.test(t.v))));
  if (!pos.length || pos[0].t !== "word") fail('start with the vertex names, like "triangle ABC AB=5 BC=4 CA=3"');
  const names = splitNames(pos.shift().v, 3);
  const [A, B, Cn] = names;
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  const base = takeOpt(kv, "base");
  const rotate = takeOpt(kv, "rotate");
  const at = takeOpt(kv, "at");

  const existing = names.filter((n) => d.points.has(n));
  if (existing.length === 3 && !kv.length) {
    noLeftovers([], pos);
    addPolygon(d, names, st);
    return;
  }
  if (existing.length) fail(`point ${existing[0]} is already defined; use "polygon ${names.join("")}" to join existing points`);

  // Side lengths a, b, c opposite A, B, C; angles in degrees.
  const side = { a: null, b: null, c: null };
  const ang = { A: null, B: null, C: null };
  const sideText = {};
  const angText = {};
  const sideOf = { [sideKey(B, Cn)]: "a", [sideKey(A, Cn)]: "b", [sideKey(A, B)]: "c" };
  const angOf = { [A]: "A", [B]: "B", [Cn]: "C" };
  for (const t of kv.splice(0)) {
    const key = t.k.replace(/'+$/, (q) => q);
    let names2;
    try {
      names2 = splitNames(key);
    } catch {
      fail(`don't know "${t.k}=${t.v}"; give sides like AB=5 and angles like B=40`);
    }
    const m = measure(t.v);
    if (names2.length === 2) {
      const s = sideOf[sideKey(names2[0], names2[1])];
      if (!s) fail(`${key} isn't a side of triangle ${names.join("")}`);
      if (!m) fail(`${key} must be a number so it can be drawn to scale; to show "${t.v}", add "label ${key} ${t.v}"`);
      if (!(m.v > 0)) fail(`${key} must be more than 0`);
      side[s] = m.v;
      sideText[s] = { key: sideKey(names2[0], names2[1]), text: m.text };
    } else if (names2.length === 1 || names2.length === 3) {
      const v = names2.length === 1 ? names2[0] : names2[1];
      const a = angOf[v];
      if (!a) fail(`${key} isn't an angle of triangle ${names.join("")}`);
      if (!m) fail(`angle ${key} must be a number of degrees; to show "${t.v}", add "angle ${angleName(names, a)} ${t.v}"`);
      if (!(m.v > 0 && m.v < 180)) fail(`angle ${key} must be between 0 and 180 degrees`);
      ang[a] = m.v;
      angText[a] = m.text.endsWith("°") ? m.text : `${m.text}°`;
    } else fail(`don't know "${t.k}"`);
  }
  noLeftovers([], pos);

  const solved = solveTriangle(side, ang);
  // Place A at the origin, B along +x, C above.
  const radA = (solved.ang.A * Math.PI) / 180;
  let P = {
    [A]: { x: 0, y: 0 },
    [B]: { x: solved.side.c, y: 0 },
    [Cn]: { x: solved.side.b * Math.cos(radA), y: solved.side.b * Math.sin(radA) },
  };
  let baseNames = [A, B];
  if (base != null) {
    const bn = splitNames(base, 2);
    if (!sideOf[sideKey(bn[0], bn[1])]) fail(`base ${base} isn't a side of triangle ${names.join("")}`);
    P = alongBottom(P, bn);
    baseNames = bn;
  }
  if (opts.flip) P = mapPoints(P, (p) => ({ x: -p.x, y: p.y }));
  if (rotate != null) {
    const r = (num(rotate, "rotate") * Math.PI) / 180;
    P = mapPoints(P, (p) => ({ x: p.x * Math.cos(r) - p.y * Math.sin(r), y: p.x * Math.sin(r) + p.y * Math.cos(r) }));
  }
  if (at != null) {
    const o = coord({ v: at.replace(/^\(|\)$/g, "") });
    P = mapPoints(P, (p) => ({ x: p.x + o.x, y: p.y + o.y }));
  }
  for (const n of names) definePoint(d, n, P[n].x, P[n].y);
  addPolygon(d, names, st);

  for (const s of Object.values(sideText)) if (!d.sideLabels.has(s.key)) d.sideLabels.set(s.key, s.text);
  for (const [a, text] of Object.entries(angText)) {
    const v = { A, B: B, C: Cn }[a];
    const [p, q] = names.filter((n) => n !== v);
    const k = angleKey(p, v, q);
    if (!d.angles.has(k)) d.angles.set(k, { a: p, v, b: q, label: Math.abs(ang[a] - 90) < 1e-9 ? "" : text, right: Math.abs(ang[a] - 90) < 1e-9 });
  }

  const third = names.find((n) => !baseNames.includes(n));
  const f = (x) => fmt(x);
  d.facts.push(
    `triangle ${names.join("")}: ${A}${B}=${f(solved.side.c)}, ${B}${Cn}=${f(solved.side.a)}, ${Cn}${A}=${f(solved.side.b)}; ` +
      `angles ${A}=${f(solved.ang.A)}°, ${B}=${f(solved.ang.B)}°, ${Cn}=${f(solved.ang.C)}°` +
      (rotate == null ? `; ${baseNames.join("")} along the bottom, ${third} at the top` : "") +
      (solved.note ? `; ${solved.note}` : ""),
  );
}

function angleName(names, a) {
  const v = names["ABC".indexOf(a)];
  const [p, q] = names.filter((n) => n !== v);
  return `${p}${v}${q}`;
}

function mapPoints(P, f) {
  return Object.fromEntries(Object.entries(P).map(([k, p]) => [k, f(p)]));
}

// Rotate so side [p, q] is horizontal (p on the left) with the other points above it.
function alongBottom(P, [p, q]) {
  const o = P[p];
  const t = Math.atan2(P[q].y - o.y, P[q].x - o.x);
  let out = mapPoints(P, (pt) => {
    const x = pt.x - o.x;
    const y = pt.y - o.y;
    return { x: x * Math.cos(-t) - y * Math.sin(-t), y: x * Math.sin(-t) + y * Math.cos(-t) };
  });
  const others = Object.keys(out).filter((k) => k !== p && k !== q);
  if (others.some((k) => out[k].y < -1e-9)) out = mapPoints(out, (pt) => ({ x: pt.x, y: -pt.y }));
  return out;
}

// Fill in the missing sides/angles; throws if the measures can't make a
// triangle or contradict each other.
export function solveTriangle(side0, ang0) {
  const s = { ...side0 };
  const a = { ...ang0 };
  const rad = (x) => (x * Math.PI) / 180;
  const deg = (x) => (x * 180) / Math.PI;
  const nSides = Object.values(s).filter((v) => v != null).length;
  const nAng = Object.values(a).filter((v) => v != null).length;
  const pairs = [["a", "A"], ["b", "B"], ["c", "C"]];
  let note = "";
  if (nSides + nAng < 3 && !(nAng === 2 && nSides === 0)) {
    fail("give three measures (sides like AB=5, angles like B=40), at least one of them a side, e.g. two sides and the angle between them");
  }
  if (nAng >= 2) {
    const sum = (a.A ?? 0) + (a.B ?? 0) + (a.C ?? 0);
    if (nAng === 3 && Math.abs(sum - 180) > 0.5) fail(`the angles add up to ${fmt(sum)}°, not 180°`);
    if (nAng === 2 && sum >= 180) fail(`two angles already add up to ${fmt(sum)}°`);
    for (const k of ["A", "B", "C"]) if (a[k] == null) a[k] = 180 - sum;
    const known = pairs.find(([sk]) => s[sk] != null);
    if (!known) {
      s.c = 5; // angles only: any size will do
      note = "no side given, size chosen freely";
    }
    const [sk, ak] = known || ["c", "C"];
    const k = s[sk] / Math.sin(rad(a[ak]));
    for (const [sk2, ak2] of pairs) {
      const v = k * Math.sin(rad(a[ak2]));
      if (s[sk2] != null && !close(s[sk2], v)) fail(`${sideName(sk2)} would have to be ${fmt(v)} with those angles, not ${fmt(s[sk2])}`);
      s[sk2] = v;
    }
    return { side: s, ang: a, note };
  }
  if (nSides === 3) {
    const [x, y, z] = [s.a, s.b, s.c].sort((p, q) => p - q);
    if (x + y <= z * (1 + 1e-9)) fail(`sides ${fmt(s.a)}, ${fmt(s.b)}, ${fmt(s.c)} can't make a triangle (the two shorter sides must add up to more than the longest)`);
  } else if (nSides === 2 && nAng === 1) {
    const [miss] = pairs.find(([sk]) => s[sk] == null);
    const angK = Object.keys(a).find((k) => a[k] != null);
    if (angK.toLowerCase() === miss) {
      // SAS: the angle is between the two known sides.
      const [p, q] = pairs.filter(([sk]) => sk !== miss).map(([sk]) => s[sk]);
      s[miss] = Math.sqrt(p * p + q * q - 2 * p * q * Math.cos(rad(a[angK])));
    } else {
      // SSA: known side opposite the angle, plus one more side.
      const opp = s[angK.toLowerCase()];
      const other = pairs.find(([sk]) => sk !== miss && sk !== angK.toLowerCase())[0];
      const sinO = (s[other] * Math.sin(rad(a[angK]))) / opp;
      if (sinO > 1 + 1e-9) fail(`no triangle has those measures (${sideName(angK.toLowerCase())} is too short to reach)`);
      let o = deg(Math.asin(Math.min(1, sinO)));
      if (s[other] > opp && a[angK] < 90 && Math.abs(o - 90) > 1e-6) note = "two triangles fit these measures; drew the one with an acute angle";
      const third = 180 - a[angK] - o;
      if (third <= 0) fail("no triangle has those measures");
      s[miss] = (opp * Math.sin(rad(third))) / Math.sin(rad(a[angK]));
    }
  } else {
    fail("give at least one side length; three measures in all (e.g. AB=5 BC=4 angle B=90)");
  }
  // All three sides known now: angles from the law of cosines, then check
  // any angle the spec gave.
  const angFrom = (p, q, r) => deg(Math.acos(clamp((q * q + r * r - p * p) / (2 * q * r), -1, 1)));
  const out = { A: angFrom(s.a, s.b, s.c), B: angFrom(s.b, s.a, s.c), C: angFrom(s.c, s.a, s.b) };
  for (const k of ["A", "B", "C"]) {
    if (a[k] != null && Math.abs(a[k] - out[k]) > 1) fail(`with those sides angle ${k} is ${fmt(out[k])}°, not ${fmt(a[k])}°`);
  }
  return { side: s, ang: out, note };
}

const sideName = (sk) => ({ a: "BC", b: "CA", c: "AB" })[sk];
const close = (x, y) => Math.abs(x - y) <= 0.02 * Math.max(Math.abs(x), Math.abs(y));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// ---------- Other shapes ----------

// rectangle ABCD AB=6 BC=4 | square ABCD AB=3 | parallelogram ABCD AB=6 AD=4 A=60
// A bottom-left, then counter-clockwise. Options: rotate=deg, at=(x,y)
function stQuad(d, rest, head) {
  const { pos, opts, kv } = parts(tokenize(rest).filter((t) => !(t.t === "word" && /^angle$/i.test(t.v))));
  if (!pos.length || pos[0].t !== "word") fail(`start with the vertex names, like "${head} ABCD AB=6${head === "square" ? "" : " BC=4"}"`);
  const names = splitNames(pos.shift().v, 4);
  const [A, B, Cn, D] = names;
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  const rotate = takeOpt(kv, "rotate");
  const at = takeOpt(kv, "at");
  const vals = {};
  const texts = {};
  let angA = head === "parallelogram" ? null : 90;
  for (const t of kv.splice(0)) {
    const m = measure(t.v);
    if (t.k === A && head === "parallelogram") {
      if (!m || !(m.v > 0 && m.v < 180)) fail(`angle ${A} must be between 0 and 180 degrees`);
      angA = m.v;
      texts.angle = m.text.endsWith("°") ? m.text : `${m.text}°`;
      continue;
    }
    let nm;
    try {
      nm = splitNames(t.k, 2);
    } catch {
      fail(`don't know "${t.k}=${t.v}"`);
    }
    const k = sideKey(nm[0], nm[1]);
    if (!m) fail(`${t.k} must be a number so it can be drawn to scale; to show "${t.v}", add "label ${t.k} ${t.v}"`);
    if (!(m.v > 0)) fail(`${t.k} must be more than 0`);
    vals[k] = m.v;
    texts[k] = m.text;
  }
  noLeftovers([], pos);
  const len = (p, q) => vals[sideKey(p, q)];
  const w = len(A, B) ?? len(Cn, D);
  const h = len(B, Cn) ?? len(A, D);
  let wv = w;
  let hv = h;
  if (head === "square") {
    wv = hv = w ?? h;
    if (wv == null) fail(`give a side, like "square ${names.join("")} ${A}${B}=3"`);
    if (w != null && h != null && !close(w, h)) fail("a square's sides are all equal");
  } else {
    if (wv == null || hv == null) fail(`give two sides that meet, like ${A}${B}=6 ${B}${Cn}=4`);
    if (head === "parallelogram" && angA == null) fail(`give the angle at ${A}, like ${A}=60`);
  }
  for (const [k, v] of Object.entries(vals)) {
    const [p, q] = k.split("|");
    const ab = sideKey(A, B) === k || sideKey(Cn, D) === k;
    const bc = sideKey(B, Cn) === k || sideKey(A, D) === k;
    if (!ab && !bc) fail(`${p}${q} isn't a side of ${names.join("")}`);
    if (!close(v, ab ? wv : hv)) fail(`opposite sides of a ${head} are equal, so ${p}${q} can't be ${fmt(v)}`);
  }
  const r = ((angA ?? 90) * Math.PI) / 180;
  let P = {
    [A]: { x: 0, y: 0 },
    [B]: { x: wv, y: 0 },
    [Cn]: { x: wv + hv * Math.cos(r), y: hv * Math.sin(r) },
    [D]: { x: hv * Math.cos(r), y: hv * Math.sin(r) },
  };
  if (rotate != null) {
    const t = (num(rotate, "rotate") * Math.PI) / 180;
    P = mapPoints(P, (p) => ({ x: p.x * Math.cos(t) - p.y * Math.sin(t), y: p.x * Math.sin(t) + p.y * Math.cos(t) }));
  }
  if (at != null) {
    const o = coord({ v: at.replace(/^\(|\)$/g, "") });
    P = mapPoints(P, (p) => ({ x: p.x + o.x, y: p.y + o.y }));
  }
  for (const n of names) definePoint(d, n, P[n].x, P[n].y);
  addPolygon(d, names, st);
  for (const [k, t] of Object.entries(texts)) if (k !== "angle" && !d.sideLabels.has(k)) d.sideLabels.set(k, t);
  if (texts.angle) d.angles.set(angleKey(D, A, B), { a: D, v: A, b: B, label: texts.angle });
  d.facts.push(`${head} ${names.join("")}: ${A}${B}=${fmt(wv)}, ${B}${Cn}=${fmt(hv)}${head === "parallelogram" ? `, angle ${A}=${fmt(angA)}°` : ""}; ${A}${B} along the bottom`);
}

// polygon ABCD (existing points) | polygon (0,0) (4,0) (2,3)
function stPolygon(d, rest) {
  const { pos, opts, kv } = parts(tokenize(rest));
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  noLeftovers(kv, []);
  if (pos.length === 1 && pos[0].t === "word") {
    const names = splitNames(pos[0].v);
    if (names.length < 3) fail("a polygon needs at least 3 points");
    names.forEach((n) => pt(d, n));
    addPolygon(d, names, st);
    return;
  }
  const pts = pos.map((t) => ref(d, t));
  if (pts.length < 3) fail("a polygon needs at least 3 points");
  d.items.push({ type: "poly", pts, closed: true, style: st });
}

function addPolygon(d, names, st) {
  const pts = names.map((n) => d.points.get(n));
  const centroid = { x: avg(pts.map((p) => p.x)), y: avg(pts.map((p) => p.y)) };
  d.polys.push({ names, centroid });
  d.items.push({ type: "poly", pts, names, closed: true, style: st });
}

const avg = (xs) => xs.reduce((s, x) => s + x, 0) / xs.length;

// segment AB | segment (0,0) (3,4) [label=".."] | ray AB
function stSegment(d, rest, head) {
  const { pos, opts, kv } = parts(tokenize(rest));
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  const label = takeOpt(kv, "label");
  noLeftovers(kv, []);
  let a;
  let b;
  if (pos.length === 1 && pos[0].t === "word") {
    const [p, q] = splitNames(pos[0].v, 2);
    a = pt(d, p);
    b = pt(d, q);
  } else if (pos.length === 2) {
    a = ref(d, pos[0]);
    b = ref(d, pos[1]);
  } else fail(`write "${head} AB" or "${head} (x1, y1) (x2, y2)"`);
  if (a.x === b.x && a.y === b.y) fail("the two ends are the same point");
  d.items.push({ type: head === "ray" ? "ray" : "seg", a, b, style: st });
  if (label != null) {
    if (a.name && b.name) d.sideLabels.set(sideKey(a.name, b.name), label);
    else d.items.push({ type: "seglabel", a, b, text: label });
  }
}

// line AB | line (0,1) (2,5) | line y = 2x + 1 | line x = 3
function stLine(d, rest) {
  const eq = rest.match(/^([xy])\s*=\s*(.+)$/i);
  if (eq) {
    if (eq[1].toLowerCase() === "y") return stCurve(d, rest, "line");
    const { expr, tail } = splitExprOptions(eq[2]);
    const { opts, kv } = parts(tokenize(tail));
    const st = style({ ...opts, color: takeOpt(kv, "color") });
    const label = takeOpt(kv, "label");
    noLeftovers(kv, []);
    if (!d.axes) d.axes = defaultAxes();
    d.items.push({ type: "vline", x: num(expr, "x"), style: st, label });
    return;
  }
  const { pos, opts, kv } = parts(tokenize(rest));
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  const label = takeOpt(kv, "label");
  noLeftovers(kv, []);
  let a;
  let b;
  if (pos.length === 1 && pos[0].t === "word") {
    const [p, q] = splitNames(pos[0].v, 2);
    a = pt(d, p);
    b = pt(d, q);
  } else if (pos.length === 2) {
    a = ref(d, pos[0]);
    b = ref(d, pos[1]);
  } else fail('write "line AB", "line (x1, y1) (x2, y2)", "line y = 2x + 1" or "line x = 3"');
  if (a.x === b.x && a.y === b.y) fail("the two points are the same");
  d.items.push({ type: "line", a, b, style: st, label });
}

// Options after an equation: "x^2 - 3 x=-2..4 color=blue" -> expr + tail
function splitExprOptions(s) {
  const m = s.match(/^(.*?)(\s+(?:x\s*=\s*\S+\.\.\S+|label\s*=|color\s*=|highlight\b|dashed\b).*)?$/i);
  return { expr: m[1].trim(), tail: (m[2] || "").trim() };
}

// curve y = x^2 - 3 [x=-2..4] [label=".."]
function stCurve(d, rest, head) {
  const m = rest.match(/^y\s*=\s*(.+)$/i);
  if (!m) fail(`write "${head} y = <expression in x>", like "${head} y = x^2 - 3"`);
  const { expr, tail } = splitExprOptions(m[1]);
  const f = compileExpr(expr);
  const { opts, kv, pos } = parts(tokenize(tail));
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  const label = takeOpt(kv, "label");
  const xr = takeOpt(kv, "x");
  noLeftovers(kv, pos);
  if (!d.axes) d.axes = defaultAxes(); // a graph always gets its axes
  d.items.push({ type: "fn", f, expr, xr: xr == null ? null : range(xr, "x"), style: st, label: label ?? `y = ${pretty(expr)}` });
  d.facts.push(`graph of y = ${expr}`);
}

// circle O r=3 | circle O (2,1) r=3 | circle (0,0) r=2 [radius|diameter] [label=".."]
function stCircle(d, rest) {
  const { pos, opts, kv } = parts(tokenize(rest));
  const st = style({ ...opts, color: takeOpt(kv, "color") });
  const rs = takeOpt(kv, "r") ?? takeOpt(kv, "radius");
  const label = takeOpt(kv, "label");
  noLeftovers(kv, []);
  if (rs == null) fail('give the radius, like "circle O r=3"');
  const m = measure(rs);
  if (!m || !(m.v > 0)) fail("r must be a positive number");
  let c;
  if (pos.length === 2 && pos[0].t === "word") {
    const q = coord(pos[1]);
    c = definePoint(d, pos[0].v, q.x, q.y, true);
  } else if (pos.length === 1 && pos[0].t === "word") {
    c = d.points.get(pos[0].v) || definePoint(d, pos[0].v, 0, 0, true);
    c.dot = true;
  } else if (pos.length === 1 && pos[0].t === "coord") {
    c = coord(pos[0]);
  } else fail('write "circle O r=3" or "circle O (x, y) r=3"');
  d.items.push({ type: "circle", c, r: m.v, style: st, label });
  if (opts.radius || opts.diameter) {
    const a = opts.diameter ? { x: c.x - m.v, y: c.y } : c;
    const b = { x: c.x + m.v, y: c.y };
    d.items.push({ type: "seg", a, b, style: { ...st, width: 2 } });
    d.items.push({ type: "seglabel", a: opts.diameter ? a : c, b, text: opts.diameter ? fmt(2 * m.v) + m.text.replace(/^[\d.-]+/, "") : m.text, above: true });
  }
  d.facts.push(`circle r=${fmt(m.v)} centred at (${fmt(c.x)}, ${fmt(c.y)})`);
}

// label AB "5 cm" | label AB x | label A "A (start)" | label AB - (hide)
function stLabel(d, rest) {
  const toks = tokenize(rest);
  if (toks.length < 2 || toks[0].t !== "word") fail('write "label AB 5 cm" or "label A text"');
  const names = splitNames(toks[0].v);
  const text = rest.slice(rest.indexOf(toks[0].v) + toks[0].v.length).trim().replace(/^"|"$/g, "");
  const shown = text === "-" ? "" : text;
  if (names.length === 1) {
    pt(d, names[0]).label = shown;
  } else if (names.length === 2) {
    pt(d, names[0]);
    pt(d, names[1]);
    d.sideLabels.set(sideKey(names[0], names[1]), shown);
  } else if (names.length === 3) {
    setAngle(d, names, shown, false);
  } else fail("label one point (A), one side (AB) or one angle (ABC)");
}

// angle ABC [label] — arc at B; "angle ABC 90" or right ABC draws the square
function stAngle(d, rest) {
  const eq = rest.match(/^([A-Z][\w']*)\s*=\s*(.*)$/);
  if (eq) rest = `${eq[1]} ${eq[2]}`;
  const toks = tokenize(rest);
  if (!toks.length || toks[0].t !== "word") fail('write "angle ABC" (vertex in the middle) with an optional label');
  const names = splitNames(toks[0].v, 3);
  let text = rest.slice(rest.indexOf(toks[0].v) + toks[0].v.length).trim();
  let color = null;
  const cm = text.match(/\s*\bcolor=(\w+)/);
  if (cm) {
    color = style({ color: cm[1] }).color;
    text = text.replace(cm[0], "").trim();
  }
  const highlight = /\bhighlight\b/.test(text);
  text = text.replace(/\bhighlight\b/, "").trim().replace(/^"|"$/g, "");
  const right = /^(90|90°|right)$/.test(text);
  setAngle(d, names, right ? "" : text && /^\d+(\.\d+)?$/.test(text) ? `${text}°` : text, right, highlight ? C.orange : color);
}

function stRight(d, rest) {
  const toks = tokenize(rest);
  if (toks.length !== 1 || toks[0].t !== "word") fail('write "right ABC" for a right angle at B');
  setAngle(d, splitNames(toks[0].v, 3), "", true);
}

function setAngle(d, [a, v, b], label, right, color = null) {
  pt(d, a);
  pt(d, v);
  pt(d, b);
  const k = angleKey(a, v, b);
  const prev = d.angles.get(k);
  d.angles.set(k, { a, v, b, label, right: right || (!!prev?.right && !label), color });
}

// ticks AB 1 — equal-length marks
function stTicks(d, rest) {
  const toks = tokenize(rest);
  if (!toks.length || toks.length > 2 || toks[0].t !== "word") fail('write "ticks AB 1" (1, 2 or 3 marks)');
  const [p, q] = splitNames(toks[0].v, 2);
  pt(d, p);
  pt(d, q);
  const n = toks[1] ? Math.round(num(toks[1].v, "ticks")) : 1;
  if (n < 1 || n > 3) fail("1, 2 or 3 tick marks");
  d.ticks.set(sideKey(p, q), n);
}

// text (x, y) "words"
function stText(d, rest) {
  const toks = tokenize(rest);
  if (toks.length < 2 || toks[0].t !== "coord") fail('write text (x, y) "words"');
  const at = coord(toks[0]);
  const s = rest.slice(rest.indexOf(")") + 1).trim().replace(/^"|"$/g, "");
  d.items.push({ type: "text", at, text: s });
}

// ---------- Expressions ----------

// Small safe parser for y = f(x): + - * / ^, brackets, implicit
// multiplication (2x, 3(x+1), x sin x), sqrt abs sin cos tan ln log exp,
// pi, e. Never evals strings. Returns x -> number.
export function compileExpr(src) {
  const s = String(src)
    .replace(/[−–]/g, "-")
    .replace(/²/g, "^2")
    .replace(/³/g, "^3")
    .replace(/\*\*/g, "^")
    .replace(/π/g, "pi")
    .replace(/√/g, "sqrt")
    .toLowerCase();
  const toks = s.match(/\d+\.?\d*|\.\d+|[a-z]+|[-+*/^()|]|\S/g) || [];
  let i = 0;
  const peek = () => toks[i];
  const FUN = { sqrt: Math.sqrt, abs: Math.abs, sin: Math.sin, cos: Math.cos, tan: Math.tan, ln: Math.log, log: Math.log10, exp: Math.exp };
  const startsAtom = (t) => t != null && (/^[\d.]/.test(t) || /^[a-z]/.test(t) || t === "(");
  function expr() {
    let f = term();
    while (peek() === "+" || peek() === "-") {
      const op = toks[i++];
      const g = term();
      const h = f;
      f = op === "+" ? (x) => h(x) + g(x) : (x) => h(x) - g(x);
    }
    return f;
  }
  function term() {
    let f = unary();
    for (;;) {
      if (peek() === "*" || peek() === "/") {
        const op = toks[i++];
        const g = unary();
        const h = f;
        f = op === "*" ? (x) => h(x) * g(x) : (x) => h(x) / g(x);
      } else if (startsAtom(peek())) {
        const g = power();
        const h = f;
        f = (x) => h(x) * g(x);
      } else return f;
    }
  }
  function unary() {
    if (peek() === "-") {
      i++;
      const g = unary();
      return (x) => -g(x);
    }
    if (peek() === "+") {
      i++;
      return unary();
    }
    return power();
  }
  function power() {
    const base = atom();
    if (peek() === "^") {
      i++;
      const e = unary();
      return (x) => Math.pow(base(x), e(x));
    }
    return base;
  }
  function atom() {
    const t = toks[i++];
    if (t == null) throw new SpecError(`"${src}" ends too early`);
    if (/^[\d.]/.test(t)) {
      const v = Number(t);
      return () => v;
    }
    if (t === "(") {
      const f = expr();
      if (toks[i++] !== ")") throw new SpecError(`"${src}" is missing a )`);
      return f;
    }
    if (t === "|") {
      const f = expr();
      if (toks[i++] !== "|") throw new SpecError(`"${src}" is missing a closing |`);
      return (x) => Math.abs(f(x));
    }
    if (t === "x") return (x) => x;
    if (t === "pi") return () => Math.PI;
    if (t === "e") return () => Math.E;
    if (FUN[t]) {
      const g = power();
      return (x) => FUN[t](g(x));
    }
    // "xsin" etc: split letters into x and known words
    if (/^x[a-z]+$/.test(t)) {
      toks.splice(i, 0, t.slice(1));
      return (x) => x;
    }
    throw new SpecError(`can't read "${t}" in "${src}"; use x, numbers, + - * / ^, brackets and sqrt, abs, sin, cos, tan, ln, log, exp`);
  }
  const f = expr();
  if (i < toks.length) throw new SpecError(`can't read "${toks.slice(i).join("")}" in "${src}"`);
  return f;
}

// ---------- Rendering ----------

let clipIds = 0;

function render(d) {
  const view = viewBox(d);
  const { sx, sy } = scales(d, view);
  d.unequal = sx !== sy;
  const s = sx;
  const w = (view.x1 - view.x0) * sx;
  const h = (view.y1 - view.y0) * sy;
  const T = (p) => ({ x: (p.x - view.x0) * sx, y: (view.y1 - p.y) * sy });
  let body = "";
  if (d.axes) body += axesSvg(d.axes, view, d.unequal, T);
  const clipped = [];
  const free = [];
  for (const it of d.items) (["fn", "line", "vline", "ray"].includes(it.type) ? clipped : free).push(it);
  if (clipped.length) {
    const id = `plot${++clipIds}`;
    body += `<clipPath id='${id}'><rect x='0' y='0' width='${r1(w)}' height='${r1(h)}'/></clipPath><g clip-path='url(#${id})'>`;
    for (const it of clipped) body += itemSvg(it, view, s, T);
    body += "</g>";
    for (const it of clipped) body += itemLabel(it, view, s, T, w, h);
  }
  for (const it of free) body += itemSvg(it, view, s, T);
  body += marksSvg(d, T);
  body += pointLabels(d, T);
  return (
    `<svg xmlns='http://www.w3.org/2000/svg' viewBox='${-PAD} ${-PAD} ${r1(w + 2 * PAD)} ${r1(h + 2 * PAD)}'>` +
    "<style>.draw{stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:draw .7s ease-out forwards}" +
    "@keyframes draw{to{stroke-dashoffset:0}}.fade{opacity:0;animation:fade .4s .5s ease-out forwards}" +
    "@keyframes fade{to{opacity:1}}</style>" +
    body +
    "</svg>"
  );
}

function viewBox(d) {
  const xs = [];
  const ys = [];
  const add = (p) => {
    xs.push(p.x);
    ys.push(p.y);
  };
  for (const p of d.points.values()) add(p);
  for (const it of d.items) {
    if (it.type === "poly") it.pts.forEach(add);
    if (it.type === "seg" || it.type === "ray" || it.type === "line") [it.a, it.b].forEach(add);
    if (it.type === "circle") {
      add({ x: it.c.x - it.r, y: it.c.y - it.r });
      add({ x: it.c.x + it.r, y: it.c.y + it.r });
    }
    if (it.type === "text") add(it.at);
    if (it.type === "vline") xs.push(it.x);
  }
  const ax = d.axes;
  const hasFn = d.items.some((it) => it.type === "fn");
  let x0;
  let x1;
  let y0;
  let y1;
  if (ax?.x) [x0, x1] = ax.x;
  if (ax?.y) [y0, y1] = ax.y;
  const fnX = d.items.find((it) => it.type === "fn" && it.xr)?.xr;
  if (x0 == null) {
    if (xs.length) {
      x0 = Math.min(...xs);
      x1 = Math.max(...xs);
    } else if (fnX) [x0, x1] = fnX;
    else [x0, x1] = [-5, 5];
    if (ax || hasFn) {
      x0 = Math.floor(Math.min(x0, 0) - 1);
      x1 = Math.ceil(Math.max(x1, 0) + 1);
      if (fnX) [x0, x1] = [Math.min(x0, Math.floor(fnX[0])), Math.max(x1, Math.ceil(fnX[1]))];
      if (!xs.length && !fnX) [x0, x1] = [-5, 5];
    }
  }
  if (y0 == null) {
    const fy = [];
    if (hasFn) {
      for (const it of d.items.filter((q) => q.type === "fn")) {
        const [a, b] = it.xr || [x0, x1];
        for (let k = 0; k <= 100; k++) {
          const v = it.f(a + ((b - a) * k) / 100);
          if (Number.isFinite(v)) fy.push(v);
        }
      }
      // Ignore asymptote spikes: keep the middle 90%.
      fy.sort((p, q) => p - q);
      const lo = fy[Math.floor(fy.length * 0.05)];
      const hi = fy[Math.ceil(fy.length * 0.95) - 1];
      if (fy.length) ys.push(lo, hi);
    }
    if (ys.length) {
      y0 = Math.min(...ys);
      y1 = Math.max(...ys);
    } else [y0, y1] = [-5, 5];
    if (ax || hasFn) {
      y0 = Math.floor(Math.min(y0, 0) - 1);
      y1 = Math.ceil(Math.max(y1, 0) + 1);
    }
  }
  if (ax || hasFn) {
    if (!ax?.x && x1 - x0 < 6) [x0, x1] = [Math.floor((x0 + x1) / 2 - 3), Math.ceil((x0 + x1) / 2 + 3)];
    if (!ax?.y && y1 - y0 < 6) [y0, y1] = [Math.floor((y0 + y1) / 2 - 3), Math.ceil((y0 + y1) / 2 + 3)];
  }
  // Never zero-size; keep a very long, thin figure readable.
  if (x1 - x0 < 1e-9) [x0, x1] = [x0 - 1, x1 + 1];
  if (y1 - y0 < 1e-9) [y0, y1] = [y0 - 1, y1 + 1];
  if (!ax && !hasFn) {
    const span = Math.max(x1 - x0, y1 - y0);
    if (y1 - y0 < span * 0.15) [y0, y1] = [y0 - span * 0.075, y1 + span * 0.075];
    if (x1 - x0 < span * 0.15) [x0, x1] = [x0 - span * 0.075, x1 + span * 0.075];
  }
  return { x0, x1, y0, y1 };
}

// One scale for x and y, so shapes and slopes keep their true
// proportions. A plain graph (no shapes) that would come out long and
// thin gets each axis fitted instead, unless the spec says scale=equal.
function scales(d, view) {
  const xs = view.x1 - view.x0;
  const ys = view.y1 - view.y0;
  const s = Math.min(W / xs, H / ys);
  const shapes = d.items.some((it) => ["poly", "circle"].includes(it.type)) || d.angles.size > 0;
  const mode = d.axes?.scale ?? "auto";
  const extreme = Math.max(xs / ys, ys / xs) > 1.6;
  if (mode === "fit" || (mode === "auto" && d.axes && extreme && !shapes)) {
    return { sx: W / xs, sy: H / ys };
  }
  return { sx: s, sy: s };
}

function niceStep(span) {
  const raw = span / 10;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const m of [1, 2, 5, 10]) if (m * p >= raw) return m * p;
  return 10 * p;
}

function axesSvg(ax, view, unequal, T) {
  const one = niceStep(Math.max(view.x1 - view.x0, view.y1 - view.y0));
  const stepX = ax.step || (unequal ? niceStep(view.x1 - view.x0) : one);
  const stepY = ax.step || (unequal ? niceStep(view.y1 - view.y0) : one);
  let out = "";
  const ticksX = [];
  const ticksY = [];
  for (let k = Math.ceil(view.x0 / stepX - 1e-9); k * stepX <= view.x1 + 1e-9; k++) ticksX.push(+(k * stepX).toFixed(10));
  for (let k = Math.ceil(view.y0 / stepY - 1e-9); k * stepY <= view.y1 + 1e-9; k++) ticksY.push(+(k * stepY).toFixed(10));
  if (ax.grid) {
    for (const v of ticksX) out += lineSvg(T({ x: v, y: view.y0 }), T({ x: v, y: view.y1 }), { stroke: C.dim, width: 1 });
    for (const v of ticksY) out += lineSvg(T({ x: view.x0, y: v }), T({ x: view.x1, y: v }), { stroke: C.dim, width: 1 });
  }
  const yAt = clamp(0, view.y0, view.y1);
  const xAt = clamp(0, view.x0, view.x1);
  const xa = T({ x: view.x0, y: yAt });
  const xb = T({ x: view.x1, y: yAt });
  const ya = T({ x: xAt, y: view.y0 });
  const yb = T({ x: xAt, y: view.y1 });
  out += lineSvg(xa, { x: xb.x + 10, y: xb.y }, { stroke: C.axis, width: 2 });
  out += lineSvg(ya, { x: yb.x, y: yb.y - 10 }, { stroke: C.axis, width: 2 });
  out += `<path d='M${r1(xb.x + 14)} ${r1(xb.y)} l-9 -5 v10 z' fill='${C.axis}'/>`;
  out += `<path d='M${r1(yb.x)} ${r1(yb.y - 14)} l-5 9 h10 z' fill='${C.axis}'/>`;
  out += textSvg(xb.x + 20, xb.y + 5, ax.names[0], { fs: 18, anchor: "start", style: "italic" });
  out += textSvg(yb.x, yb.y - 20, ax.names[1], { fs: 18, style: "italic" });
  const every = Math.ceil(Math.max(ticksX.length, ticksY.length) / 12);
  ticksX.forEach((v, k) => {
    if (Math.abs(v) < 1e-9) return;
    const p = T({ x: v, y: yAt });
    out += lineSvg({ x: p.x, y: p.y - 4 }, { x: p.x, y: p.y + 4 }, { stroke: C.axis, width: 1.5 });
    if (k % every === 0) out += textSvg(p.x, p.y + 19, fmtTick(v), { fs: 13, fill: C.axis });
  });
  ticksY.forEach((v, k) => {
    if (Math.abs(v) < 1e-9) return;
    const p = T({ x: xAt, y: v });
    out += lineSvg({ x: p.x - 4, y: p.y }, { x: p.x + 4, y: p.y }, { stroke: C.axis, width: 1.5 });
    if (k % every === 0) out += textSvg(p.x - 8, p.y + 4.5, fmtTick(v), { fs: 13, fill: C.axis, anchor: "end" });
  });
  if (view.x0 <= 0 && view.x1 >= 0 && view.y0 <= 0 && view.y1 >= 0) {
    const o = T({ x: 0, y: 0 });
    out += textSvg(o.x - 8, o.y + 17, "0", { fs: 13, fill: C.axis, anchor: "end" });
  }
  return out;
}

function itemSvg(it, view, s, T) {
  const st = it.style || {};
  const sty = { stroke: st.color, width: st.width, dash: st.dashed };
  if (it.type === "poly") {
    const P = it.pts.map(T);
    const len = perimeter(P, it.closed);
    return `<path class='draw' style='--len:${r1(len)}' d='M${P.map((p) => `${r1(p.x)} ${r1(p.y)}`).join(" L")}${it.closed ? " Z" : ""}' fill='none' stroke='${sty.stroke}' stroke-width='${sty.width}' stroke-linejoin='round'${sty.dash ? " stroke-dasharray='8 6'" : ""}/>`;
  }
  if (it.type === "seg") return lineSvg(T(it.a), T(it.b), sty);
  if (it.type === "ray" || it.type === "line") {
    const big = 4 * Math.max(view.x1 - view.x0, view.y1 - view.y0);
    const dx = it.b.x - it.a.x;
    const dy = it.b.y - it.a.y;
    const L = Math.hypot(dx, dy);
    const far = { x: it.a.x + (dx / L) * big, y: it.a.y + (dy / L) * big };
    const start = it.type === "line" ? { x: it.a.x - (dx / L) * big, y: it.a.y - (dy / L) * big } : it.a;
    return lineSvg(T(start), T(far), sty);
  }
  if (it.type === "vline") return lineSvg(T({ x: it.x, y: view.y0 - 1 }), T({ x: it.x, y: view.y1 + 1 }), sty);
  if (it.type === "fn") return fnSvg(it, view, T, sty);
  if (it.type === "circle") {
    const c = T(it.c);
    const r = it.r * s;
    let out = `<circle class='draw' style='--len:${r1(2 * Math.PI * r)}' cx='${r1(c.x)}' cy='${r1(c.y)}' r='${r1(r)}' fill='none' stroke='${sty.stroke}' stroke-width='${sty.width}'${sty.dash ? " stroke-dasharray='8 6'" : ""}/>`;
    if (it.label) out += textSvg(c.x + r * 0.72 + 8, c.y - r * 0.72 - 8, it.label, { anchor: "start" });
    return out;
  }
  if (it.type === "seglabel") {
    const a = T(it.a);
    const b = T(it.b);
    const n = normal(a, b);
    const flip = it.above ? (n.y > 0 ? -1 : 1) : 1;
    return textSvg((a.x + b.x) / 2 + n.x * 16 * flip, (a.y + b.y) / 2 + n.y * 16 * flip + 6, it.text);
  }
  if (it.type === "text") {
    const p = T(it.at);
    return textSvg(p.x, p.y + 6, it.text);
  }
  return "";
}

// Labels for clipped items go outside the clip so they aren't cut.
function itemLabel(it, view, s, T, w, h) {
  if (it.type === "fn" && it.label) {
    const pts = samples(it, view).filter((p) => p.y >= view.y0 && p.y <= view.y1);
    if (!pts.length) return "";
    const p = T(pts.at(-1));
    const top = p.y < h / 2;
    return textSvg(clamp(p.x - 10, 0, w), clamp(p.y + (top ? 22 : -12), 14, h), it.label, { anchor: "end", fill: it.style.color, fs: 18 });
  }
  if (it.type === "vline" && it.label) {
    const p = T({ x: it.x, y: view.y1 });
    return textSvg(p.x + 8, p.y + 18, it.label, { anchor: "start", fill: it.style.color, fs: 18 });
  }
  if (it.type === "line" && it.label) {
    const b = T(it.b);
    return textSvg(clamp(b.x + 10, 0, w), clamp(b.y - 12, 12, h), it.label, { anchor: "start", fill: it.style.color, fs: 18 });
  }
  return "";
}

function samples(it, view) {
  const [a, b] = it.xr || [view.x0, view.x1];
  const out = [];
  const N = 400;
  for (let k = 0; k <= N; k++) {
    const x = a + ((b - a) * k) / N;
    out.push({ x, y: it.f(x) });
  }
  return out;
}

function fnSvg(it, view, T, sty) {
  const pts = samples(it, view);
  const span = view.y1 - view.y0;
  const lo = view.y0 - span;
  const hi = view.y1 + span;
  let d = "";
  let pen = false;
  let prev = null;
  for (const p of pts) {
    const ok = Number.isFinite(p.y) && p.y > lo - 50 * span && p.y < hi + 50 * span;
    // Jump across an asymptote (way off the top to way off the bottom): lift the pen.
    const jump = prev && ok && ((prev.y > hi && p.y < lo) || (prev.y < lo && p.y > hi));
    if (!ok || jump) {
      pen = false;
      prev = ok ? p : null;
      if (!ok) continue;
    }
    const q = T({ x: p.x, y: clamp(p.y, lo, hi) });
    d += `${pen ? "L" : "M"}${r1(q.x)} ${r1(q.y)} `;
    pen = true;
    prev = p;
  }
  if (!d) return "";
  return `<path d='${d.trim()}' fill='none' stroke='${sty.stroke}' stroke-width='${sty.width + 0.5}' stroke-linejoin='round' stroke-linecap='round'${sty.dash ? " stroke-dasharray='8 6'" : ""}/>`;
}

function perimeter(P, closed) {
  let L = 0;
  for (let k = 1; k < P.length; k++) L += Math.hypot(P[k].x - P[k - 1].x, P[k].y - P[k - 1].y);
  if (closed) L += Math.hypot(P[0].x - P.at(-1).x, P[0].y - P.at(-1).y);
  return L;
}

function normal(a, b) {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const L = Math.hypot(dx, dy) || 1;
  return { x: dy / L, y: -dx / L };
}

const unit = (v) => {
  const L = Math.hypot(v.x, v.y) || 1;
  return { x: v.x / L, y: v.y / L };
};

// Side labels, tick marks, angle arcs and right-angle squares.
function marksSvg(d, T) {
  let out = "";
  const centroidFor = (k) => {
    const [p, q] = k.split("|");
    const poly = d.polys.find((pl) => sideIn(pl.names, p, q));
    return poly ? T(poly.centroid) : null;
  };
  for (const [k, n] of d.ticks) {
    const [p, q] = k.split("|").map((nm) => T(d.points.get(nm)));
    const u = unit({ x: q.x - p.x, y: q.y - p.y });
    const nn = normal(p, q);
    const m = { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 };
    for (let j = 0; j < n; j++) {
      const off = (j - (n - 1) / 2) * 6;
      const c = { x: m.x + u.x * off, y: m.y + u.y * off };
      out += lineSvg({ x: c.x - nn.x * 7, y: c.y - nn.y * 7 }, { x: c.x + nn.x * 7, y: c.y + nn.y * 7 }, { stroke: C.chalk, width: 2 });
    }
  }
  for (const [k, text] of d.sideLabels) {
    if (!text) continue;
    const [p, q] = k.split("|").map((nm) => T(d.points.get(nm)));
    const m = { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 };
    let nn = normal(p, q);
    const c = centroidFor(k);
    if (c && (m.x - c.x) * nn.x + (m.y - c.y) * nn.y < 0) nn = { x: -nn.x, y: -nn.y };
    if (!c && nn.y > 0) nn = { x: -nn.x, y: -nn.y }; // lone segment: label above it
    const off = 14 + (d.ticks.has(k) ? 8 : 0) + 0.25 * textWidth(text) * Math.abs(nn.x);
    out += textSvg(m.x + nn.x * off, m.y + nn.y * off + 7, text, { cls: "fade" });
  }
  for (const ang of d.angles.values()) {
    const V = T(d.points.get(ang.v));
    const A = T(d.points.get(ang.a));
    const B = T(d.points.get(ang.b));
    const u1 = unit({ x: A.x - V.x, y: A.y - V.y });
    const u2 = unit({ x: B.x - V.x, y: B.y - V.y });
    const shortest = Math.min(Math.hypot(A.x - V.x, A.y - V.y), Math.hypot(B.x - V.x, B.y - V.y));
    const color = ang.color || C.yellow;
    if (ang.right) {
      const z = clamp(shortest * 0.18, 9, 16);
      const p1 = { x: V.x + u1.x * z, y: V.y + u1.y * z };
      const p2 = { x: V.x + (u1.x + u2.x) * z, y: V.y + (u1.y + u2.y) * z };
      const p3 = { x: V.x + u2.x * z, y: V.y + u2.y * z };
      out += `<path d='M${r1(p1.x)} ${r1(p1.y)} L${r1(p2.x)} ${r1(p2.y)} L${r1(p3.x)} ${r1(p3.y)}' fill='none' stroke='${color}' stroke-width='2'/>`;
    } else {
      const r = clamp(shortest * 0.22, 16, 36);
      const p1 = { x: V.x + u1.x * r, y: V.y + u1.y * r };
      const p2 = { x: V.x + u2.x * r, y: V.y + u2.y * r };
      const sweep = u1.x * u2.y - u1.y * u2.x > 0 ? 1 : 0;
      out += `<path d='M${r1(p1.x)} ${r1(p1.y)} A${r1(r)} ${r1(r)} 0 0 ${sweep} ${r1(p2.x)} ${r1(p2.y)}' fill='none' stroke='${color}' stroke-width='2'/>`;
    }
    if (ang.label) {
      const bis = unit({ x: u1.x + u2.x, y: u1.y + u2.y });
      const r = clamp(shortest * 0.22, 16, 36) + 12 + 0.2 * textWidth(ang.label);
      out += textSvg(V.x + bis.x * r, V.y + bis.y * r + 6, ang.label, { fs: 18, fill: color, cls: "fade" });
    }
  }
  return out;
}

function neighbours(d, p) {
  const out = [];
  for (const it of d.items) {
    if (it.type === "poly") {
      const k = it.pts.indexOf(p);
      if (k >= 0) out.push(it.pts[(k + it.pts.length - 1) % it.pts.length], it.pts[(k + 1) % it.pts.length]);
    } else if (["seg", "ray", "line"].includes(it.type)) {
      if (it.a === p) out.push(it.b);
      if (it.b === p) out.push(it.a);
    }
  }
  return out.filter((q) => q.x !== p.x || q.y !== p.y);
}

function sideIn(names, p, q) {
  const n = names.length;
  for (let k = 0; k < n; k++) {
    const a = names[k];
    const b = names[(k + 1) % n];
    if ((a === p && b === q) || (a === q && b === p)) return true;
  }
  return false;
}

// Vertex names pushed away from their shape; plain points get a dot.
function pointLabels(d, T) {
  let out = "";
  for (const p of d.points.values()) {
    const P = T(p);
    // Away from every line that meets the point.
    const nbrs = neighbours(d, p).map((q) => unit({ x: T(q).x - P.x, y: T(q).y - P.y }));
    let dir = { x: 0.7, y: -0.7 };
    if (nbrs.length) {
      const sum = { x: -nbrs.reduce((a, u) => a + u.x, 0), y: -nbrs.reduce((a, u) => a + u.y, 0) };
      if (Math.hypot(sum.x, sum.y) > 0.2) dir = unit(sum);
      else dir = unit({ x: nbrs[0].y, y: -nbrs[0].x }); // on a straight line: go to one side
      if (Math.hypot(sum.x, sum.y) <= 0.2 && dir.y > 0) dir = { x: -dir.x, y: -dir.y };
    }
    if (p.dot) out += `<circle cx='${r1(P.x)}' cy='${r1(P.y)}' r='5' fill='${p.color || C.chalk}'/>`;
    const text = p.label ?? p.name;
    if (!text) continue;
    const off = 16 + (p.dot ? 4 : 0) + 0.3 * textWidth(text) * Math.abs(dir.x);
    out += textSvg(P.x + dir.x * off, P.y + dir.y * off + 7, text, { fs: 20, weight: 700 });
  }
  return out;
}

// ---------- SVG helpers ----------

const r1 = (n) => Math.round(n * 10) / 10;
const textWidth = (s) => String(s).length * 10;

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function textSvg(x, y, s, { fs = 20, fill = C.chalk, anchor = "middle", weight = 400, style = "", cls = "" } = {}) {
  const st = style ? ` font-style='${style}'` : "";
  const c = cls ? ` class='${cls}'` : "";
  return `<text${c} x='${r1(x)}' y='${r1(y)}' font-size='${fs}' fill='${fill}' text-anchor='${anchor}' font-weight='${weight}'${st} ${FONT}>${esc(s)}</text>`;
}

function lineSvg(a, b, { stroke = C.chalk, width = 2, dash = false } = {}) {
  const d = dash ? " stroke-dasharray='8 6'" : "";
  return `<line x1='${r1(a.x)}' y1='${r1(a.y)}' x2='${r1(b.x)}' y2='${r1(b.y)}' stroke='${stroke}' stroke-width='${width}' stroke-linecap='round'${d}/>`;
}

function fmt(v) {
  const r = Math.round(v * 10) / 10;
  return Object.is(r, -0) ? "0" : String(r);
}

// "x^2 - 3*x" -> "x² − 3x" for labels.
function pretty(expr) {
  return expr
    .replace(/\^2(?![\d.])/g, "²")
    .replace(/\^3(?![\d.])/g, "³")
    .replace(/(\d)\s*\*\s*(?=[a-z(])/gi, "$1")
    .replace(/\s*\*\s*/g, "·")
    .replace(/ - /g, " − ");
}

function fmtTick(v) {
  return String(+v.toFixed(6)).replace("-", "−");
}

function summarize(d) {
  const facts = [...d.facts];
  if (d.axes) facts.unshift(`coordinate plane, x to the right and y up${d.unequal ? " (x and y use different scales)" : ""}`);
  const pts = [...d.points.values()].filter((p) => p.dot).map((p) => `${p.name}(${fmt(p.x)}, ${fmt(p.y)})`);
  if (pts.length) facts.push(`points ${pts.join(", ")}`);
  return `${d.unequal ? "Drawn exactly" : "Drawn to scale"}. ${facts.join(". ")}.`.replace(/\.\./g, ".");
}
