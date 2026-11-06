// frontend/parent-skills.js
//
// Pure HTML builders for the parent page's Learners and Skills views
// (parent.js). Data comes from /api/learners/{id}/mastery and /history
// (python_backend/mastery.py, learners.py). Tested in
// tests/parent-skills.test.js.

import { escapeHtml } from "./parent-trends.js";

export const STATE_LABELS = Object.freeze({
  new: "Not started",
  working: "Working on it",
  getting: "Getting there",
  got: "Got it",
});

const OUTCOME_LABELS = Object.freeze({
  alone: "on their own",
  hints: "with hints",
  shown_steps: "with step-by-step help",
  skipped: "skipped",
});

const stateOf = (s) => (STATE_LABELS[s] ? s : "new");

// One course: a row per unit with its state and a dot per topic.
export function courseSkillsHtml(course) {
  const units = (course?.units || [])
    .map((u) => {
      const state = stateOf(u.state);
      const dots = (u.skills || [])
        .map((s) => {
          const st = stateOf(s.state);
          const tip = `${s.code} ${s.title}: ${STATE_LABELS[st]}${s.attempts ? ` (${s.attempts} tr${s.attempts === 1 ? "y" : "ies"})` : ""}`;
          return `<span class="skill-dot is-${st}" title="${escapeHtml(tip)}" aria-label="${escapeHtml(tip)}"></span>`;
        })
        .join("");
      const counts = u.tried ? `${u.got || 0} of ${u.topics} topics got` : `${u.topics} topics`;
      return `<li class="skill-unit">
        <div class="session-head"><strong>Unit ${escapeHtml(u.number)}: ${escapeHtml(u.title)}</strong><span class="pill state-${state}">${STATE_LABELS[state]}</span></div>
        <div class="skill-dots">${dots}</div>
        <div class="muted">${escapeHtml(counts)}</div>
      </li>`;
    })
    .join("");
  return `<section class="card"><h2>${escapeHtml(course?.name || course?.course || "")}</h2><ul class="skill-units">${units}</ul></section>`;
}

// Topics to work on next: tried but not got, weakest first.
export function workingOn(courses, limit = 5) {
  const out = [];
  for (const c of courses || []) {
    for (const u of c.units || []) {
      for (const s of u.skills || []) {
        if (s.attempts > 0 && s.state !== "got") out.push({ course: c.name, ...s });
      }
    }
  }
  return out.sort((a, b) => (a.p ?? 0) - (b.p ?? 0)).slice(0, limit);
}

// Recent practice, newest first: what went on the board and how it went.
export function historyHtml(events, titles = {}, limit = 15) {
  const rows = [];
  for (const e of (events || []).filter((x) => x.kind === "result" || x.kind === "homework").slice(0, limit)) {
    const topic = (e.skills || []).map((s) => titles[s] || s).join(", ") || e.unit || "";
    const how = OUTCOME_LABELS[e.outcome] || e.outcome || "";
    const when = e.t ? new Date(e.t).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "";
    const kind = e.kind === "homework" ? "Homework" : "Practice";
    rows.push(`<li><span class="muted">${escapeHtml(when)}</span> ${kind}: ${escapeHtml(topic)} <span class="muted">(${escapeHtml(how)})</span></li>`);
  }
  return rows.length ? `<ul class="history">${rows.join("")}</ul>` : `<p class="muted">No practice yet.</p>`;
}

const OUTCOME_ORDER = ["alone", "hints", "shown_steps", "skipped"];
const OUTCOME_SHORT = Object.freeze({ alone: "On their own", hints: "With hints", shown_steps: "Step by step", skipped: "Skipped" });

// The learner at a glance (GET /api/learners/{id}/profile): stat tiles
// and how much help their problems took, as one stacked bar.
export function profileStatsHtml(p) {
  const t = p?.topics || {};
  const tiles = [
    [p?.problems ?? 0, "practice problems"],
    [p?.independence == null ? "–" : `${p.independence}%`, "solved on their own"],
    [`${t.got ?? 0}<small> / ${t.tried ?? 0}</small>`, "topics got / tried"],
    [p?.days_active ?? 0, "days practised"],
  ]
    .map(([v, label]) => `<div><span class="big">${v}</span><span class="muted">${label}</span></div>`)
    .join("");
  const counts = OUTCOME_ORDER.map((k) => [k, p?.outcomes?.[k] || 0]);
  const total = counts.reduce((a, [, n]) => a + n, 0);
  const bar = total
    ? `<div class="help-bar" role="img" aria-label="How much help problems took">${counts
        .filter(([, n]) => n)
        .map(([k, n]) => `<span class="seg is-${k}" style="width:${((n / total) * 100).toFixed(1)}%" title="${OUTCOME_SHORT[k]}: ${n}"></span>`)
        .join("")}</div>
      <div class="help-legend">${counts
        .map(([k, n]) => `<span><i class="sw is-${k}"></i>${OUTCOME_SHORT[k]} ${n}</span>`)
        .join("")}</div>`
    : "";
  return `<div class="stats">${tiles}</div>${bar ? `<h2>How much help it took</h2>${bar}` : ""}`;
}

