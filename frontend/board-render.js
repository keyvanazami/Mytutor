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

// Which board the "Back to the problem" button returns to after an
// animation: the board showing just before the first clip (a second
// clip in a row keeps the same one), or null when the next board isn't
// a clip (anything else on the board replaces the way back).
export function boardToReturnTo(saved, current, next) {
  if (next?.kind !== "video") return null;
  if (current && current.kind !== "video") return current;
  return saved ?? null;
}

// Practice mode boards from the server ("practice_board", built by
// python_backend/practice.py): a picker of courses or units the student
// can tap, or a practice problem with its unit as a heading. Returns a
// clean board or null.
const PRACTICE_ID = /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/;
const clip = (v, n) => String(v ?? "").trim().slice(0, n);
// Unit tile dots: no dot for a unit not started yet.
export const UNIT_STATES = { working: "Working on it", getting: "Getting there", got: "Got it" };
export function practiceBoard(board) {
  if (board?.kind === "practice_menu") {
    const items = [];
    for (const it of Array.isArray(board.items) ? board.items.slice(0, 40) : []) {
      const item = {
        kicker: clip(it?.kicker, 40),
        label: clip(it?.label, 120),
        sub: clip(it?.sub, 200),
        badge: clip(it?.badge, 20),
      };
      if (!item.label) continue;
      const group = clip(it?.group, 40);
      if (group) item.group = group;
      const keywords = clip(it?.keywords, 400);
      if (keywords) item.keywords = keywords;
      if (it.back === true) item.back = true;
      else if (PRACTICE_ID.test(String(it.unit ?? ""))) {
        item.unit = String(it.unit);
        // How well this learner knows the unit (python_backend/mastery.py).
        if (UNIT_STATES[it.state]) item.state = it.state;
      }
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

// ---- Course picker organisation (pure, unit tested) ----
//
// Course tiles carry a subject "group" (python_backend/practice.py
// COURSE_SUBJECT). The picker shows them under subject headings, with
// the student's recent courses pinned on top, a search box and subject
// chips to narrow the list (18 courses is a lot on a phone).

export const RECENT_GROUP = "Recent";
export const MAX_RECENT = 3;

// [{ group, items }] in first-seen order; items without a group go in "".
export function groupPracticeItems(items) {
  const groups = [];
  const byName = new Map();
  for (const it of items ?? []) {
    const name = it.group ?? "";
    if (!byName.has(name)) {
      const g = { group: name, items: [] };
      byName.set(name, g);
      groups.push(g);
    }
    byName.get(name).items.push(it);
  }
  return groups;
}

// Does a tile match what the student typed? Every word has to appear
// at the start of a word in the label, blurb, subject or keywords, so
// "phys c" finds both Physics C courses and "chem" finds Chemistry.
export function matchPracticeItem(item, query) {
  const words = String(query ?? "").toLowerCase().match(/[a-z0-9&]+/g);
  if (!words) return true;
  const hay = ` ${[item.label, item.sub, item.group, item.keywords].join(" ").toLowerCase()}`
    .replace(/[^a-z0-9&]+/g, " ");
  return words.every((w) => hay.includes(` ${w}`));
}

// The course a unit id belongs to: "physics-c-mech-3" -> "physics-c-mech".
export function courseOfUnit(unitId) {
  const m = /^(.+)-\d+$/.exec(String(unitId ?? ""));
  return m ? m[1] : "";
}

// Most recent first, no repeats, at most MAX_RECENT, only valid ids.
export function rememberCourse(recent, courseId) {
  const id = String(courseId ?? "");
  const old = (Array.isArray(recent) ? recent : []).filter((c) => PRACTICE_ID.test(String(c)));
  if (!PRACTICE_ID.test(id)) return old.slice(0, MAX_RECENT);
  return [id, ...old.filter((c) => c !== id)].slice(0, MAX_RECENT);
}

// A course picker with copies of the recent courses' tiles pinned in a
// "Recent" group at the top. Other boards (unit lists, problems) and
// ungrouped menus come back unchanged.
export function withRecentCourses(board, recent) {
  if (board?.kind !== "practice_menu" || !board.items.some((it) => it.course && it.group)) return board;
  const pinned = [];
  for (const id of Array.isArray(recent) ? recent.slice(0, MAX_RECENT) : []) {
    const it = board.items.find((i) => i.course === id);
    if (it) pinned.push({ ...it, group: RECENT_GROUP, recent: true });
  }
  if (!pinned.length) return board;
  return { ...board, items: [...pinned, ...board.items.filter((i) => !i.recent)] };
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
  const dense = board.items.length > 6;
  if (dense) wrap.classList.add("is-dense");
  const groups = groupPracticeItems(board.items);
  const grouped = groups.some((g) => g.group);
  if (!grouped) {
    wrap.appendChild(practiceGrid(board.items, dense));
    return wrap;
  }

  // Search box + subject chips, then one section per subject.
  wrap.classList.add("is-grouped");
  const tools = document.createElement("div");
  tools.className = "practice-tools";
  const search = document.createElement("input");
  search.type = "search";
  search.className = "practice-search";
  search.placeholder = "Find a course";
  search.setAttribute("aria-label", "Find a course");
  search.autocomplete = "off";
  search.enterKeyHint = "search";
  tools.appendChild(search);
  const chips = document.createElement("div");
  chips.className = "practice-chips";
  chips.setAttribute("role", "group");
  chips.setAttribute("aria-label", "Subjects");
  const subjects = ["All", ...groups.map((g) => g.group).filter((g) => g && g !== RECENT_GROUP)];
  for (const name of subjects) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "practice-chip";
    chip.dataset.subject = name;
    chip.textContent = name;
    chip.setAttribute("aria-pressed", String(name === "All"));
    chips.appendChild(chip);
  }
  tools.appendChild(chips);
  wrap.appendChild(tools);

  const sections = [];
  for (const g of groups) {
    const sec = document.createElement("section");
    sec.className = "practice-section" + (g.group === RECENT_GROUP ? " is-recent" : "");
    sec.dataset.subject = g.group;
    if (g.group) {
      const h = document.createElement("h3");
      h.className = "practice-group";
      h.textContent = g.group;
      sec.appendChild(h);
    }
    const grid = practiceGrid(g.items, dense);
    sec.appendChild(grid);
    wrap.appendChild(sec);
    sections.push({ sec, group: g.group, tiles: [...grid.children].map((el, i) => ({ el, item: g.items[i] })) });
  }
  const empty = document.createElement("p");
  empty.className = "practice-empty";
  empty.textContent = "No course matches. Try another word, or just tell me.";
  empty.hidden = true;
  wrap.appendChild(empty);

  let subject = "All";
  const apply = () => {
    const q = search.value;
    let shown = 0;
    for (const s of sections) {
      // Recent is a shortcut: hide it while narrowing so nothing shows twice.
      const inSubject = subject === "All" ? !(q.trim() && s.group === RECENT_GROUP) : s.group === subject;
      let n = 0;
      for (const t of s.tiles) {
        const back = Boolean(t.item.back);
        const on = back || (inSubject && matchPracticeItem(t.item, q));
        t.el.hidden = !on;
        if (on && !back) n++;
      }
      s.sec.hidden = n === 0 && !s.tiles.some((t) => t.item.back);
      shown += n;
    }
    empty.hidden = shown > 0;
  };
  search.addEventListener("input", apply);
  // Enter on a search with one match picks it.
  search.addEventListener("keydown", (ev) => {
    if (ev.key !== "Enter") return;
    const vis = sections.flatMap((s) => s.tiles).filter((t) => !t.el.hidden && !t.item.back && !t.item.recent);
    if (vis.length === 1) vis[0].el.click();
  });
  chips.addEventListener("click", (ev) => {
    const chip = ev.target.closest?.(".practice-chip");
    if (!chip) return;
    subject = chip.dataset.subject;
    for (const c of chips.children) c.setAttribute("aria-pressed", String(c === chip));
    apply();
  });
  return wrap;
}

function practiceGrid(items, dense) {
  const grid = document.createElement("div");
  grid.className = "practice-grid" + (dense ? " is-dense" : "");
  for (const it of items) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "practice-tile" + (it.back ? " is-back" : "");
    if (it.back) btn.dataset.practiceBack = "1";
    else if (it.unit) btn.dataset.practiceUnit = it.unit;
    else btn.dataset.practiceCourse = it.course;
    if (it.kicker || it.badge || it.state) {
      const top = document.createElement("span");
      top.className = "practice-top";
      const k = document.createElement("span");
      k.className = "practice-kicker";
      k.textContent = it.kicker;
      top.appendChild(k);
      if (it.state) {
        const d = document.createElement("span");
        d.className = `practice-dot is-${it.state}`;
        d.title = UNIT_STATES[it.state];
        d.setAttribute("aria-label", UNIT_STATES[it.state]);
        top.appendChild(d);
      }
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
  return grid;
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

// Append words + rendered LaTeX for `content` to `parent`.
function appendMathText(parent, content, katex) {
  for (const seg of textSegments(content)) {
    if (seg.type === "text") {
      parent.appendChild(document.createTextNode(seg.value));
      continue;
    }
    const html = mathHtml(seg.value, katex);
    if (html) {
      const span = document.createElement("span");
      span.className = "board-inline-math";
      span.innerHTML = html;
      parent.appendChild(span);
    } else {
      parent.appendChild(document.createTextNode(latexToPlain(seg.value)));
    }
  }
}

// A paragraph of board text or caption, with any LaTeX in it rendered.
function textParagraph(content, katex, className = "board-text") {
  const p = document.createElement("p");
  p.className = className;
  appendMathText(p, content, katex);
  return p;
}

// Streaming text (voice captions, transcript) can end inside math whose
// closing delimiter hasn't arrived yet: "so $\frac{x". Split it into the
// part that can be rendered now and the still-open tail (from its opening
// delimiter on). A lone "$" before a digit or space is money, not math.
const OPEN_MATH = /\$\$|\\\[|\\\(|\$(?=[^\s\d$])/;
export function splitOpenMath(text) {
  const s = String(text ?? "");
  let at = 0;
  MATH_DELIMS.lastIndex = 0;
  let m;
  while ((m = MATH_DELIMS.exec(s))) at = m.index + m[0].length;
  const i = s.slice(at).search(OPEN_MATH);
  if (i < 0) return { done: s, open: "" };
  return { done: s.slice(0, at + i), open: s.slice(at + i) };
}

// Readable text for an unfinished piece of math: no delimiters or backslashes.
export function openMathPlain(open) {
  const body = String(open ?? "").replace(/^(?:\$\$|\\\[|\\\(|\$)/, "");
  return latexToPlain(body);
}

// Render streamed speech text into `el` (replacing what's there): words
// as text, LaTeX through KaTeX, an unclosed math tail as plain text until
// it closes. Used by the caption bubble and the Debug transcript.
export function renderSpokenText(el, text, { katex } = {}) {
  const { done, open } = splitOpenMath(text);
  el.textContent = "";
  appendMathText(el, done, katex);
  if (open) {
    const plain = openMathPlain(open);
    if (plain) el.appendChild(document.createTextNode((/\s$/.test(done) || !done ? "" : " ") + plain));
  }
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
