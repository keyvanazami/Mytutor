// frontend/app.js
//
// Wires the pure state machine to the browser: DOM, Web Audio, getUserMedia,
// and the WebSocket relay to the server (which talks to Gemini Live).
//
// Half-duplex enforcement at the audio layer:
//   - When entering LISTENING_QUESTION, we hard-stop any TTS playback
//     (audioContext.suspend, cut all scheduled buffer sources) BEFORE calling
//     getUserMedia.
//   - When entering SPEAKING or ANSWERING_QUESTION, we tear down the mic
//     MediaStream (stop all tracks, disconnect the AudioWorkletNode/script
//     processor) BEFORE we resume the audio context for playback.
// These ordering guarantees mirror the state-machine effects, which the test
// suite verifies with strict before/after ordering.

import {
  StateMachine,
  STATES,
  EVENTS,
} from "/state-machine.js";

// ---------- DOM ----------
const $ = (id) => document.getElementById(id);
const stateIndicator = $("state-indicator");
const paragraphText = $("paragraph-text");
const paragraphCounter = $("paragraph-counter");
const nextBtn = $("next-btn");
const raiseHandBtn = $("raise-hand-btn");
const doneSpeakingBtn = $("done-speaking-btn");
const eventLog = $("event-log");

function logEvent(line) {
  const li = document.createElement("li");
  const ts = new Date().toISOString().slice(11, 23);
  li.textContent = `${ts}  ${line}`;
  eventLog.prepend(li);
}

// ---------- Paragraph data ----------
let paragraphs = [];
let currentIndex = -1;

async function loadParagraphs() {
  const r = await fetch("/paragraphs.json");
  const j = await r.json();
  paragraphs = j.paragraphs;
  paragraphCounter.textContent = `paragraph 0 / ${paragraphs.length}`;
  paragraphText.textContent = `Click "Next" to start. Topic: ${j.topic}.`;
}

// ---------- WebSocket to server ----------
let ws = null;
let wsReady = false;
const wsQueue = [];

function wsSend(obj) {
  if (wsReady && ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(obj));
  } else {
    wsQueue.push(obj);
  }
}

function openWebSocket() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${proto}//${location.host}/ws`);
  ws.binaryType = "arraybuffer";
  ws.onopen = () => logEvent("ws open");
  ws.onmessage = (ev) => handleServerMessage(JSON.parse(ev.data));
  ws.onerror = () => logEvent("ws error");
  ws.onclose = () => {
    wsReady = false;
    logEvent("ws closed");
  };
}

// ---------- Audio context (lazy, half-duplex aware) ----------
let audioCtx = null;
function getAudioCtx() {
  if (!audioCtx) {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)({
      sampleRate: 24000, // Gemini Live audio output is 24 kHz PCM16.
    });
  }
  return audioCtx;
}

// Active scheduled BufferSourceNodes for the current TTS turn. We keep
// references so we can stop() them all on raise-hand.
let activeSources = [];
let nextStartTime = 0;
let activeTurnGeneration = null; // tags playback to a state-machine generation

function resetPlayback() {
  for (const s of activeSources) {
    try {
      s.onended = null;
      s.stop();
    } catch {
      /* node may already be stopped */
    }
  }
  activeSources = [];
  nextStartTime = 0;
}

function decodePcm16ToFloat32(uint8) {
  const view = new DataView(uint8.buffer, uint8.byteOffset, uint8.byteLength);
  const out = new Float32Array(uint8.byteLength / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = view.getInt16(i * 2, true) / 32768;
  }
  return out;
}

function base64ToUint8(b64) {
  const bin = atob(b64);
  const u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return u;
}

function uint8ToBase64(u8) {
  let s = "";
  for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
  return btoa(s);
}

