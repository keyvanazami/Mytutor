// frontend/audio-io.js
//
// The tutor's voice out and the student's mic in, for the board
// (board.js). Both providers send 24 kHz PCM16; the mic goes out as
// 16 kHz PCM16 through the silence gate and echo guard
// (silence-gate.js), as base64 chunks.

export function base64ToUint8(b64) {
  const bin = atob(b64);
  const u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return u;
}

export function uint8ToBase64(u8) {
  let s = "";
  for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
  return btoa(s);
}

// Plays the tutor's audio chunks back to back. onStart runs for every
// chunk queued, onDrained when the last one finishes or on stop().
export function createSpeaker({ onStart = () => {}, onDrained = () => {} } = {}) {
  let ctx = null;
  let analyser = null;
  let sources = [];
  let nextStartTime = 0;

  function context() {
    if (!ctx) {
      ctx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 24000 });
      analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      analyser.connect(ctx.destination);
    }
    return ctx;
  }

  // `data` is base64 or the PCM bytes themselves. Returns when (on the
  // audio clock) this chunk starts, so a picture can be shown with it.
  // `delay` (seconds) holds back a chunk that starts from silence, so a
  // stream that arrives in uneven bursts (avatar-live.js) plays without gaps.
  function play(data, delay = 0) {
    const ac = context();
    const u8 = typeof data === "string" ? base64ToUint8(data) : data;
    const view = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    const f32 = new Float32Array(u8.byteLength / 2);
    for (let i = 0; i < f32.length; i++) f32[i] = view.getInt16(i * 2, true) / 32768;
    const buf = ac.createBuffer(1, f32.length, 24000);
    buf.copyToChannel(f32, 0);
    const src = ac.createBufferSource();
    src.buffer = buf;
    src.connect(analyser);
    const startAt = Math.max(ac.currentTime + delay, nextStartTime);
    src.start(startAt);
    nextStartTime = startAt + buf.duration;
    sources.push(src);
    onStart();
    src.onended = () => {
      sources = sources.filter((s) => s !== src);
      if (sources.length === 0) onDrained();
    };
    return startAt;
  }

  function stop() {
    for (const s of sources) {
      try {
        s.onended = null;
        s.stop();
      } catch {}
    }
    sources = [];
    nextStartTime = 0;
    onDrained();
  }

  // Loudness of what is playing now (0 before any audio): drives the
  // avatar's mouth and the echo guard.
  function level() {
    if (!analyser) return 0;
    const buf = new Uint8Array(analyser.fftSize);
    analyser.getByteTimeDomainData(buf);
    let sum = 0;
    for (let i = 0; i < buf.length; i++) {
      const x = (buf[i] - 128) / 128;
      sum += x * x;
    }
    return Math.sqrt(sum / buf.length);
  }

  return {
    context,
    play,
    stop,
    level,
    get playing() {
      return sources.length > 0;
    },
  };
}

// The student's mic, silence-gated. onChunk(base64) for each chunk to
// send, onVoice(now) when a frame is loud enough to be speech,
// onStreamEnd() when the gate closes.
export function createMic({ context, speakerLevel, gate, echo, onChunk, onVoice = () => {}, onStreamEnd = () => {}, log = () => {} }) {
  let stream = null;
  let node = null;
  let source = null;

  async function open() {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    });
    const ctx = context();
    source = ctx.createMediaStreamSource(stream);
    // ScriptProcessor: no separate worklet file to ship, fine at this rate.
    const proc = ctx.createScriptProcessor(4096, 1, 1);
    node = proc;
    gate.reset();
    echo.reset();
    proc.onaudioprocess = (ev) => {
      const input = ev.inputBuffer.getChannelData(0);
      const ratio = ctx.sampleRate / 16000;
      const outLen = Math.floor(input.length / ratio);
      const i16 = new Int16Array(outLen);
      let energy = 0;
      for (let i = 0; i < outLen; i++) {
        const s = Math.max(-1, Math.min(1, input[Math.floor(i * ratio)]));
        i16[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
        energy += s * s;
      }
      const rms = Math.sqrt(energy / outLen);
      // Echo gate: drop frames that are mostly the tutor's own voice,
      // including the speaker tail just after it stops (see createEchoGuard).
      const now = performance.now();
      if (echo.isEcho(rms, speakerLevel(), now)) return;
      const { send, streamEnd } = gate.push(new Uint8Array(i16.buffer), rms, now);
      if (rms > gate.threshold && send.length) onVoice(now);
      for (const chunk of send) onChunk(uint8ToBase64(chunk));
      if (streamEnd) onStreamEnd();
    };
    source.connect(proc);
    proc.connect(ctx.destination); // ScriptProcessor needs a sink to fire
    log("mic open");
  }

  function close() {
    try {
      source?.disconnect();
      node?.disconnect();
    } catch {}
    stream?.getTracks().forEach((t) => t.stop());
    stream = node = source = null;
  }

  return { open, close };
}
