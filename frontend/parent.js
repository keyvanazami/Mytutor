// frontend/parent.js
//
// Parent / teacher pages: PIN gate, settings (reports on/off, student
// name, PIN change), session list with trends, one session's report,
// the learners (add, rename, reset, delete) and each learner's skills.
// Routes live in the hash: #  (list), #report/<id>, #settings,
// #learners, #skills/<learner id>.
// Talks to /api/parent/* and /api/learners/* in python_backend/server.py.

import {
  HINT_LABELS,
  HINT_LEVELS,
  escapeHtml,
  formatDuration,
  independenceChartSvg,
  totalHints,
  trendSummary,
} from "./parent-trends.js";
import { courseSkillsHtml, historyHtml, profileStatsHtml, progressChartSvg, skillMapSvg, workingOn } from "./parent-skills.js";

// Names for prerequisite links into other courses on the skill map.
const COURSE_NAMES = {
  precalc: "AP Precalculus",
  calc: "AP Calculus",
  "physics-1": "AP Physics 1",
  "physics-c-mech": "AP Physics C: Mechanics",
  microeconomics: "AP Microeconomics",
};

const view = document.getElementById("view");
const settingsBtn = document.getElementById("settings-btn");
const learnersBtn = document.getElementById("learners-btn");
const logoutBtn = document.getElementById("logout-btn");
const TOKEN_KEY = "mytutor-parent-token";

function getToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

function setToken(token) {
  try {
    if (token) sessionStorage.setItem(TOKEN_KEY, token);
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // Private mode: the PIN is asked again on reload.
  }
  memoryToken = token || "";
}

let memoryToken = getToken();

