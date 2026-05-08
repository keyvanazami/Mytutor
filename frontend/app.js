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
import {
  visualUrlForIndex,
  visualUrlForLessonIndex,
} from "/visual-url.js";
import {
  computeResumeSlice,
  timeFallback,
  MIN_USEFUL_TRANSCRIPT,
} from "/resume-slice.js";

// ---------- DOM ----------
const $ = (id) => document.getElementById(id);
const stateIndicator = $("state-indicator");
const paragraphText = $("paragraph-text");
const paragraphCounter = $("paragraph-counter");
const nextBtn = $("next-btn");
const raiseHandBtn = $("raise-hand-btn");
const doneSpeakingBtn = $("done-speaking-btn");
const eventLog = $("event-log");
const paragraphVisual = $("paragraph-visual");
const topicInput = $("topic-input");
const buildLessonBtn = $("build-lesson-btn");
const buildStatus = $("build-status");
const lessonSources = $("lesson-sources");
const lessonSourcesList = $("lesson-sources-list");

function logEvent(line) {
  const li = document.createElement("li");
  const ts = new Date().toISOString().slice(11, 23);
  li.textContent = `${ts}  ${line}`;
  eventLog.prepend(li);
}

// ---------- Paragraph data ----------
let paragraphs = [];
let currentIndex = -1;
// When non-null, visuals come from /lessons/<id>/visuals/... rather than the
// static /visuals/ tree. Set by the lesson builder; cleared on a re-load of
// the default static lesson (currently never happens at runtime — a page
// reload starts fresh).
let currentLessonId = null;

async function loadParagraphs() {
  const r = await fetch("/paragraphs.json");
  const j = await r.json();
  paragraphs = j.paragraphs;
  paragraphCounter.textContent = `paragraph 0 / ${paragraphs.length}`;
  paragraphText.textContent = `Click "Next" to start. Topic: ${j.topic}.`;
}

// Each entry in the `paragraphs` array can be either:
//   - a raw string (legacy shape)              → no bullets, render text as-is
//   - { text, bullets: [string, ...] }         → speaker reads `text`, UI shows bullets
// The two helpers below paper over the difference so the rest of the code
// can ignore which shape the current lesson uses.
function paragraphTextOf(p) {
  if (typeof p === "string") return p;
  if (p && typeof p === "object" && typeof p.text === "string") return p.text;
  return "";
}
function paragraphBulletsOf(p) {
  if (p && typeof p === "object" && Array.isArray(p.bullets)) return p.bullets;
  return null;
}

// Render the paragraph card. If bullets are available, show a tight <ul>;
// otherwise fall back to the raw paragraph text in a <p>. Either way, the
// SPEAKER reads the full text (TTS uses paragraphTextOf in startTTS).
function renderParagraphCard(p) {
  const bullets = paragraphBulletsOf(p);
  paragraphText.innerHTML = "";
  if (bullets && bullets.length > 0) {
    const ul = document.createElement("ul");
    ul.className = "paragraph-bullets";
    for (const b of bullets) {
      const li = document.createElement("li");
      li.textContent = b;
      ul.appendChild(li);
    }
    paragraphText.appendChild(ul);
  } else {
    const para = document.createElement("p");
    para.textContent = paragraphTextOf(p);
    paragraphText.appendChild(para);
  }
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
// Whether the server has signaled `serverContent.turnComplete` for the
// current generation. Audio drain alone is NOT sufficient to flip state
// to IDLE because chunks arrive streaming — the first chunk can finish
// playing before the second arrives, leaving activeSources momentarily
// empty mid-stream. We must wait for both `turnCompleteReceived` AND
// `activeSources.length === 0` before firing the completion event.
let turnCompleteReceived = false;

// ---------- Resume-after-question state ----------
// Accumulator for `serverContent.outputTranscription.text` chunks that arrive
// while we're SPEAKING. On raise-hand we freeze it; after Q&A returns to IDLE,
// we slice the original paragraph against this transcript to figure out where
// to resume. See frontend/resume-slice.js for the matching algorithm.
let pausedTranscript = "";
// Non-null between (a) ANSWERING_QUESTION→IDLE detecting an unspoken tail and
// (b) the synthesized resume turn entering SPEAKING. While set, auto-advance
// is suppressed and `startTTS` overrides the model prompt with this text.
let pendingResumeText = null;
// audioCtx.currentTime stamps used by the time-fallback path when the
// transcript is empty/unparseable.
let speakingStartedAt = 0;
let interruptedAt = 0;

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
  turnCompleteReceived = false;
}

