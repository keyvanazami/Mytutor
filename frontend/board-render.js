// frontend/board-render.js
//
// Blackboard content for the tutor's showOnBoard / clearBoard tools, and
// the Manim videos explainWithAnimation draws (kind "video", board only:
// the model can't pick it in showOnBoard), and the practice-mode picker
// and problem boards (practiceBoard).
// normalizeBoardArgs, animationBoard, mathSource, svgSrcdoc and the
// LaTeX helpers (textSegments, stripMathDelimiters, latexToPlain,
// mathHtml) are pure (unit tested); renderBoard touches the DOM.
//
// Live models don't always keep prose and LaTeX apart: a 'text' board can
// arrive as "\text{Choose } u \text{ such that } du ..." or with $...$
// pieces, and a 'math' board can arrive wrapped in $...$. textSegments
// splits such text into words (chalk font) and math (KaTeX inline), and
// latexToPlain is the fallback when KaTeX is missing or can't parse it,
// so the board never shows raw backslashes.
//
// Model-written SVG goes into a sandboxed iframe with no allow-scripts,
// so SMIL / CSS animation plays but nothing in it can run code or reach
// the page.

export const BOARD_TOOL_NAMES = Object.freeze(new Set(["showOnBoard", "clearBoard"]));
export const BOARD_KINDS = Object.freeze(["text", "math", "svg"]);
const MAX_CONTENT = 60000;

// Validate tool args. Returns { ok: true, kind, content, caption } or
// { ok: false, error } (the error goes back to the model).
export function normalizeBoardArgs(args) {
  const kind = String(args?.kind ?? "").toLowerCase();
  if (!BOARD_KINDS.includes(kind)) {
    return { ok: false, error: `kind must be one of ${BOARD_KINDS.join(", ")}` };
  }
  const content = String(args?.content ?? "").trim();
  if (!content) return { ok: false, error: "content is empty" };
  if (content.length > MAX_CONTENT) return { ok: false, error: "content is too long" };
  if (kind === "svg" && !/^<svg[\s>]/i.test(content.replace(/^<\?xml[^>]*>\s*/i, ""))) {
    return { ok: false, error: "svg content must be a single <svg> element" };
  }
  const caption = args?.caption == null ? "" : String(args.caption).trim().slice(0, 300);
  return { ok: true, kind, content, caption };
}

// Board for a finished animation (server "animation_ready"), or null if
// the URL isn't one of ours.
const ANIMATION_URL = /^\/api\/animations\/[0-9a-f]{16}\.mp4$/;
export function animationBoard(msg) {
  const src = String(msg?.url ?? "");
  if (!ANIMATION_URL.test(src)) return null;
  return { kind: "video", src, caption: String(msg?.concept ?? "").trim().slice(0, 300) };
}

// Practice mode boards from the server ("practice_board", built by
// python_backend/practice.py): a picker of courses or units the student
// can tap, or a practice problem with its unit as a heading. Returns a
// clean board or null.
const PRACTICE_ID = /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/;
const clip = (v, n) => String(v ?? "").trim().slice(0, n);
export function practiceBoard(board) {
  if (board?.kind === "practice_menu") {
    const items = [];
    for (const it of Array.isArray(board.items) ? board.items.slice(0, 24) : []) {
      const item = {
        kicker: clip(it?.kicker, 40),
        label: clip(it?.label, 120),
        sub: clip(it?.sub, 200),
        badge: clip(it?.badge, 20),
      };
      if (!item.label) continue;
      if (it.back === true) item.back = true;
      else if (PRACTICE_ID.test(String(it.unit ?? ""))) item.unit = String(it.unit);
      else if (PRACTICE_ID.test(String(it.course ?? ""))) item.course = String(it.course);
      else continue;
      items.push(item);
    }
    if (!items.length) return null;
    return { kind: "practice_menu", title: clip(board.title, 120), items, caption: clip(board.caption, 300) };
  }
  if (board?.kind === "practice_problem") {
    const content = clip(board.content, 2000);
    if (!content) return null;
    return {
      kind: "practice_problem",
      heading: clip(board.heading, 200),
      level: clip(board.level, 40),
      content,
      caption: clip(board.caption, 300),
    };
  }
  return null;
}

