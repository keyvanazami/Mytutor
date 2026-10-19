// Client-side silence gate for Go live / Debate.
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
// Pure and DOM-free so it can be unit tested.

export const GATE_DEFAULTS = {
  threshold: 0.01, // RMS of a [-1, 1] float chunk; same bar openMic uses
  preRollChunks: 2, // ~340 ms at 4096-sample chunks
  hangoverMs: 1200, // > OpenAI server_vad's 500 ms silence + padding
};

export function createSilenceGate(opts = {}) {
  const { threshold, preRollChunks, hangoverMs } = { ...GATE_DEFAULTS, ...opts };
  let open = false;
  let lastVoiceAt = -Infinity;
  let preRoll = [];

  // Returns { send: chunks to forward now (oldest first), streamEnd }.
  function push(chunk, rms, now) {
    if (rms > threshold) lastVoiceAt = now;
    const voiced = now - lastVoiceAt <= hangoverMs;
    if (voiced) {
      const send = open ? [chunk] : [...preRoll, chunk];
      open = true;
      preRoll = [];
      return { send, streamEnd: false };
    }
    const streamEnd = open;
    open = false;
    preRoll.push(chunk);
    if (preRoll.length > preRollChunks) preRoll.shift();
    return { send: [], streamEnd };
  }

  function reset() {
    open = false;
    lastVoiceAt = -Infinity;
    preRoll = [];
  }

  return { push, reset, get isOpen() { return open; } };
}
