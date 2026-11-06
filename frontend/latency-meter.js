// Latency stopwatch for the tutor session.
//
// Measures what the student feels, on the browser clock:
//   speech: last voiced mic chunk -> first tutor audio of the reply turn
//   photo:  lookAtPaper tool call  -> first tutor audio after it
//   writing: a nudge to comment on fresh writing -> first tutor audio
//            after it (the board no longer sends these)
// Samples are kept (capped) so a few sessions' worth can be summarised or
// downloaded. Turned off from the debug panel; see board.js.
//
// Pure and DOM-free so it can be unit tested.

export const LATENCY_MAX_SAMPLES = 500;

export function createLatencyMeter({ maxSamples = LATENCY_MAX_SAMPLES, samples = [] } = {}) {
  let lastVoiceAt = null; // student spoke and hasn't been answered yet
  let photoAt = null;
  let writingAt = null;
  let modelTurnOpen = false;
  const kept = samples.slice(-maxSamples);

  function record(kind, ms, meta) {
    const sample = { kind, ms: Math.round(ms), ...meta };
    kept.push(sample);
    if (kept.length > maxSamples) kept.shift();
    return sample;
  }

  return {
    // A mic chunk with the student's voice went upstream.
    noteVoice(t) {
      lastVoiceAt = t;
    },
    notePhotoRequest(t) {
      photoAt = t;
    },
    // t is when the pen stopped moving, not when the nudge went out, so
    // the sample includes the watcher's settle time.
    noteWritingNudge(t) {
      writingAt = t;
    },
    // The model's turn finished or was interrupted; the next audio chunk
    // starts a new reply.
    noteTurnEnd() {
      modelTurnOpen = false;
    },
    // A tutor audio chunk arrived. Returns the samples it completed.
    noteModelAudio(t, meta = {}) {
      const out = [];
      if (photoAt !== null && t >= photoAt) {
        out.push(record("photo", t - photoAt, meta));
        photoAt = null;
      }
      if (writingAt !== null && t >= writingAt && !modelTurnOpen) {
        out.push(record("writing", t - writingAt, meta));
        writingAt = null;
      }
      if (!modelTurnOpen && lastVoiceAt !== null && t >= lastVoiceAt) {
        out.push(record("speech", t - lastVoiceAt, meta));
        lastVoiceAt = null;
      }
      modelTurnOpen = true;
      return out;
    },
    reset() {
      lastVoiceAt = null;
      photoAt = null;
      writingAt = null;
      modelTurnOpen = false;
    },
    clear() {
      kept.length = 0;
    },
    get samples() {
      return kept.slice();
    },
  };
}

function percentile(sorted, p) {
  if (!sorted.length) return null;
  const i = Math.min(sorted.length - 1, Math.ceil((p / 100) * sorted.length) - 1);
  return sorted[Math.max(0, i)];
}

// { speech: { n, median, p90 }, photo: {...} } in ms; kinds with no
// samples are omitted.
export function summarizeLatency(samples) {
  const out = {};
  for (const kind of ["speech", "photo", "writing"]) {
    const ms = samples.filter((s) => s.kind === kind).map((s) => s.ms).sort((a, b) => a - b);
    if (ms.length) out[kind] = { n: ms.length, median: percentile(ms, 50), p90: percentile(ms, 90) };
  }
  return out;
}

export function formatLatencySummary(summary) {
  const parts = Object.entries(summary).map(
    ([kind, s]) => `${kind} median ${s.median} ms, p90 ${s.p90} ms (n=${s.n})`,
  );
  return parts.length ? parts.join(" · ") : "no samples yet";
}