// What a tap on a picker tile sends to the server, or null.
export function practicePick(dataset) {
  if (dataset?.practiceBack === "1") return { type: "practice_pick", back: true };
  if (dataset?.practiceUnit) return { type: "practice_pick", unit: dataset.practiceUnit };
  if (dataset?.practiceCourse) return { type: "practice_pick", course: dataset.practiceCourse };
  return null;
}

function practiceMenu(board, katex) {
  const wrap = document.createElement("div");
  wrap.className = "practice-menu";
  if (board.title) {
    const h = document.createElement("h2");
    h.className = "practice-title";
    h.textContent = board.title;
    wrap.appendChild(h);
  }
  const grid = document.createElement("div");
  grid.className = "practice-grid";
  if (board.items.length > 6) {
    grid.classList.add("is-dense");
    wrap.classList.add("is-dense");
  }
  for (const it of board.items) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "practice-tile" + (it.back ? " is-back" : "");
    if (it.back) btn.dataset.practiceBack = "1";
    else if (it.unit) btn.dataset.practiceUnit = it.unit;
    else btn.dataset.practiceCourse = it.course;
    if (it.kicker || it.badge) {
      const top = document.createElement("span");
      top.className = "practice-top";
      const k = document.createElement("span");
      k.className = "practice-kicker";
      k.textContent = it.kicker;
      top.appendChild(k);
      if (it.badge) {
        const b = document.createElement("span");
        b.className = "practice-badge";
        b.textContent = it.badge;
        top.appendChild(b);
      }
      btn.appendChild(top);
    }
    const label = document.createElement("span");
    label.className = "practice-label";
    label.textContent = it.label;
    btn.appendChild(label);
    if (it.sub) {
      const sub = document.createElement("span");
      sub.className = "practice-sub";
      sub.textContent = it.sub;
      btn.appendChild(sub);
    }
    grid.appendChild(btn);
  }
  wrap.appendChild(grid);
  return wrap;
}

function practiceProblem(board, katex) {
  const wrap = document.createElement("div");
  wrap.className = "practice-problem";
  if (board.heading || board.level) {
    const h = document.createElement("p");
    h.className = "practice-heading";
    h.textContent = board.heading + (board.level ? `  ·  ${board.level}` : "");
    wrap.appendChild(h);
  }
  wrap.appendChild(textParagraph(board.content, katex, "board-text practice-text"));
  return wrap;
}

// KaTeX ignores \\ in display mode unless it sits inside an environment,
// so multi-line math (as the tool description invites) gets wrapped.
export function mathSource(latex) {
  if (latex.includes("\\\\") && !latex.includes("\\begin{")) {
    return `\\begin{gathered}${latex}\\end{gathered}`;
  }
  return latex;
}

// --- LaTeX in board text -------------------------------------------------