// Day by day: topics tried and topics got (mastery replayed to each day).
export function progressChartSvg(timeline, { width = 600, height = 200 } = {}) {
  const pts = Array.isArray(timeline) ? timeline : [];
  if (pts.length < 2) return "";
  const pad = { l: 34, r: 76, t: 12, b: 26 };
  const w = width - pad.l - pad.r;
  const h = height - pad.t - pad.b;
  const max = Math.max(1, ...pts.map((p) => p.tried || 0));
  const top = Math.max(2, Math.ceil(max / 2) * 2);
  const x = (i) => pad.l + (i * w) / (pts.length - 1);
  const y = (v) => pad.t + h - (v / top) * h;
  const path = (key) => pts.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p[key] || 0).toFixed(1)}`).join(" ");
  const grid = [0, top / 2, top]
    .map((v) => `<line class="grid" x1="${pad.l}" x2="${pad.l + w}" y1="${y(v)}" y2="${y(v)}"/><text class="axis" x="${pad.l - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`)
    .join("");
  const day = (d) => new Date(`${d}T12:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  const ticks = [0, pts.length - 1]
    .map((i) => `<text class="axis" x="${x(i)}" y="${height - 6}" text-anchor="${i ? "end" : "start"}">${escapeHtml(day(pts[i].date))}</text>`)
    .join("");
  const last = pts[pts.length - 1];
  const labels = `<text class="lbl tried" x="${pad.l + w + 6}" y="${y(last.tried || 0) + 4}">${last.tried || 0} tried</text>
    <text class="lbl got" x="${pad.l + w + 6}" y="${y(last.got || 0) + 4}">${last.got || 0} got</text>`;
  const dots = pts
    .map((p, i) => `<circle class="dot" cx="${x(i).toFixed(1)}" cy="${y(p.got || 0).toFixed(1)}" r="3.5"><title>${escapeHtml(day(p.date))}: ${p.got} got, ${p.tried} tried, ${p.problems} problems</title></circle>`)
    .join("");
  return `<svg class="chart progress-chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Topics tried and got over time">${grid}${ticks}<path class="line tried" d="${path("tried")}"/><path class="line" d="${path("got")}"/>${dots}${labels}</svg>`;
}

// One course as a map: a column per unit, a node per topic in CED order,
// coloured by state, with the prerequisite links that skip ahead (the
// topic before, and the end of the unit before, are implied by the order). Links into other courses
// are listed under the map.
export function skillMapSvg(course, courseNames = {}) {
  const units = course?.units || [];
  if (!units.length) return "";
  const colW = 64;
  const rowH = 24;
  const top = 30;
  const rows = Math.max(...units.map((u) => (u.skills || []).length), 1);
  const width = units.length * colW + 16;
  const height = top + rows * rowH + 8;
  const pos = {};
  units.forEach((u, ui) =>
    (u.skills || []).forEach((s, si) => {
      pos[s.id] = { x: 8 + ui * colW + colW / 2, y: top + si * rowH + rowH / 2, s, ui, si };
    }),
  );
  const external = new Map();
  let links = "";
  for (const { x, y, s, ui, si } of Object.values(pos)) {
    for (const pre of s.prereqs || []) {
      const from = pos[pre];
      if (!from) {
        const [c, code] = String(pre).split("/");
        if (c && code && c !== course.course) external.set(pre, `${courseNames[c] || c} ${code}`);
        continue;
      }
      if (from.ui === ui && from.si === si - 1) continue; // the topic before
      const prevUnit = units[ui - 1]?.skills || [];
      if (si === 0 && from.ui === ui - 1 && from.si === prevUnit.length - 1) continue; // end of the unit before
      const live = from.s.attempts > 0 || s.attempts > 0;
      const mx = (from.x + x) / 2;
      links += `<path class="link${live ? " is-live" : ""}" d="M${from.x + 7},${from.y} C${mx},${from.y} ${mx},${y} ${x - 7},${y}"/>`;
    }
  }
  const heads = units
    .map((u, ui) => `<text class="unit-head" x="${8 + ui * colW + colW / 2}" y="16" text-anchor="middle">U${escapeHtml(u.number)}</text>`)
    .join("");
  const spines = units
    .map((u, ui) => {
      const n = (u.skills || []).length;
      const cx = 8 + ui * colW + colW / 2;
      return n > 1 ? `<line class="spine" x1="${cx}" x2="${cx}" y1="${top + rowH / 2}" y2="${top + (n - 1) * rowH + rowH / 2}"/>` : "";
    })
    .join("");
  const nodes = Object.values(pos)
    .map(({ x, y, s }) => {
      const st = STATE_LABELS[s.state] ? s.state : "new";
      const tip = `${s.code} ${s.title}: ${STATE_LABELS[st]}${s.attempts ? ` (${s.attempts} tr${s.attempts === 1 ? "y" : "ies"})` : ""}`;
      return `<circle class="node is-${st}" cx="${x}" cy="${y}" r="7"><title>${escapeHtml(tip)}</title></circle>`;
    })
    .join("");
  const ext = external.size
    ? `<p class="muted map-note">Builds on: ${[...external.values()].map(escapeHtml).join(", ")}</p>`
    : "";
  return `<div class="skill-map"><svg viewBox="0 0 ${width} ${height}" width="${width}" role="img" aria-label="${escapeHtml(course.name || "")} skill map">${spines}${links}${heads}${nodes}</svg></div>${ext}`;
}