// Fire the appropriate state-machine completion event when (a) the server
// has sent turnComplete AND (b) all scheduled audio sources have drained.
// Called from BufferSource onended and from the gemini message handler.
function maybeFireTurnDone(generation) {
  if (generation !== activeTurnGeneration) return;
  if (!turnCompleteReceived) return;
  if (activeSources.length > 0) return;
  if (sm.state === STATES.SPEAKING) {
    sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, { generation });
  } else if (sm.state === STATES.ANSWERING_QUESTION) {
    sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
  }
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
    // Audio drain → MAYBE fire completion. We can't fire it here unconditionally
    // because chunks arrive streaming and activeSources can be empty between
    // chunks. The actual completion check (waits for server `turnComplete`
    // too) happens in maybeFireTurnDone — onLastChunkEnded is now a no-op
    // kept only for backwards-compat with callers; real logic is centralized.
    const idx = activeSources.indexOf(src);
    if (idx !== -1) activeSources.splice(idx, 1);
    maybeFireTurnDone(generation);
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
      // Reset completion latch — we're starting a fresh turn, so any
      // previous turn's turnComplete signal must not leak through.
      turnCompleteReceived = false;
      // Reset the transcript accumulator and time stamp for THIS turn so
      // a future raise-hand has fresh signal to slice from.
      pausedTranscript = "";
      speakingStartedAt = audioCtx ? audioCtx.currentTime : 0;
      // Make sure mic is fully torn down before we start playback.
      closeMic();
      // Choose between a fresh-paragraph turn and a resume-from-pause turn.
      // pendingResumeText is set by the ANSWERING_QUESTION→IDLE path when
      // the transcript shows the model didn't finish the paragraph; we
      // consume and clear it here so subsequent resume turns recompute
      // their own slice from a fresh transcript.
      let prompt;
      if (pendingResumeText) {
        prompt = `Continue reading this paragraph aloud verbatim from where it was paused, with natural pacing. Do not repeat earlier sentences and do not add any preamble: ${pendingResumeText}`;
        logEvent(`resuming paragraph (${pendingResumeText.length} chars left)`);
        pendingResumeText = null;
      } else {
        const text = paragraphTextOf(paragraphs[currentIndex]);
        prompt = `Read this paragraph aloud verbatim, with natural pacing: ${text}`;
      }
      wsSend({ type: "tts_request", text: prompt });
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
      // Reset completion latch for this new (answer) turn.
      turnCompleteReceived = false;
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
    // Always render so buttons track state even during the brief IDLE
    // window before a synthesized resume CLICK_NEXT fires.
    render();
    // Resume hook: Q&A just finished. If the model didn't finish the
    // paragraph before the user interrupted, compute the unspoken tail
    // and synthesize a CLICK_NEXT on the SAME paragraph so the speaker
    // picks back up. Done SYNCHRONOUSLY (no await on audioCtx.resume —
    // the context is already running from the answer playback we just
    // finished) so the IDLE→SPEAKING transition lands in the same tick
    // and render() updates the buttons (raiseHand enabled) immediately.
    if (from === STATES.ANSWERING_QUESTION && to === STATES.IDLE) {
      const slice = computeResumeSliceForCurrentParagraph();
      if (slice) {
        pendingResumeText = slice;
        logEvent("auto-resume firing");
        // Inline equivalent of startParagraphTurn({ advance: false })
        // without the async audioCtx.resume() — context is already on.
        if (sm.canClickNext) {
          sm.send(EVENTS.CLICK_NEXT);
        }
      }
    }
  },
});

