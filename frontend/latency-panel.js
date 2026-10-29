// Browser glue for the latency stopwatch (frontend/latency-meter.js):
// the on/off checkbox, the median/p90 line, Download and Clear, and
// localStorage. Used by the board (index.html) and the classic UI.
//
// Times end of student speech -> first tutor audio, and lookAtPaper call
// -> first audio after the photo (and a "done writing" nudge -> first
// audio, if one is ever sent), on the browser clock. Each sample goes
// to the event log and the last 500 are kept across sessions. On by
// default; the "Latency stopwatch" checkbox turns it off.

import {
  createLatencyMeter,
  summarizeLatency,
  formatLatencySummary,
} from "/latency-meter.js";

const ENABLED_KEY = "mytutor.latencyMetrics";
const SAMPLES_KEY = "mytutor.latencySamples";

export function createLatencyPanel({ logEvent, getProvider }) {
  const $ = (id) => document.getElementById(id);
  const toggle = $("latency-toggle");
  const summaryEl = $("latency-summary");

  let enabled = true;
  let saved = [];
  try {
    enabled = localStorage.getItem(ENABLED_KEY) !== "off";
    saved = JSON.parse(localStorage.getItem(SAMPLES_KEY) || "[]");
    if (!Array.isArray(saved)) saved = [];
  } catch { /* storage unavailable or corrupt — start empty */ }
  const meter = createLatencyMeter({ samples: saved });

  function render() {
    if (summaryEl) {
      summaryEl.textContent = enabled ? formatLatencySummary(summarizeLatency(meter.samples)) : "off";
    }
  }

  if (toggle) {
    toggle.checked = enabled;
    toggle.addEventListener("change", () => {
      enabled = toggle.checked;
      meter.reset();
      try { localStorage.setItem(ENABLED_KEY, enabled ? "on" : "off"); } catch {}
      render();
    });
  }
  $("latency-download")?.addEventListener("click", () => {
    const body = JSON.stringify(
      { summary: summarizeLatency(meter.samples), samples: meter.samples },
      null,
      2,
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([body], { type: "application/json" }));
    a.download = `mytutor-latency-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  $("latency-clear")?.addEventListener("click", () => {
    meter.clear();
    try { localStorage.removeItem(SAMPLES_KEY); } catch {}
    render();
  });
  render();

  return {
    // A mic chunk with the student's voice was sent upstream.
    voice(t) {
      if (enabled) meter.noteVoice(t);
    },
    photo() {
      if (enabled) meter.notePhotoRequest(performance.now());
    },
    writing(stoppedAt) {
      if (enabled) meter.noteWritingNudge(stoppedAt);
    },
    turnEnd() {
      meter.noteTurnEnd();
    },
    modelAudio(mode) {
      if (!enabled) return;
      const got = meter.noteModelAudio(performance.now(), {
        mode,
        provider: getProvider(),
        at: new Date().toISOString(),
      });
      if (!got.length) return;
      for (const s of got) logEvent(`latency ${s.kind}: ${s.ms} ms (${s.provider} ${s.mode})`);
      try { localStorage.setItem(SAMPLES_KEY, JSON.stringify(meter.samples)); } catch {}
      render();
    },
    reset() {
      meter.reset();
    },
  };
}
