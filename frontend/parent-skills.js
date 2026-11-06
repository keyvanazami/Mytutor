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