// Compute the slice to resume the current paragraph from, using the
// transcript captured during SPEAKING. Falls back to time-based estimate
// if the transcript is too short, then to re-reading the whole paragraph.
// Returns null when the model already finished the paragraph (no resume).
function computeResumeSliceForCurrentParagraph() {
  if (currentIndex < 0 || currentIndex >= paragraphs.length) return null;
  const paragraph = paragraphTextOf(paragraphs[currentIndex]);
  // Primary: transcript-based.
  const fromTranscript = computeResumeSlice(paragraph, pausedTranscript);
  if (fromTranscript) return fromTranscript;
  // computeResumeSlice returns null in two cases:
  //   (1) transcript shorter than MIN_USEFUL_TRANSCRIPT — too little signal
  //       to trust; we should try the time-based fallback.
  //   (2) transcript was meaningful AND matched the whole paragraph — model
  //       finished before the user noticed; skip resume entirely so normal
  //       auto-advance fires for the next paragraph.
  // Differentiate by transcript length.
  const transcriptLen = (pausedTranscript || "").trim().length;
  if (transcriptLen >= MIN_USEFUL_TRANSCRIPT) {
    // Case (2): whole paragraph spoken. No resume.
    return null;
  }
  // Case (1): try time-based fallback.
  const elapsed = interruptedAt - speakingStartedAt;
  const fromTime = timeFallback(paragraph, elapsed);
  if (fromTime) return fromTime;
  return null;
}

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
    case "lesson_progress":
      // Real-time progress events from the lesson builder. The HTTP
      // POST also returns the final lesson; these just keep the user
      // informed during the multi-step build.
      if (isBuildingLesson) {
        setBuildStatus(msg.message || msg.phase || "…");
      }
      logEvent(`lesson_progress[${msg.phase}]: ${msg.message ?? ""}`);
      break;
    case "gemini": {
      const payload = msg.payload;
      // Audio chunks: serverContent.modelTurn.parts[*].inlineData.data
      const parts = payload?.serverContent?.modelTurn?.parts || [];
      for (const p of parts) {
        if (p.inlineData?.data) {
          const gen = activeTurnGeneration;
          // The third argument is unused under the new drain model — audio
          // completion is now decided centrally by maybeFireTurnDone, which
          // requires both server turnComplete AND all sources drained.
          schedulePcmChunk(p.inlineData.data, gen, () => {});
        }
      }
      // Side-stream transcript of the model's own audio output (enabled
      // server-side via outputAudioTranscription). Accumulate text only
      // while we're SPEAKING — answer-playback transcripts are not useful
      // for the resume slice and would contaminate it.
      const transcriptText = payload?.serverContent?.outputTranscription?.text;
      if (typeof transcriptText === "string" && sm.state === STATES.SPEAKING) {
        pausedTranscript += transcriptText;
      }
      // Server says the model turn is fully generated. Latch the flag and
      // re-check completion (in case audio already drained while we were
      // waiting for this signal — common when chunks arrive in one burst).
      if (payload?.serverContent?.turnComplete) {
        turnCompleteReceived = true;
        maybeFireTurnDone(activeTurnGeneration);
      }
      break;
    }
  }
}

// ---------- Rendering ----------
//
// Auto-advance behavior: after the model finishes a paragraph (state flips
// to IDLE with a next paragraph available), wait AUTO_ADVANCE_MS and then
// auto-trigger Next. Cancelled the moment the user does anything that
// transitions out of IDLE (Next click, Raise hand). Skipped on the very
// first IDLE (currentIndex == -1) so the user has to start manually.
const AUTO_ADVANCE_MS = 5000;
let autoAdvanceTimer = null;
let autoAdvanceDeadline = 0;

