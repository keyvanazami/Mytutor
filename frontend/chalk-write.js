// frontend/chalk-write.js
//
// "Chalk writing" for the board: after renderBoard draws a text, math or
// practice board (and any caption), the words and KaTeX glyphs appear one
// after another while a chalk stick moves along the line, instead of the
// whole board popping in at once.
//
// It is purely visual and starts after the board is already in the DOM,
// so the tool_response and the tutor's speech are never held up. The
// whole write is capped (maxMs, default 2.8 s) so a long hint can't lag
// behind the spoken one, and a tap on the board finishes it at once.
//
// Tunables (URL param wins over localStorage):
//   ?chalk=0            or localStorage "mytutor.chalk" = "0"  -> off
//   ?chalkMs=1200       or localStorage "mytutor.chalkMs"      -> cap in ms
// prefers-reduced-motion also turns it off.
//
// chalkSettings and chalkDuration are pure (unit tested); chalkWrite
// touches the DOM.

export const CHALK_DEFAULTS = Object.freeze({ msPerUnit: 55, minMs: 800, maxMs: 2800 });

const OFF = /^(?:0|off|false|no)$/i;

// Read the on/off switch and the cap from the URL and localStorage.
export function chalkSettings(search = "", storage = null, { reducedMotion = false } = {}) {
  const params = new URLSearchParams(search);
  const get = (key, param) => {
    if (params.has(param)) return params.get(param);
    try {
      return storage?.getItem(key) ?? null;
    } catch {
      return null;
    }
  };
  const flag = get("mytutor.chalk", "chalk");
  const on = flag != null ? !OFF.test(flag) : !reducedMotion;
  const ms = Number(get("mytutor.chalkMs", "chalkMs"));
  const maxMs = Number.isFinite(ms) && ms > 0 ? Math.min(ms, 10000) : CHALK_DEFAULTS.maxMs;
  return { on, msPerUnit: CHALK_DEFAULTS.msPerUnit, minMs: Math.min(CHALK_DEFAULTS.minMs, maxMs), maxMs };
}

// Total write time for n units (characters / glyphs).
export function chalkDuration(n, { msPerUnit, minMs, maxMs } = CHALK_DEFAULTS) {
  if (!(n > 0)) return 0;
  return Math.round(Math.min(maxMs, Math.max(minMs, n * msPerUnit)));
}

const TARGETS = ".board-text:not(.board-idle), .board-math, .board-caption";
const KATEX_STROKES = ".frac-line, .rule, .overline-line, .underline-line, .hline";
const VISIBLE = /[^\s​]/;

// KaTeX glyphs to reveal: leaf spans with a visible character, rule lines
// (fraction bars, overlines) and SVG pieces (sqrt, arrows), left to right
// within each .base (a KaTeX row chunk).
function katexUnits(katexEl) {
  const html = katexEl.querySelector(".katex-html") ?? katexEl;
  const units = [];
  for (const base of html.querySelectorAll(".base")) {
    const found = [];
    const walk = (el) => {
      if (el.tagName === "svg" || el.tagName === "SVG") {
        found.push(el);
        return;
      }
      if (!el.children.length) {
        if (VISIBLE.test(el.textContent) || el.matches(KATEX_STROKES)) found.push(el);
        return;
      }
      for (const c of el.children) walk(c);
    };
    walk(base);
    const left = new Map(found.map((el) => [el, el.getBoundingClientRect().left]));
    found.sort((a, b) => left.get(a) - left.get(b));
    units.push(...found);
  }
  return units;
}

// Split a text node into one span per visible character (spaces stay
// plain text so wrapping and pre-wrap are unchanged).
function splitText(node, units) {
  const text = node.nodeValue;
  if (!VISIBLE.test(text)) return;
  const frag = document.createDocumentFragment();
  let gap = "";
  for (const ch of text) {
    if (!VISIBLE.test(ch)) {
      gap += ch;
      continue;
    }
    if (gap) frag.appendChild(document.createTextNode(gap));
    gap = "";
    const span = document.createElement("span");
    span.className = "chalk-ch";
    span.textContent = ch;
    frag.appendChild(span);
    units.push(span);
  }
  if (gap) frag.appendChild(document.createTextNode(gap));
  node.replaceWith(frag);
}

function collect(node, units) {
  if (node.nodeType === 3) return splitText(node, units);
  if (node.nodeType !== 1) return;
  if (node.classList.contains("katex")) {
    units.push(...katexUnits(node));
    return;
  }
  for (const child of Array.from(node.childNodes)) collect(child, units);
}

// Animate the board's writing. Returns { finish() } (also run on a tap,
// or by itself when the board is replaced).
export function chalkWrite(root, settings = CHALK_DEFAULTS) {
  const none = { finish() {} };
  if (!root || settings.on === false) return none;
  const targets = Array.from(root.querySelectorAll(TARGETS));
  if (!targets.length) return none;

  // Units grouped per target, so the chalk can take each target's ink.
  const units = [];
  for (const t of targets) {
    const ink = getComputedStyle(t).color;
    const mine = [];
    collect(t, mine);
    for (const el of mine) units.push({ el, ink });
  }
  if (!units.length) return none;
  for (const u of units) u.el.classList.add("chalk-pending");

  const chalk = document.createElement("div");
  chalk.className = "chalk-stick";
  chalk.setAttribute("aria-hidden", "true");
  root.appendChild(chalk);

  const total = chalkDuration(units.length, settings);
  let shown = 0;
  let raf = 0;
  let start = 0;
  let done = false;

  const place = (u) => {
    const box = root.getBoundingClientRect();
    const r = u.el.getBoundingClientRect();
    chalk.style.transform = `translate(${r.right - box.left}px, ${r.bottom - box.top}px)`;
    chalk.style.setProperty("--chalk-tip", u.ink);
  };
  const finish = () => {
    if (done) return;
    done = true;
    cancelAnimationFrame(raf);
    for (const u of units) u.el.classList.remove("chalk-pending");
    // Leave the chalk resting at the end for a beat, then fade it.
    setTimeout(() => chalk.classList.add("is-done"), 350);
    setTimeout(() => chalk.remove(), 700);
    root.removeEventListener("pointerdown", finish);
  };
  const tick = (now) => {
    if (done) return;
    if (!root.isConnected) return finish();
    start ||= now;
    const want = Math.min(units.length, Math.ceil(((now - start) / total) * units.length));
    while (shown < want) units[shown++].el.classList.remove("chalk-pending");
    if (shown) place(units[shown - 1]);
    if (shown) chalk.classList.remove("is-first");
    if (shown >= units.length) return finish();
    raf = requestAnimationFrame(tick);
  };
  place(units[0]);
  chalk.classList.add("is-first");
  root.addEventListener("pointerdown", finish);
  raf = requestAnimationFrame(tick);
  return { finish };
}
