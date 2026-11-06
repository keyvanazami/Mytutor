// Client-side silence gate for the tutor session.
//
// Both realtime providers bill streamed input audio by duration, silence
// included, and Gemini keeps every streamed second in the session context
// (~25 tokens/s) that later turns are billed against. Over an hour-long
// homework session where the student talks occasionally, that is mostly
// silence. The gate forwards mic chunks only while the student is
// speaking, plus a short pre-roll (so word onsets aren't clipped) and a
// hangover (so the provider's own VAD still hears the trailing silence it
// needs to end the turn). When the hangover runs out it asks for one
// `streamEnd`, which the Gemini path turns into audioStreamEnd so the
// model flushes the buffered turn instead of waiting for more audio.
//
// Background noise: the bar to open rises with the room's steady noise
// floor (fan, TV, siblings in the next room), up to a cap so a quiet
// child is never shut out, and a lone loud chunk (a dropped pencil, a
// door, a cough) doesn't open the gate: it takes voiced sound in
// `minVoicedChunks` of the last `onsetWindow` chunks. Once open, any
// voiced chunk keeps it open, so pauses mid-sentence aren't cut.
//
// Pure and DOM-free so it can be unit tested.

export const GATE_DEFAULTS = {
  threshold: 0.01, // minimum RMS of a [-1, 1] float chunk to count as voice
  maxThreshold: 0.03, // the noise-raised bar never goes above this
  noiseFactor: 2.5, // voice must be this many times the noise floor
  noiseAlpha: 0.05, // how fast the floor follows quiet chunks
  minVoicedChunks: 2, // ~340 ms of sound at 4096-sample 24 kHz chunks...
  onsetWindow: 3, // ...within the last 3 chunks, to open the gate
  preRollChunks: 3, // ~510 ms, covers the onset chunks plus one before
  hangoverMs: 1200, // > OpenAI server_vad's 500 ms silence + padding
};

export function createSilenceGate(opts = {}) {
  const cfg = { ...GATE_DEFAULTS, ...opts };
  let open = false;
  let lastVoiceAt = -Infinity;
  let preRoll = [];
  let recent = []; // voiced flags of the last onsetWindow chunks
  let noiseFloor = 0;

  const bar = () =>
    Math.max(cfg.threshold, Math.min(cfg.maxThreshold, noiseFloor * cfg.noiseFactor));

  // Returns { send: chunks to forward now (oldest first), streamEnd }.
  function push(chunk, rms, now) {
    const loud = rms > bar();
    if (!loud) noiseFloor += (rms - noiseFloor) * cfg.noiseAlpha;
    recent.push(loud);
    if (recent.length > cfg.onsetWindow) recent.shift();
    const onset = recent.filter(Boolean).length >= cfg.minVoicedChunks;
    if (loud && (open || onset)) lastVoiceAt = now;
    const voiced = now - lastVoiceAt <= cfg.hangoverMs;
    if (voiced) {
      const send = open ? [chunk] : [...preRoll, chunk];
      open = true;
      preRoll = [];
      return { send, streamEnd: false };
    }
    const streamEnd = open;
    open = false;
    preRoll.push(chunk);
    if (preRoll.length > cfg.preRollChunks) preRoll.shift();
    return { send: [], streamEnd };
  }

  function reset() {
    open = false;
    lastVoiceAt = -Infinity;
    preRoll = [];
    recent = [];
  }

  return {
    push,
    reset,
    get isOpen() {
      return open;
    },
    get threshold() {
      return bar();
    },
  };
}

// Echo guard: drops mic chunks that are mostly the tutor's own voice
// coming back from the speakers (MacBook speakers in particular, where
// the browser's echo canceller leaves a lot behind). The mic hears the
// tutor a little after the page plays it, and keeps hearing the room's
// reverb for a moment after the tutor stops or pauses between words, so
// comparing against the playback level at this instant lets the tail
// through. Instead it compares against a recent peak that halves every
// `halfLifeMs`: a chunk counts as the student only if it is clearly
// louder (`factor`) than that. The peak falls below `floor` about half a
// second after the tutor goes quiet.
export const ECHO_DEFAULTS = {
  floor: 0.005, // playback RMS below this is treated as silence
  factor: 1.5, // the student must be this much louder than the echo bar
  halfLifeMs: 150,
};

export function createEchoGuard(opts = {}) {
  const cfg = { ...ECHO_DEFAULTS, ...opts };
  let peak = 0;
  let at = -Infinity;

  // playbackRms: what the page is playing now. Returns true to drop.
  function isEcho(rms, playbackRms, now) {
    const decayed = at === -Infinity ? 0 : peak * 0.5 ** ((now - at) / cfg.halfLifeMs);
    peak = Math.max(decayed, playbackRms);
    at = now;
    return peak > cfg.floor && rms < peak * cfg.factor;
  }

  function reset() {
    peak = 0;
    at = -Infinity;
  }

  return { isEcho, reset };
}