function clearAutoAdvance() {
  if (autoAdvanceTimer !== null) {
    clearTimeout(autoAdvanceTimer);
    autoAdvanceTimer = null;
    autoAdvanceDeadline = 0;
    logEvent("auto-advance cancelled");
  }
}

function armAutoAdvance() {
  if (autoAdvanceTimer !== null) return; // already armed
  if (currentIndex < 0) return; // initial load — wait for user
  if (currentIndex >= paragraphs.length - 1) return; // last paragraph
  // CRITICAL: don't arm auto-advance if a resume is pending. The resume
  // path fires synchronously from onStateChange, but this guard belt-and-
  // suspenders against any future deferred-resume variants and is what
  // the test suite asserts.
  if (pendingResumeText !== null) return;
  autoAdvanceDeadline = Date.now() + AUTO_ADVANCE_MS;
  logEvent(`auto-advance armed (${AUTO_ADVANCE_MS / 1000}s)`);
  autoAdvanceTimer = setTimeout(() => {
    autoAdvanceTimer = null;
    autoAdvanceDeadline = 0;
    // Re-check: user might have done something between fire and now.
    if (sm.state !== STATES.IDLE) return;
    if (currentIndex >= paragraphs.length - 1) return;
    if (pendingResumeText !== null) return;
    logEvent("auto-advance firing");
    // Trigger the same path as a manual click.
    nextBtn.click();
  }, AUTO_ADVANCE_MS);
}

function render() {
  stateIndicator.textContent = sm.state;
  stateIndicator.className = "state-pill state-" + sm.state.toLowerCase();
  // While a resume is pending the state is briefly IDLE before the
  // synthesized CLICK_NEXT lands. Keep Next disabled in that window so
  // a stray click doesn't skip the resume by accident.
  nextBtn.disabled = !sm.canClickNext || pendingResumeText !== null;
  raiseHandBtn.disabled = !sm.canRaiseHand;
  doneSpeakingBtn.disabled = !sm.canSignalDoneSpeaking;
  paragraphCounter.textContent = `paragraph ${
    currentIndex + 1
  } / ${paragraphs.length}`;

  // Drive auto-advance off the rendered state.
  if (sm.state === STATES.IDLE) {
    armAutoAdvance();
  } else {
    clearAutoAdvance();
  }
}

// ---------- Visual loading ----------
// Each paragraph has its own ES module at frontend/visuals/paragraph-NN.js
// generated by scripts/generate-visuals.js. The module exports
// `init(container)` which builds an interactive visualization inside the
// container and returns a cleanup function. We dynamically `import()` the
// module on every paragraph change, mount it, and call the previous
// cleanup before swapping. The CSS adds a 200ms fade by toggling
// `.is-loaded` on the container — same contract as before.

let activeVisualCleanup = null;