async function api(path, { method = "GET", body } = {}) {
  const res = await fetch(path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(memoryToken ? { Authorization: `Bearer ${memoryToken}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && !path.endsWith("/login")) {
    setToken("");
    route();
    throw new Error("locked");
  }
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

const fmtDate = (iso) =>
  iso ? new Date(iso).toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "";

function list(items) {
  return items.length ? `<ul>${items.map((i) => `<li>${escapeHtml(i)}</li>`).join("")}</ul>` : `<p class="muted">Nothing noted.</p>`;
}

// ---------- PIN gate ----------

function renderPin(pinSet) {
  settingsBtn.hidden = logoutBtn.hidden = learnersBtn.hidden = true;
  view.innerHTML = `
    <form class="card pin-card" id="pin-form">
      <h1>${pinSet ? "Enter parent PIN" : "Set a parent PIN"}</h1>
      <p class="muted">${pinSet
        ? "Session reports are only shown to grown-ups with the PIN."
        : "Pick a 4 to 8 digit PIN. You'll need it to see reports and change settings."}</p>
      <input id="pin" type="password" inputmode="numeric" autocomplete="off" pattern="\\d{4,8}" maxlength="8" required aria-label="PIN" />
      <button type="submit" class="primary">${pinSet ? "Unlock" : "Save PIN"}</button>
      <p id="pin-error" class="error" role="alert"></p>
    </form>`;
  const form = document.getElementById("pin-form");
  const input = document.getElementById("pin");
  input.focus();
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const { token } = await api(pinSet ? "/api/parent/login" : "/api/parent/setup", { method: "POST", body: { pin: input.value } });
      setToken(token);
      location.hash = pinSet ? "" : "#settings";
      route();
    } catch (err) {
      document.getElementById("pin-error").textContent = err.message;
      input.select();
    }
  });
}

// ---------- Session list + trends ----------

async function renderList() {
  const [{ reports }, settings, { learners }] = await Promise.all([
    api("/api/parent/reports"),
    api("/api/parent/settings"),
    api("/api/learners"),
  ]);
  const learnerName = Object.fromEntries((learners || []).map((l) => [l.id, l.name]));
  const many = (learners || []).length > 1;
  const t = trendSummary(reports);
  const banner = settings.enabled
    ? ""
    : `<div class="card notice">Reports are off, so new sessions aren't analyzed. <a href="#settings">Turn them on in Settings</a>.</div>`;
  const who = many ? "Your learners" : escapeHtml(learners?.[0]?.name || settings.student || "Your student");
  const change =
    t.independenceChange == null ? "" : `<span class="${t.independenceChange >= 0 ? "up" : "down"}">${t.independenceChange >= 0 ? "▲" : "▼"} ${Math.abs(t.independenceChange)} vs earlier</span>`;
  const rows = reports
    .map((r) => {
      const title = r.topics?.[0] || r.subject || "Tutoring session";
      const facts = [formatDuration(r.stats?.duration_sec)];
      if (r.problems) facts.push(`${r.solved}/${r.problems} problems finished`);
      if (r.hint_totals && Object.keys(r.hint_totals).length) facts.push(`${totalHints(r.hint_totals)} hints`);
      return `
        <a class="card session" href="#report/${encodeURIComponent(r.id)}">
          <div class="session-head">
            <strong>${escapeHtml(title)}</strong>
            ${typeof r.independence === "number" ? `<span class="pill">${r.independence}% independent</span>` : r.analysis_error ? `<span class="pill warn">No analysis</span>` : ""}
          </div>
          <div class="muted">${many && learnerName[r.learner] ? `${escapeHtml(learnerName[r.learner])} · ` : ""}${escapeHtml(fmtDate(r.started_at))} · ${escapeHtml(facts.join(" · "))}</div>
          ${r.summary ? `<p>${escapeHtml(r.summary)}</p>` : ""}
        </a>`;
    })
    .join("");
  view.innerHTML = `
    ${banner}
    <section class="card">
      <h1>${many ? who + "'" : who + "'s"} progress</h1>
      ${(learners || []).length ? `<p>${learners.map((l) => `<a class="pill" href="#skills/${encodeURIComponent(l.id)}">${escapeHtml(l.name)}'s skills</a>`).join(" ")}</p>` : ""}
      <div class="stats">
        <div><span class="big">${t.sessions}</span><span class="muted">sessions</span></div>
        <div><span class="big">${t.totalMinutes}</span><span class="muted">minutes</span></div>
        <div><span class="big">${t.avgIndependence ?? "–"}${t.avgIndependence == null ? "" : "%"}</span><span class="muted">avg independence ${change}</span></div>
      </div>
      ${t.points.length > 1 ? `<h2>Independence by session</h2>${independenceChartSvg(t.points)}` : ""}
      ${t.topTopics.length ? `<h2>Topics practised</h2><div class="tags">${t.topTopics.map((x) => `<span class="pill">${escapeHtml(x)}</span>`).join("")}</div>` : ""}
    </section>
    <h2 class="section-title">Sessions</h2>
    ${rows || `<p class="muted">No sessions yet. A report appears here a moment after each tutoring session ends.</p>`}`;
}

// ---------- One report ----------

const OUTCOME = {
  solved_independently: ["Solved on their own", "good"],
  solved_with_hints: ["Solved with hints", "ok"],
  not_finished: ["Not finished", "warn"],
};

async function renderReport(id) {
  const r = await api(`/api/parent/reports/${encodeURIComponent(id)}`);
  const a = r.analysis;
  const s = r.stats || {};
  const n = (count, one, many) => `${count || 0} ${count === 1 ? one : many}`;
  const facts = [
    fmtDate(r.started_at),
    formatDuration(s.duration_sec),
    n(s.student_turns, "turn by the student", "turns by the student"),
    n(s.paper_looks, "paper check", "paper checks"),
    n(s.board_writes, "board note", "board notes"),
    ...(s.away_count ? [`${n(s.away_count, "time", "times")} in another window (${formatDuration(s.away_sec)})`] : []),
  ].map(escapeHtml).join(" · ");
  const problems = (a?.problems || [])
    .map((p) => {
      const [label, cls] = OUTCOME[p.outcome] || OUTCOME.not_finished;
      const hints = HINT_LEVELS.filter((l) => p.hints?.[l]).map((l) => `${HINT_LABELS[l]} ×${p.hints[l]}`);
      return `<li class="problem">
        <div class="session-head"><strong>${escapeHtml(p.description || "Problem")}</strong><span class="pill ${cls}">${label}</span></div>
        <div class="muted">${p.attempts} attempt${p.attempts === 1 ? "" : "s"} · ${hints.length ? escapeHtml(hints.join(", ")) : "no hints"}</div>
        ${p.stuck_on ? `<div>Got stuck on: ${escapeHtml(p.stuck_on)}</div>` : ""}
      </li>`;
    })
    .join("");
  const hintBars = a
    ? HINT_LEVELS.map((l) => {
        const n = a.hint_totals?.[l] || 0;
        const max = Math.max(1, ...HINT_LEVELS.map((k) => a.hint_totals?.[k] || 0));
        return `<div class="bar-row"><span>${HINT_LABELS[l]}</span><span class="bar"><span style="width:${(n / max) * 100}%"></span></span><span>${n}</span></div>`;
      }).join("")
    : "";
  const transcript = (r.transcript || [])
    .map((e) => {
      const stamp = `${String(Math.floor(e.t / 60)).padStart(2, "0")}:${String(Math.floor(e.t % 60)).padStart(2, "0")}`;
      if (e.role === "student" || e.role === "tutor")
        return `<li class="${e.role}"><span class="stamp">${stamp}</span><b>${e.role === "student" ? "Student" : "Tutor"}</b> ${escapeHtml(e.text)}</li>`;
      if (e.role === "paper") return `<li class="note"><span class="stamp">${stamp}</span>Tutor looked at the paper</li>`;
      if (e.role === "away") return `<li class="note"><span class="stamp">${stamp}</span>Came back after ${escapeHtml(formatDuration(e.seconds))} in another window</li>`;
      if (e.kind === "clear") return `<li class="note"><span class="stamp">${stamp}</span>Board cleared</li>`;
      return `<li class="note"><span class="stamp">${stamp}</span>Board: <code>${escapeHtml(e.content)}</code>${e.caption ? ` (${escapeHtml(e.caption)})` : ""}</li>`;
    })
    .join("");
  view.innerHTML = `
    <a href="#" class="back">← All sessions</a>
    <section class="card">
      <h1>${escapeHtml(a?.topics?.[0] || a?.subject || "Tutoring session")}</h1>
      <p class="muted">${facts}</p>
      ${a ? `<p class="summary">${escapeHtml(a.summary)}</p>` : `<p class="error">This session couldn't be analyzed (${escapeHtml(r.analysis_error || "unknown error")}). The transcript is below.</p>`}
    </section>
    ${a ? `
    <section class="card">
      <div class="stats">
        <div><span class="big">${a.independence}%</span><span class="muted">independence</span></div>
        <div><span class="big">${totalHints(a.hint_totals)}</span><span class="muted">hints</span></div>
        <div><span class="big">${escapeHtml(a.engagement || "–")}</span><span class="muted">engagement</span></div>
      </div>
      ${a.independence_note ? `<p>${escapeHtml(a.independence_note)}</p>` : ""}
      ${totalHints(a.hint_totals) ? `<h2>Hints used, lightest to strongest</h2>${hintBars}` : ""}
    </section>
    ${problems ? `<section class="card"><h2>Problems</h2><ul class="problems">${problems}</ul></section>` : ""}
    <section class="card grid2">
      <div><h2>Did well</h2>${list(a.strengths)}</div>
      <div><h2>Found hard</h2>${list(a.struggles)}</div>
    </section>
    <section class="card"><h2>Next time</h2>${list(a.next_steps)}</section>` : ""}
    <details class="card"><summary>Full transcript</summary><ol class="transcript">${transcript}</ol></details>
    <button type="button" id="delete-btn" class="danger">Delete this report</button>`;
  document.getElementById("delete-btn").addEventListener("click", async () => {
    if (!confirm("Delete this report? This can't be undone.")) return;
    await api(`/api/parent/reports/${encodeURIComponent(id)}`, { method: "DELETE" });
    location.hash = "";
  });
}

// ---------- Learners ----------

async function renderLearners() {
  const { learners, default: def } = await api("/api/learners");
  const rows = (learners || [])
    .map(
      (l) => `<li class="learner-row" data-id="${escapeHtml(l.id)}">
        <input class="learner-name" type="text" maxlength="40" value="${escapeHtml(l.name)}" aria-label="Name" />
        <button type="button" data-act="rename">Rename</button>
        <a class="pill" href="#skills/${encodeURIComponent(l.id)}">Skills</a>
        ${l.id === def ? `<span class="pill good">Default</span>` : `<button type="button" data-act="default">Make default</button>`}
        <button type="button" data-act="reset">Reset history</button>
        <button type="button" data-act="delete" class="danger">Delete</button>
      </li>`,
    )
    .join("");
  view.innerHTML = `
    <a href="#" class="back">← All sessions</a>
    <section class="card">
      <h1>Learners</h1>
      <p class="muted">Each learner has their own practice history, so the tutor never repeats a problem they did, and knows which topics they have got. Pick who is learning from the name at the top left of the tutor.</p>
      <ul class="learners">${rows}</ul>
      <form id="add-form" class="add-learner">
        <input id="add-name" type="text" maxlength="40" placeholder="Name" required aria-label="New learner's name" />
        <button type="submit" class="primary">Add learner</button>
      </form>
      <p id="learners-msg" class="muted" role="status"></p>
    </section>`;
  const msg = document.getElementById("learners-msg");
  const fail = (err) => {
    msg.className = "error";
    msg.textContent = err.message;
  };
  document.getElementById("add-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/learners", { method: "POST", body: { name: document.getElementById("add-name").value } });
      await renderLearners();
    } catch (err) {
      fail(err);
    }
  });
  view.querySelectorAll(".learner-row").forEach((row) =>
    row.addEventListener("click", async (e) => {
      const act = e.target.dataset?.act;
      if (!act) return;
      const id = row.dataset.id;
      const name = row.querySelector(".learner-name").value;
      try {
        if (act === "rename") await api(`/api/learners/${id}`, { method: "PUT", body: { name } });
        if (act === "default") await api(`/api/learners/${id}`, { method: "PUT", body: { default: true } });
        if (act === "reset") {
          if (!confirm(`Forget everything ${name} has practised? Problems can come up again.`)) return;
          await api(`/api/learners/${id}/reset`, { method: "POST" });
        }
        if (act === "delete") {
          if (!confirm(`Delete ${name} and their practice history? This can't be undone.`)) return;
          await api(`/api/learners/${id}`, { method: "DELETE" });
        }
        await renderLearners();
      } catch (err) {
        fail(err);
      }
    }),
  );
}