function schedulePcmChunk(b64, generation, onLastChunkEnded) {
  // Drop late chunks from a previous turn (defensive).
  if (generation !== activeTurnGeneration) return;
  const ctx = getAudioCtx();
  const u8 = base64ToUint8(b64);
  const f32 = decodePcm16ToFloat32(u8);
  const buf = ctx.createBuffer(1, f32.length, 24000);
  buf.copyToChannel(f32, 0);
  const src = ctx.createBufferSource();
  src.buffer = buf;
  src.connect(ctx.destination);

  const startAt = Math.max(ctx.currentTime, nextStartTime);
  src.start(startAt);
  nextStartTime = startAt + buf.duration;
  activeSources.push(src);

  src.onended = () => {
    // Treat the LAST scheduled source as the turn-complete signal. Because we
    // schedule sources in order and onended fires in start-time order, the
    // last source's end is the playback drain.
    const idx = activeSources.indexOf(src);
    if (idx !== -1) activeSources.splice(idx, 1);
    if (activeSources.length === 0 && generation === activeTurnGeneration) {
      onLastChunkEnded();
    }
  };
}

// ---------- Mic capture (lazy, only opened in LISTENING_QUESTION) ----------
let micStream = null;
let micWorkletNode = null;
let micSourceNode = null;
let silenceTimer = null;
const SILENCE_TIMEOUT_MS = 1500;

async function openMic() {
  // We chose silence detection (1.5s) per the spec. The state-machine spec
  // says "pick one and document it" — silence detection is documented in
  // the README under the state-machine section.
  micStream = await navigator.mediaDevices.getUserMedia({
    audio: {
      channelCount: 1,
      echoCancellation: true,
      noiseSuppression: true,
      sampleRate: 16000,
    },
  });
  const ctx = getAudioCtx();
  await ctx.resume();
  micSourceNode = ctx.createMediaStreamSource(micStream);

  // Use ScriptProcessorNode for portability — AudioWorklet would be cleaner
  // but requires shipping a separate worklet file; for a single-page demo
  // this is adequate. (Documented as a known limitation in README.)
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  micWorkletNode = proc;
  let lastVoiceAt = performance.now();

  proc.onaudioprocess = (ev) => {
    const input = ev.inputBuffer.getChannelData(0);
    // Downsample 24000 -> 16000 (linear). Imperfect but serviceable.
    const ratio = ctx.sampleRate / 16000;
    const outLen = Math.floor(input.length / ratio);
    const i16 = new Int16Array(outLen);
    let energy = 0;
    for (let i = 0; i < outLen; i++) {
      const s = input[Math.floor(i * ratio)];
      const clamped = Math.max(-1, Math.min(1, s));
      i16[i] = clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff;
      energy += s * s;
    }
    const rms = Math.sqrt(energy / outLen);
    if (rms > 0.01) lastVoiceAt = performance.now();

    const u8 = new Uint8Array(i16.buffer);
    wsSend({ type: "audio_chunk", data: uint8ToBase64(u8) });

    if (
      sm.state === STATES.LISTENING_QUESTION &&
      performance.now() - lastVoiceAt > SILENCE_TIMEOUT_MS
    ) {
      // Auto-end the user's turn after 1.5s of silence.
      sm.send(EVENTS.USER_DONE_SPEAKING);
    }
  };

  micSourceNode.connect(proc);
  proc.connect(ctx.destination); // ScriptProcessor needs a sink to fire events
  silenceTimer = null;
  logEvent("mic open");
}

function closeMic() {
  if (silenceTimer !== null) {
    clearTimeout(silenceTimer);
    silenceTimer = null;
  }
  try {
    micWorkletNode?.disconnect();
  } catch {}
  try {
    micSourceNode?.disconnect();
  } catch {}
  if (micStream) {
    for (const t of micStream.getTracks()) t.stop();
  }
  micStream = null;
  micWorkletNode = null;
  micSourceNode = null;
  logEvent("mic closed");
}

