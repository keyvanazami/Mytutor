// frontend/parent-trends.js
//
// Pure helpers for the parent page (parent.html): trend numbers across
// sessions and the small SVG charts. No DOM access, so they're unit tested.

export const HINT_LEVELS = Object.freeze(["pointer", "concept", "example", "breakdown"]);
export const HINT_LABELS = Object.freeze({
  pointer: "Pointer question",
  concept: "Named the idea",
  example: "Worked example",
  breakdown: "Smaller step",
});

export function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

export function formatDuration(sec) {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  if (s < 60) return `${s}s`;
  const m = Math.round(s / 60);
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
}

export function totalHints(hintTotals) {
  return HINT_LEVELS.reduce((sum, lvl) => sum + (Number(hintTotals?.[lvl]) || 0), 0);
}

// reports: list summaries, newest first (as /api/parent/reports returns them).
// Returns oldest-first points with an analysis, plus headline numbers.
export function trendSummary(reports) {
  const points = (reports || [])
    .filter((r) => typeof r.independence === "number")
    .slice()
    .reverse()
    .map((r) => ({
      id: r.id,
      date: r.started_at,
      independence: r.independence,
      hints: totalHints(r.hint_totals),
      minutes: (Number(r.stats?.duration_sec) || 0) / 60,
    }));
  const avg = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null);
  const recent = points.slice(-3).map((p) => p.independence);
  const earlier = points.slice(-6, -3).map((p) => p.independence);
  const change = recent.length && earlier.length ? Math.round(avg(recent) - avg(earlier)) : null;
  const topics = new Map();
  for (const r of reports || []) {
    for (const t of r.topics || []) topics.set(t, (topics.get(t) || 0) + 1);
  }
  return {
    points,
    sessions: (reports || []).length,
    totalMinutes: Math.round((reports || []).reduce((s, r) => s + (Number(r.stats?.duration_sec) || 0), 0) / 60),
    avgIndependence: points.length ? Math.round(avg(points.map((p) => p.independence))) : null,
    independenceChange: change,
    topTopics: [...topics.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6).map(([t]) => t),
  };
}

// Line chart of independence (0-100) per session. Colors come from CSS.
export function independenceChartSvg(points, { width = 600, height = 180 } = {}) {
  if (!points.length) return "";
  const pad = { l: 34, r: 12, t: 12, b: 24 };
  const w = width - pad.l - pad.r;
  const h = height - pad.t - pad.b;
  const x = (i) => pad.l + (points.length === 1 ? w / 2 : (i * w) / (points.length - 1));
  const y = (v) => pad.t + h - (v / 100) * h;
  const grid = [0, 50, 100]
    .map((v) => `<line class="grid" x1="${pad.l}" x2="${width - pad.r}" y1="${y(v)}" y2="${y(v)}"/><text class="axis" x="${pad.l - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`)
    .join("");
  const line = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.independence).toFixed(1)}`).join(" ");
  const dots = points
    .map((p, i) => `<circle class="dot" cx="${x(i).toFixed(1)}" cy="${y(p.independence).toFixed(1)}" r="4"><title>${escapeHtml(new Date(p.date).toLocaleDateString())}: ${p.independence}</title></circle>`)
    .join("");
  return `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Independence per session">${grid}<path class="line" d="${line}"/>${dots}</svg>`;
}