async function updateVisualForIndex(i) {
  if (!paragraphVisual) return;

  // Tear down the previously-mounted module (if any) before swapping.
  if (typeof activeVisualCleanup === "function") {
    try {
      activeVisualCleanup();
    } catch (err) {
      logEvent(`visual cleanup error: ${err?.message ?? err}`);
    }
    activeVisualCleanup = null;
  }
  paragraphVisual.innerHTML = "";
  paragraphVisual.classList.remove("is-loaded");

  if (typeof i !== "number" || i < 0 || i >= paragraphs.length) {
    paragraphVisual.hidden = true;
    return;
  }

  // Cache-bust so re-runs of `gen-visuals` are picked up without hard refresh.
  // When a dynamic lesson is loaded, its visuals are namespaced under a
  // per-lesson route so different lessons don't collide in the import cache.
  const path = currentLessonId
    ? visualUrlForLessonIndex(currentLessonId, i)
    : visualUrlForIndex(i);
  const url = `/${path}?v=${Date.now()}`;

  let mod;
  try {
    mod = await import(url);
  } catch (err) {
    logEvent(`visual load failed: ${err?.message ?? err}`);
    paragraphVisual.hidden = true;
    return;
  }

  if (!mod || typeof mod.init !== "function") {
    logEvent(`visual load failed: module missing init export`);
    paragraphVisual.hidden = true;
    return;
  }

  let cleanup;
  try {
    cleanup = mod.init(paragraphVisual);
  } catch (err) {
    logEvent(`visual init threw: ${err?.message ?? err}`);
    paragraphVisual.hidden = true;
    return;
  }

  if (typeof cleanup === "function") {
    activeVisualCleanup = cleanup;
  } else {
    activeVisualCleanup = null;
    if (cleanup !== undefined) {
      logEvent(`visual init returned non-function (${typeof cleanup}); no cleanup will run`);
    }
  }

  paragraphVisual.hidden = false;
  paragraphVisual.classList.add("is-loaded");
}

// ---------- Buttons ----------

// Shared body for both manual Next clicks and synthesized resume turns.
// `advance: true`  → user pressed Next: bump currentIndex, swap paragraph
//                    text + visual, drop any pending resume.
// `advance: false` → resume same paragraph (visual + text stay): leave
//                    currentIndex alone, leave DOM alone, leave the
//                    pendingResumeText that startTTS will consume.
async function startParagraphTurn({ advance }) {
  if (!sm.canClickNext) return;
  if (advance) {
    if (currentIndex >= paragraphs.length - 1) {
      paragraphText.textContent = "All paragraphs done. Refresh to start over.";
      return;
    }
    // Manual Next clears any pending resume — user is choosing to skip
    // the rest of the current paragraph.
    if (pendingResumeText !== null) {
      logEvent("pending resume cleared by manual Next");
      pendingResumeText = null;
    }
    pausedTranscript = "";
    currentIndex += 1;
    renderParagraphCard(paragraphs[currentIndex]);
    updateVisualForIndex(currentIndex);
  }
  // Resume audio context on user gesture (autoplay policy). On the
  // synthesized resume turn this is also called from a click-driven
  // chain (Done speaking / silence detector triggers ANSWERING; the
  // call here is defensive and a no-op if already resumed).
  await getAudioCtx().resume();
  sm.send(EVENTS.CLICK_NEXT);
}

nextBtn.addEventListener("click", () => {
  startParagraphTurn({ advance: true });
});

raiseHandBtn.addEventListener("click", () => {
  if (!sm.canRaiseHand) return;
  // Stamp the interruption time for the time-based fallback when the
  // outputAudioTranscription is empty/unavailable.
  interruptedAt = audioCtx ? audioCtx.currentTime : 0;
  sm.send(EVENTS.CLICK_RAISE_HAND);
});

doneSpeakingBtn.addEventListener("click", () => {
  if (!sm.canSignalDoneSpeaking) return;
  sm.send(EVENTS.USER_DONE_SPEAKING);
});

// ---------- Lesson builder ----------
//
// POSTs the user's topic to /api/lesson, watches WebSocket
// `lesson_progress` events for live status updates, swaps the loaded
// paragraphs + visuals into the existing reader pipeline on success.

let isBuildingLesson = false;

function setBuildStatus(message, kind = "") {
  if (!buildStatus) return;
  buildStatus.hidden = !message;
  buildStatus.textContent = message || "";
  buildStatus.classList.remove("is-error", "is-done");
  if (kind === "error") buildStatus.classList.add("is-error");
  if (kind === "done") buildStatus.classList.add("is-done");
}