async function renderSkills(id) {
  const [{ learners }, m, h, p] = await Promise.all([
    api("/api/learners"),
    api(`/api/learners/${encodeURIComponent(id)}/mastery`),
    api(`/api/learners/${encodeURIComponent(id)}/history?limit=200`),
    api(`/api/learners/${encodeURIComponent(id)}/profile`),
  ]);
  const l = (learners || []).find((x) => x.id === id);
  const titles = {};
  for (const c of m.courses || []) for (const u of c.units || []) for (const s of u.skills || []) titles[s.id] = s.title;
  const next = workingOn(m.courses);
  const names = { ...COURSE_NAMES, ...Object.fromEntries((m.courses || []).map((c) => [c.course, c.name])) };
  const since = p.first ? `practising since ${new Date(`${p.first}T12:00:00`).toLocaleDateString(undefined, { month: "long", day: "numeric" })}` : "no practice yet";
  const chart = progressChartSvg(p.timeline);
  const courses = (m.courses || [])
    .map((c) => {
      const list = courseSkillsHtml(c).replace(/^<section class="card"><h2>[^<]*<\/h2>/, "").replace(/<\/section>$/, "");
      return `<section class="card">
        <h2>${escapeHtml(c.name)}</h2>
        ${skillMapSvg(c, names)}
        <p class="muted map-legend"><i class="node-key is-new"></i>Not started <i class="node-key is-working"></i>Working on it <i class="node-key is-getting"></i>Getting there <i class="node-key is-got"></i>Got it. A column per unit, topics top to bottom in College Board order; lines show topics that build on earlier units.</p>
        <details><summary>Topic by topic</summary>${list}</details>
      </section>`;
    })
    .join("");
  view.innerHTML = `
    <a href="#learners" class="back">← Learners</a>
    <section class="card profile-card">
      <div class="profile-head"><span class="profile-initial" aria-hidden="true">${escapeHtml((l?.name || "?").trim().charAt(0).toUpperCase())}</span>
        <div><h1>${escapeHtml(l?.name || "Learner")}</h1><p class="muted">${escapeHtml(since)}</p></div></div>
      ${profileStatsHtml(p)}
      ${chart ? `<h2>Topics over time</h2>${chart}` : ""}
      ${next.length ? `<h2>Working on</h2><ul>${next.map((s) => `<li>${escapeHtml(s.title)} <span class="muted">(${escapeHtml(s.course)})</span></li>`).join("")}</ul>` : ""}
    </section>
    ${courses || `<p class="muted">No practice yet. Topics show up here once they practise a course.</p>`}
    <section class="card"><h2>Recent practice</h2>${historyHtml(h.events, titles)}</section>`;
}