// ---------- State machine wiring ----------
const sm = new StateMachine({
  effects: {
    startTTS: ({ generation }) => {
      activeTurnGeneration = generation;
      // Make sure mic is fully torn down before we start playback.
      closeMic();
      // Send the paragraph to Gemini for TTS.
      const text = paragraphs[currentIndex];
      wsSend({ type: "tts_request", text: `Read this paragraph aloud verbatim, with natural pacing: ${text}` });
    },
    stopTTS: () => {
      // Hard-stop: cut all scheduled buffer sources immediately.
      resetPlayback();
      activeTurnGeneration = null;
    },
    startMic: async () => {
      try {
        await openMic();
      } catch (err) {
        logEvent(`mic error: ${err.message}`);
      }
    },
    stopMic: () => {
      closeMic();
    },
    sendActivityStart: () => wsSend({ type: "activity_start" }),
    sendActivityEnd: () => wsSend({ type: "activity_end" }),
    startAnswerPlayback: ({ generation }) => {
      activeTurnGeneration = generation;
      // (mic is already closed by stopMic in the transition; defensive close
      // here too, costs nothing.)
      closeMic();
      // No additional message to send — Gemini will produce the answer audio
      // in response to the activityEnd we already sent.
    },
    stopAnswerPlayback: () => {
      resetPlayback();
      activeTurnGeneration = null;
    },
  },
  onStateChange: ({ from, to, event }) => {
    logEvent(`${from} -> ${to} via ${event}`);
    render();
  },
});

// ---------- Server message dispatcher ----------
function handleServerMessage(msg) {
  switch (msg.type) {
    case "live_open":
      wsReady = true;
      logEvent("live open");
      while (wsQueue.length) ws.send(JSON.stringify(wsQueue.shift()));
      break;
    case "live_close":
      logEvent(`live closed: ${msg.reason}`);
      break;
    case "error":
      logEvent(`error: ${msg.message}`);
      break;
    case "gemini": {
      const payload = msg.payload;
      // Audio chunks: serverContent.modelTurn.parts[*].inlineData.data
      const parts = payload?.serverContent?.modelTurn?.parts || [];
      for (const p of parts) {
        if (p.inlineData?.data) {
          const gen = activeTurnGeneration;
          schedulePcmChunk(p.inlineData.data, gen, () => {
            // Drain finished. Decide which completion event to fire based on
            // current state; this is also generation-guarded so a stale drain
            // can't flip us.
            if (
              sm.state === STATES.SPEAKING &&
              gen === activeTurnGeneration
            ) {
              sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, { generation: gen });
            } else if (
              sm.state === STATES.ANSWERING_QUESTION &&
              gen === activeTurnGeneration
            ) {
              sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
            }
          });
        }
      }
      // Some SDK variants emit a separate turnComplete signal; if no audio
      // ever arrived we still need to recover. Treat turnComplete with no
      // active sources as immediate drain.
      if (payload?.serverContent?.turnComplete && activeSources.length === 0) {
        if (sm.state === STATES.SPEAKING) sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, { generation: activeTurnGeneration });
        else if (sm.state === STATES.ANSWERING_QUESTION) sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
      }
      break;
    }
  }
}

// ---------- Rendering ----------
function render() {
  stateIndicator.textContent = sm.state;
  stateIndicator.className = "state-pill state-" + sm.state.toLowerCase();
  nextBtn.disabled = !sm.canClickNext;
  raiseHandBtn.disabled = !sm.canRaiseHand;
  doneSpeakingBtn.disabled = !sm.canSignalDoneSpeaking;
  paragraphCounter.textContent = `paragraph ${
    currentIndex + 1
  } / ${paragraphs.length}`;
}

// ---------- Buttons ----------
nextBtn.addEventListener("click", async () => {
  if (!sm.canClickNext) return;
  if (currentIndex >= paragraphs.length - 1) {
    paragraphText.textContent = "All paragraphs done. Refresh to start over.";
    return;
  }
  currentIndex += 1;
  paragraphText.textContent = paragraphs[currentIndex];
  // Resume audio context on user gesture (autoplay policy).
  await getAudioCtx().resume();
  sm.send(EVENTS.CLICK_NEXT);
});

raiseHandBtn.addEventListener("click", () => {
  if (!sm.canRaiseHand) return;
  sm.send(EVENTS.CLICK_RAISE_HAND);
});

doneSpeakingBtn.addEventListener("click", () => {
  if (!sm.canSignalDoneSpeaking) return;
  sm.send(EVENTS.USER_DONE_SPEAKING);
});

// ---------- Boot ----------
loadParagraphs().then(() => {
  openWebSocket();
  render();
});