function setBuildControlsDisabled(disabled) {
  if (topicInput) topicInput.disabled = disabled;
  if (buildLessonBtn) {
    buildLessonBtn.disabled = disabled;
    buildLessonBtn.textContent = disabled ? "Building…" : "Build lesson";
  }
  // Block reader controls during the build so a stray click doesn't race
  // with the swap-in of new paragraphs.
  if (disabled) {
    nextBtn.disabled = true;
    raiseHandBtn.disabled = true;
    doneSpeakingBtn.disabled = true;
  } else {
    render();
  }
}

function renderSources(sources) {
  if (!lessonSources || !lessonSourcesList) return;
  lessonSourcesList.innerHTML = "";
  const all = [];
  for (const s of sources?.wikipedia ?? []) {
    if (s?.title) all.push({ label: `Wikipedia: ${s.title}`, url: s.url });
  }
  for (const s of sources?.arxiv ?? []) {
    if (s?.title) all.push({ label: `arXiv: ${s.title}`, url: s.url });
  }
  if (!all.length) {
    lessonSources.hidden = true;
    return;
  }
  for (const item of all) {
    const li = document.createElement("li");
    if (item.url) {
      const a = document.createElement("a");
      a.href = item.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = item.label;
      li.appendChild(a);
    } else {
      li.textContent = item.label;
    }
    lessonSourcesList.appendChild(li);
  }
  lessonSources.hidden = false;
}

function resetReaderState() {
  // Clear all the pieces of reader state that could leak from a prior
  // lesson into the new one.
  pendingResumeText = null;
  pausedTranscript = "";
  activeTurnGeneration = null;
  turnCompleteReceived = false;
  speakingStartedAt = 0;
  interruptedAt = 0;
  resetPlayback();
  clearAutoAdvance();
}

async function buildLesson(topic) {
  if (isBuildingLesson) return;
  isBuildingLesson = true;
  setBuildControlsDisabled(true);
  setBuildStatus(`Researching "${topic}"…`);
  if (lessonSources) lessonSources.hidden = true;

  try {
    const resp = await fetch("/api/lesson", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic }),
    });
    if (!resp.ok) {
      const body = await resp.text();
      let msg = body;
      try {
        msg = JSON.parse(body)?.error ?? body;
      } catch {}
      throw new Error(`HTTP ${resp.status}: ${msg}`);
    }
    const lesson = await resp.json();
    if (
      !lesson ||
      !Array.isArray(lesson.paragraphs) ||
      lesson.paragraphs.length === 0
    ) {
      throw new Error("Server returned an empty lesson");
    }

    // Swap into the existing reader pipeline.
    resetReaderState();
    paragraphs = lesson.paragraphs;
    currentIndex = -1;
    currentLessonId = lesson.lessonId;
    paragraphCounter.textContent = `paragraph 0 / ${paragraphs.length}`;
    paragraphText.textContent = `Click "Next" to start. Topic: ${lesson.topic}.`;
    await updateVisualForIndex(-1); // hides the figure
    renderSources(lesson.sources);

    setBuildStatus(`Done. ${paragraphs.length} paragraphs ready.`, "done");
    logEvent(`lesson built: ${lesson.lessonId} (${paragraphs.length} paragraphs)`);
  } catch (err) {
    setBuildStatus(`Build failed: ${err?.message ?? err}`, "error");
    logEvent(`lesson build failed: ${err?.message ?? err}`);
  } finally {
    isBuildingLesson = false;
    setBuildControlsDisabled(false);
  }
}

if (buildLessonBtn) {
  buildLessonBtn.addEventListener("click", () => {
    const topic = (topicInput?.value || "").trim();
    if (!topic) {
      setBuildStatus("Type a topic first.", "error");
      return;
    }
    buildLesson(topic);
  });
}
if (topicInput) {
  topicInput.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter" && !isBuildingLesson) {
      ev.preventDefault();
      buildLessonBtn?.click();
    }
  });
}

// ---------- Boot ----------
loadParagraphs().then(() => {
  openWebSocket();
  render();
});