// ---------- Settings ----------

async function renderSettings() {
  const s = await api("/api/parent/settings");
  view.innerHTML = `
    <a href="#" class="back">← All sessions</a>
    <form class="card" id="settings-form">
      <h1>Settings</h1>
      <label class="check"><input type="checkbox" id="enabled" ${s.enabled ? "checked" : ""}/> Make a progress report after each tutoring session</label>
      <p class="muted">When this is on, each session's transcript is kept on this computer and analyzed by the tutor's AI model. Audio and photos are never stored.</p>
      <label>Student's name <input id="student" type="text" maxlength="60" value="${escapeHtml(s.student)}" placeholder="Optional"/></label>
      <p class="muted">Several children? Add each one under <a href="#learners">Learners</a>.</p>
      <label>New PIN <input id="new-pin" type="password" inputmode="numeric" pattern="\\d{4,8}" maxlength="8" placeholder="Leave blank to keep"/></label>
      <button type="submit" class="primary">Save</button>
      <p id="settings-msg" class="muted" role="status"></p>
    </form>`;
  document.getElementById("settings-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = document.getElementById("settings-msg");
    try {
      const body = {
        enabled: document.getElementById("enabled").checked,
        student: document.getElementById("student").value,
      };
      const pin = document.getElementById("new-pin").value;
      if (pin) body.new_pin = pin;
      const res = await api("/api/parent/settings", { method: "PUT", body });
      if (res.token) setToken(res.token);
      document.getElementById("new-pin").value = "";
      msg.className = "muted";
      msg.textContent = "Saved.";
    } catch (err) {
      msg.className = "error";
      msg.textContent = err.message;
    }
  });
}

// ---------- Router ----------

async function route() {
  try {
    if (!memoryToken) {
      const { pin_set } = await api("/api/parent/status");
      renderPin(pin_set);
      return;
    }
    settingsBtn.hidden = logoutBtn.hidden = learnersBtn.hidden = false;
    const hash = location.hash.slice(1);
    if (hash.startsWith("report/")) await renderReport(decodeURIComponent(hash.slice(7)));
    else if (hash.startsWith("skills/")) await renderSkills(decodeURIComponent(hash.slice(7)));
    else if (hash === "learners") await renderLearners();
    else if (hash === "settings") await renderSettings();
    else await renderList();
    window.scrollTo(0, 0);
  } catch (err) {
    if (err.message !== "locked") view.innerHTML = `<p class="error">${escapeHtml(err.message)}</p>`;
  }
}

settingsBtn.addEventListener("click", () => (location.hash = "#settings"));
learnersBtn.addEventListener("click", () => (location.hash = "#learners"));
logoutBtn.addEventListener("click", () => {
  setToken("");
  location.hash = "";
  route();
});
window.addEventListener("hashchange", route);
route();