// $$..$$, \[..\], \(..\) or $..$ (single $ only when it hugs its content
// and isn't followed by a digit, so "$5 and $10" stays text).
const MATH_DELIMS = /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)/g;
const LATEX_HINT = /\\[A-Za-z]|\^/;
const TEXT_CMD = /\\(?:text|textrm|textit|textbf|textsf|mathrm|mbox)\s*\{/g;
// A plain word of two or more letters, maybe with quotes or punctuation.
// A number that ends a phrase ("by 2:") also stays text.
const WORD = /^(?:[("'\u201c\u2018]?[A-Za-z][A-Za-z'\u2019-]*[A-Za-z][.,;:!?'")\u201d\u2019]*|\d+(?:\.\d+)?[,;:!?]+)$/;

// Remove $..$, $$..$$, \[..\] or \(..\) around a whole math board.
export function stripMathDelimiters(latex) {
  let s = String(latex ?? "").trim();
  for (const [open, close] of [["$$", "$$"], ["\\[", "\\]"], ["\\(", "\\)"], ["$", "$"]]) {
    if (s.length > open.length + close.length && s.startsWith(open) && s.endsWith(close)) {
      const inner = s.slice(open.length, s.length - close.length);
      // "$a$ and $b$" is two pieces, not one wrapped expression.
      if (open === "$" && inner.includes("$")) continue;
      return inner.trim();
    }
  }
  return s;
}

// True when a math board is really a sentence with $..$ pieces in it.
export function hasInlineMath(text) {
  MATH_DELIMS.lastIndex = 0;
  return MATH_DELIMS.test(String(text ?? ""));
}

// Index just past the brace group that opens at s[open] ("{"), or -1.
function closeBrace(s, open) {
  let depth = 0;
  for (let i = open; i < s.length; i++) {
    if (s[i] === "\\") i++;
    else if (s[i] === "{") depth++;
    else if (s[i] === "}" && --depth === 0) return i + 1;
  }
  return -1;
}

// Math with its surrounding spaces kept as text (so words don't touch).
function pushMath(out, chunk) {
  const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(chunk);
  if (m[1]) out.push({ type: "text", value: m[1] });
  if (m[2]) out.push({ type: "math", value: m[2] });
  if (m[3]) out.push({ type: "text", value: m[3] });
}

// Text with no $ delimiters that may still hold LaTeX.
function undelimited(s, out) {
  if (!LATEX_HINT.test(s)) {
    out.push({ type: "text", value: s });
    return;
  }
  TEXT_CMD.lastIndex = 0;
  if (TEXT_CMD.test(s)) {
    // Written as one LaTeX expression: \text{...} pieces are the words,
    // everything between them is math.
    TEXT_CMD.lastIndex = 0;
    let at = 0;
    let m;
    while ((m = TEXT_CMD.exec(s))) {
      const end = closeBrace(s, m.index + m[0].length - 1);
      if (end < 0) break;
      pushMath(out, s.slice(at, m.index));
      out.push({ type: "text", value: s.slice(m.index + m[0].length, end - 1) });
      at = end;
      TEXT_CMD.lastIndex = end;
    }
    pushMath(out, s.slice(at));
    return;
  }
  // Words mixed with bare LaTeX ("Divide by 2: \frac{2x}{2} = 3"): split on
  // spaces outside braces; plain words stay text, runs of the rest are math.
  const tokens = [];
  let depth = 0;
  let cur = "";
  for (let i = 0; i < s.length; i++) {
    let ch = s[i];
    const escaped = ch === "\\" && i + 1 < s.length;
    if (!escaped) {
      if (ch === "{") depth++;
      else if (ch === "}") depth = Math.max(0, depth - 1);
    }
    const space = !escaped && /\s/.test(ch) && depth === 0;
    if (cur && space !== /^\s/.test(cur)) {
      tokens.push(cur);
      cur = "";
    }
    if (escaped) ch += s[++i];
    cur += ch;
  }
  if (cur) tokens.push(cur);
  let run = "";
  let gap = "";
  for (const tok of tokens) {
    if (/^\s/.test(tok)) {
      gap += tok;
    } else if (WORD.test(tok)) {
      if (run) out.push({ type: "math", value: run });
      run = "";
      out.push({ type: "text", value: gap + tok });
      gap = "";
    } else {
      if (run) run += gap;
      else if (gap) out.push({ type: "text", value: gap });
      run += tok;
      gap = "";
    }
  }
  if (run) out.push({ type: "math", value: run });
  if (gap) out.push({ type: "text", value: gap });
}

// Split board text into [{ type: "text" | "math", value }]. Plain text
// comes back as one text segment, unchanged.
export function textSegments(content) {
  const s = String(content ?? "");
  const out = [];
  let at = 0;
  MATH_DELIMS.lastIndex = 0;
  let m;
  while ((m = MATH_DELIMS.exec(s))) {
    if (m.index > at) undelimited(s.slice(at, m.index), out);
    const math = (m[1] ?? m[2] ?? m[3] ?? m[4]).trim();
    if (math) out.push({ type: "math", value: math });
    at = m.index + m[0].length;
  }
  if (at < s.length) undelimited(s.slice(at), out);
  // Merge neighbours of the same type.
  const merged = [];
  for (const seg of out) {
    const last = merged[merged.length - 1];
    if (last && last.type === seg.type) last.value += (seg.type === "math" ? " " : "") + seg.value;
    else merged.push({ ...seg });
  }
  // \text{Choose } u ... leaves doubled spaces around the math.
  if (merged.length > 1) {
    for (const seg of merged) if (seg.type === "text") seg.value = seg.value.replace(/ {2,}/g, " ");
  }
  return merged;
}

const SYMBOLS = {
  cdot: "\u00b7", times: "\u00d7", div: "\u00f7", pm: "\u00b1", mp: "\u2213",
  le: "\u2264", leq: "\u2264", ge: "\u2265", geq: "\u2265", neq: "\u2260", ne: "\u2260",
  approx: "\u2248", lt: "<", gt: ">", pi: "\u03c0", theta: "\u03b8", alpha: "\u03b1",
  beta: "\u03b2", gamma: "\u03b3", Delta: "\u0394", delta: "\u03b4", lambda: "\u03bb",
  mu: "\u03bc", sigma: "\u03c3", infty: "\u221e", int: "\u222b", sum: "\u03a3",
  to: "\u2192", rightarrow: "\u2192", Rightarrow: "\u21d2", implies: "\u21d2",
  circ: "\u00b0", degree: "\u00b0", angle: "\u2220", triangle: "\u25b3",
  ldots: "\u2026", dots: "\u2026", cdots: "\u22ef", quad: " ", qquad: "  ",
  left: "", right: "", displaystyle: "", limits: "",
};
const SUPERSCRIPT = { 0: "\u2070", 1: "\u00b9", 2: "\u00b2", 3: "\u00b3", 4: "\u2074", 5: "\u2075", 6: "\u2076", 7: "\u2077", 8: "\u2078", 9: "\u2079", "-": "\u207b", n: "\u207f" };

const group = (x) => (x.trim().length > 1 ? `(${x.trim()})` : x.trim());
function power(x) {
  const t = x.trim();
  if ([...t].every((c) => c in SUPERSCRIPT)) return [...t].map((c) => SUPERSCRIPT[c]).join("");
  return "^" + group(t);
}

// Readable plain text for LaTeX, for when KaTeX can't render it.
export function latexToPlain(latex) {
  let s = String(latex ?? "");
  const B = "\\{([^{}]*)\\}"; // one innermost brace group
  const rules = [
    [new RegExp(`\\\\(?:text\\w*|math\\w*|mbox|operatorname)\\s*${B}`, "g"), "$1"],
    [new RegExp(`\\\\color\\s*${B}\\s*${B}`, "g"), "$2"],
    [new RegExp(`\\\\[dt]?frac\\s*${B}\\s*${B}`, "g"), (_, a, b) => `${group(a)}/${group(b)}`],
    [new RegExp(`\\\\sqrt\\s*${B}`, "g"), (_, a) => `\u221a${group(a)}`],
    [new RegExp(`\\^\\s*${B}`, "g"), (_, a) => power(a)],
    [new RegExp(`_\\s*${B}`, "g"), (_, a) => `_${group(a)}`],
  ];
  for (let changed = true; changed; ) {
    changed = false;
    for (const [re, to] of rules) {
      const next = s.replace(re, to);
      if (next !== s) {
        s = next;
        changed = true;
      }
    }
  }
  s = s
    .replace(/\^([0-9n])/g, (_, c) => SUPERSCRIPT[c])
    .replace(/\\color\s*\{[^{}]*\}/g, "")
    .replace(/\\\\/g, "\n")
    .replace(/\\[,;:! ]/g, " ")
    .replace(/\\([A-Za-z]+)/g, (_, name) => SYMBOLS[name] ?? name)
    .replace(/\\([{}$%&#_])/g, "$1")
    .replace(/[{}&]/g, "")
    .replace(/[ \t]+/g, " ")
    .replace(/ ?\n ?/g, "\n");
  return s.trim();
}

// KaTeX HTML for one piece of math, or null when KaTeX is missing or
// couldn't parse it (throwOnError: false renders a red error span).
export function mathHtml(latex, katex, { display = false } = {}) {
  if (!katex) return null;
  let html;
  try {
    html = katex.renderToString(display ? mathSource(latex) : latex, {
      displayMode: display,
      throwOnError: false,
      trust: false,
    });
  } catch {
    return null;
  }
  return html.includes("katex-error") ? null : html;
}

// A paragraph of board text or caption, with any LaTeX in it rendered.
function textParagraph(content, katex, className = "board-text") {
  const p = document.createElement("p");
  p.className = className;
  for (const seg of textSegments(content)) {
    if (seg.type === "text") {
      p.appendChild(document.createTextNode(seg.value));
      continue;
    }
    const html = mathHtml(seg.value, katex);
    if (html) {
      const span = document.createElement("span");
      span.className = "board-inline-math";
      span.innerHTML = html;
      p.appendChild(span);
    } else {
      p.appendChild(document.createTextNode(latexToPlain(seg.value)));
    }
  }
  return p;
}

// Full HTML document for the sandboxed SVG iframe: SVG scaled to fit,
// chalkboard-transparent background.
export function svgSrcdoc(svg) {
  return (
    "<!doctype html><html><head><meta charset='utf-8'><style>" +
    "html,body{margin:0;height:100%;background:transparent;overflow:hidden}" +
    "body{display:flex;align-items:center;justify-content:center;color:#f3f1e7}" +
    "svg{max-width:100%;max-height:100%;width:100%;height:100%}" +
    "</style></head><body>" +
    svg +
    "</body></html>"
  );
}

export function renderBoard(container, board, { katex } = {}) {
  // Re-create the node so the fade-in animation replays.
  const next = container.cloneNode(false);
  if (board) {
    const latex = board.kind === "math" ? stripMathDelimiters(board.content) : "";
    if (board.kind === "text" || (board.kind === "math" && hasInlineMath(latex))) {
      next.appendChild(textParagraph(board.content, katex));
    } else if (board.kind === "math") {
      const html = mathHtml(latex, katex, { display: true });
      if (html) {
        const div = document.createElement("div");
        div.className = "board-math";
        div.innerHTML = html;
        next.appendChild(div);
      } else {
        const p = document.createElement("p");
        p.className = "board-text";
        p.textContent = latexToPlain(latex);
        next.appendChild(p);
      }
    } else if (board.kind === "svg") {
      const frame = document.createElement("iframe");
      frame.className = "board-svg";
      frame.setAttribute("sandbox", "");
      frame.setAttribute("title", board.caption || "Tutor drawing");
      frame.srcdoc = svgSrcdoc(board.content);
      next.appendChild(frame);
    } else if (board.kind === "practice_menu") {
      next.appendChild(practiceMenu(board, katex));
    } else if (board.kind === "practice_problem") {
      next.appendChild(practiceProblem(board, katex));
    } else if (board.kind === "video") {
      // Muted + playsinline so iPad Safari autoplays it in place.
      const video = document.createElement("video");
      video.className = "board-video";
      video.muted = true;
      video.autoplay = true;
      video.playsInline = true;
      video.controls = true;
      video.setAttribute("playsinline", "");
      video.src = board.src;
      next.appendChild(video);
    }
    if (board.caption) {
      next.appendChild(textParagraph(board.caption, katex, "board-caption"));
    }
  }
  container.replaceWith(next);
  return next;
}
