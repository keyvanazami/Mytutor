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
import {
  LIVE_TOOL_NAMES,
  extractToolCalls,
  resolveNavigationCall,
  navigationToolResponse,
  searchToolResponse,
  flattenResearchPayload,
} from "/live-mode.js";
import { DEBATE_WIDGETS } from "/debate-widgets.js";
import { createSilenceGate } from "/silence-gate.js";
import { createLatencyPanel } from "/latency-panel.js";
import {
  PAPER_TOOL_NAME,
  PaperCamera,
  parseCorners,
  formatCorners,
  geminiPaperToolResponse,
} from "/paper-capture.js";
import { createThinkingTracker } from "/thinking.js";

// ---------- DOM ----------
const $ = (id) => document.getElementById(id);
const stateIndicator = $("state-indicator");
const paragraphText = $("paragraph-text");
const paragraphCounter = $("paragraph-counter");
const prevBtn = $("prev-btn");
const nextBtn = $("next-btn");
const pauseBtn = $("pause-btn");
const raiseHandBtn = $("raise-hand-btn");
const doneSpeakingBtn = $("done-speaking-btn");
const eventLog = $("event-log");
const paragraphVisual = $("paragraph-visual");
const topicInput = $("topic-input");
const buildLessonBtn = $("build-lesson-btn");
const saveLessonBtn = $("save-lesson-btn");
const thinkingBrain = $("thinking-brain");
const thinkingText = $("thinking-text");
const THINKING_LABELS = { building: "Building your lesson", tool: "Working on it" };

// Buzzing brain while the tutor is working (student finished, tool or
// photo round trip in flight, lesson building) and no audio is playing.
// Also broadcast as a `tutor:thinking` event ({ thinking, reason }) so
// other features can time the same moments.
const thinking = createThinkingTracker({
  onChange: (on, reason) => {
    if (thinkingBrain) {
      thinkingBrain.hidden = !on;
      if (thinkingText && on) thinkingText.textContent = THINKING_LABELS[reason] ?? "Thinking";
    }
    document.dispatchEvent(
      new CustomEvent("tutor:thinking", { detail: { thinking: on, reason } }),
    );
  },
});
const buildStatus = $("build-status");
const lessonSources = $("lesson-sources");
const lessonSourcesList = $("lesson-sources-list");
const savedLessonsList = $("saved-lessons-list");
const goLiveBtn = $("go-live-btn");
const stopLiveBtn = $("stop-live-btn");
const livePanel = $("live-panel");
const liveStatus = $("live-status");
const liveTranscript = $("live-transcript");
const paperPreview = $("paper-preview");
const paperStatus = $("paper-status");
const debateBtn = $("debate-btn");
const stopDebateBtn = $("stop-debate-btn");
const debatePanel = $("debate-panel");
const debateStatus = $("debate-status");
const debateQuestionEl = $("debate-question");
const debateWidgetEl = $("debate-widget");
const debateTranscript = $("debate-transcript");
const liveProviderSelect = $("live-provider");
const paragraphLayoutEl = document.getElementById("paragraph-layout");
const controlsEl = document.querySelector("section.controls");
const quizLauncher = $("quiz-launcher");
const quizPanel = $("quiz-panel");
const quizQuestionEl = $("quiz-question");
const quizChoicesEl = $("quiz-choices");
const quizFeedbackEl = $("quiz-feedback");
const quizProgressEl = $("quiz-progress");
const quizStartBtn = $("quiz-start-btn");
const quizNextBtn = $("quiz-next-btn");
const quizCloseBtn = $("quiz-close-btn");

function logEvent(line) {
  const li = document.createElement("li");
  const ts = new Date().toISOString().slice(11, 23);
  li.textContent = `${ts}  ${line}`;
  eventLog.prepend(li);
}

// ---------- Paragraph data ----------
let paragraphs = [];
let currentIndex = -1;
// In live/debate mode the model drives navigation by tool call. `currentIndex`
// is what the slide deck currently SHOWS; `liveNavIndex` is the slide the model
// believes it is on. They diverge briefly: a nav tool call updates liveNavIndex
// immediately (so back-to-back calls resolve against the right base) but the
// on-screen swap is deferred until the queued audio drains — see runAtPlayhead.
let liveNavIndex = -1;
// When non-null, visuals come from /lessons/<id>/visuals/... rather than the
// static /visuals/ tree. Set by the lesson builder; cleared on a re-load of
// the default static lesson (currently never happens at runtime — a page
// reload starts fresh).
let currentLessonId = null;
// The source-id list the currently loaded lesson was built from. Used
// by the live-mode searchSources tool so additional research stays on
// the same set the user originally chose. Null when no lesson is loaded.
let currentLessonSourceIds = null;
// End-of-lesson quiz (array of {question, choices, correct, explanation})
// or null if the lesson didn't ship one. The quiz launcher pops up when
// the user reaches the last slide; the live-mode session also has the
// same quiz in its system instruction so the model can conduct it.
let currentLessonQuiz = null;
// Index into currentLessonQuiz the user is currently answering, plus the
// running score. Reset each time the quiz panel is (re)opened.
let quizIndex = 0;
let quizScore = 0;
let quizAnswered = false;

async function loadParagraphs() {
  const r = await fetch("/paragraphs.json");
  const j = await r.json();
  paragraphs = j.paragraphs;
  paragraphCounter.textContent = `slide 0 / ${paragraphs.length}`;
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

// Strip a string to a Set of content words: lowercased, alphanumeric,
// length >= 4. Good enough to filter stop words without a dictionary.
function bulletTokens(text) {
  const out = new Set();
  if (typeof text !== "string") return out;
  for (const m of text.toLowerCase().matchAll(/[a-z][a-z0-9]{3,}/g)) {
    out.add(m[0]);
  }
  return out;
}

// Per-slide bullet metadata, repopulated each time renderParagraphCard runs.
// activeBulletIdx tracks which <li> is currently highlighted so we don't
// thrash the DOM on every transcript chunk.
let bulletLis = [];
let bulletTokenSets = [];
let activeBulletIdx = -1;

// Rolling transcript buffer for the current TTS / live-mode turn. Reset on
// startTTS and on entering live mode.
let currentTurnTranscript = "";
const BULLET_MATCH_WINDOW = 240; // chars — ~one sentence's worth of recent speech

function resetBulletHighlight() {
  currentTurnTranscript = "";
  for (const li of bulletLis) li.removeAttribute("data-active");
  activeBulletIdx = -1;
}

function updateActiveBullet(deltaText) {
  if (!bulletLis.length) return;
  if (typeof deltaText === "string" && deltaText.length > 0) {
    currentTurnTranscript += deltaText;
  }
  const window = currentTurnTranscript.slice(-BULLET_MATCH_WINDOW).toLowerCase();
  if (window.length < 8) return;
  let bestIdx = -1;
  let bestScore = 0;
  for (let i = 0; i < bulletTokenSets.length; i++) {
    const tokens = bulletTokenSets[i];
    if (tokens.size === 0) continue;
    let hits = 0;
    for (const tok of tokens) {
      if (window.includes(tok)) hits++;
    }
    // Normalize so short bullets aren't unfairly preferred; require at least
    // two distinct word matches before promoting.
    if (hits >= 2 && hits / tokens.size > bestScore) {
      bestScore = hits / tokens.size;
      bestIdx = i;
    }
  }
  if (bestIdx !== activeBulletIdx) {
    if (activeBulletIdx >= 0 && bulletLis[activeBulletIdx]) {
      bulletLis[activeBulletIdx].removeAttribute("data-active");
    }
    if (bestIdx >= 0 && bulletLis[bestIdx]) {
      bulletLis[bestIdx].setAttribute("data-active", "true");
    }
    activeBulletIdx = bestIdx;
  }
}

// Render the paragraph card. If bullets are available, show a tight <ul>;
// otherwise fall back to the raw paragraph text in a <p>. Either way, the
// SPEAKER reads the full text (TTS uses paragraphTextOf in startTTS).
function renderParagraphCard(p) {
  const bullets = paragraphBulletsOf(p);
  paragraphText.innerHTML = "";
  bulletLis = [];
  bulletTokenSets = [];
  activeBulletIdx = -1;
  // Drop stale transcript text — bullets just changed, so old speech text
  // shouldn't influence which bullet on the new slide gets highlighted.
  currentTurnTranscript = "";
  if (bullets && bullets.length > 0) {
    const ul = document.createElement("ul");
    ul.className = "paragraph-bullets";
    bullets.forEach((b, i) => {
      const li = document.createElement("li");
      li.textContent = b;
      li.dataset.bulletIndex = String(i);
      ul.appendChild(li);
      bulletLis.push(li);
      bulletTokenSets.push(bulletTokens(b));
    });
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

// Tees model playback into an analyser so the mic loop can compute a
// running playback RMS and gate self-echo in live mode (Meet round-trip
// loop is invisible to the browser's getUserMedia echoCancellation).
let playbackAnalyser = null;
function getPlaybackAnalyser() {
  if (!playbackAnalyser) {
    const ctx = getAudioCtx();
    playbackAnalyser = ctx.createAnalyser();
    playbackAnalyser.fftSize = 512;
    playbackAnalyser.smoothingTimeConstant = 0.6;
    playbackAnalyser.connect(ctx.destination);
  }
  return playbackAnalyser;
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
// Marks raise-hand presses that started from IDLE rather than SPEAKING —
// i.e. the user is asking a follow-up or between-paragraph question,
// NOT interrupting an in-progress read. The post-Q&A return-to-IDLE
// hook checks this flag and skips the resume-slice computation entirely
// (otherwise an incomplete transcript could produce a spurious "resume
// the previous paragraph" turn after a follow-up).
let raiseHandWasFollowUp = false;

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
  thinking.audioDrained();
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
  // Drop late chunks from a previous turn (defensive). `null` on either
  // side means "no active turn"; both being null must NOT pass the check
  // (that would let post-pause chunks through — see the gemini handler
  // for the matching guard).
  if (generation === null || generation !== activeTurnGeneration) return;
  const ctx = getAudioCtx();
  const u8 = base64ToUint8(b64);
  const f32 = decodePcm16ToFloat32(u8);
  const buf = ctx.createBuffer(1, f32.length, 24000);
  buf.copyToChannel(f32, 0);
  const src = ctx.createBufferSource();
  src.buffer = buf;
  src.connect(getPlaybackAnalyser());

  const startAt = Math.max(ctx.currentTime, nextStartTime);
  src.start(startAt);
  nextStartTime = startAt + buf.duration;
  activeSources.push(src);
  thinking.audioStarted();

  src.onended = () => {
    // Audio drain → MAYBE fire completion. We can't fire it here unconditionally
    // because chunks arrive streaming and activeSources can be empty between
    // chunks. The actual completion check (waits for server `turnComplete`
    // too) happens in maybeFireTurnDone — onLastChunkEnded is now a no-op
    // kept only for backwards-compat with callers; real logic is centralized.
    const idx = activeSources.indexOf(src);
    if (idx !== -1) activeSources.splice(idx, 1);
    if (activeSources.length === 0) thinking.audioDrained();
    maybeFireTurnDone(generation);
  };
}

// Run a visual side-effect (slide swap, bullet highlight) in sync with the
// spoken audio rather than the instant the tool-call frame arrives. Gemini
// streams audio into a playback buffer (nextStartTime tracks the end of the
// queue) but tool calls are delivered synchronously, so executing them
// immediately makes the screen jump ahead of the voice. We instead wait until
// the audio queued *now* has finished playing — that boundary is exactly where
// the model stops narrating the old slide and starts the new one.
//
// Tagged with the current live generation: stopLivePlayback (user interruption,
// session restart) bumps liveAudioGeneration, which cancels any pending swap so
// we don't flip to a slide the model abandoned.
function runAtPlayhead(fn) {
  const ctx = getAudioCtx();
  const gen = liveAudioGeneration;
  const delayMs = (nextStartTime - ctx.currentTime) * 1000;
  if (delayMs <= 16) {
    fn();
    return;
  }
  setTimeout(() => {
    if (gen !== liveAudioGeneration) return; // interrupted or superseded
    fn();
  }, delayMs);
}

// ---------- Mic capture (lazy, only opened in LISTENING_QUESTION) ----------
let micStream = null;
let micWorkletNode = null;
let micSourceNode = null;
let silenceTimer = null;
const SILENCE_TIMEOUT_MS = 1500;
const micSilenceGate = createSilenceGate();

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

    // Echo gate (live mode only — half-duplex mode tears down the mic
    // during playback, so this path can't be reached there). Browser AEC
    // can't see Meet's round-trip echo loop, so drop frames where the
    // mic is quieter than current playback by less than ECHO_GATE_FACTOR.
    if (isLiveModeActive && playbackAnalyser) {
      const pbBuf = new Uint8Array(playbackAnalyser.fftSize);
      playbackAnalyser.getByteTimeDomainData(pbBuf);
      let pbSumSq = 0;
      for (let i = 0; i < pbBuf.length; i++) {
        const x = (pbBuf[i] - 128) / 128;
        pbSumSq += x * x;
      }
      const playbackRms = Math.sqrt(pbSumSq / pbBuf.length);
      const ECHO_THRESHOLD = 0.005;
      const ECHO_GATE_FACTOR = 1.5;
      if (playbackRms > ECHO_THRESHOLD && rms < playbackRms * ECHO_GATE_FACTOR) {
        return;
      }
    }

    const u8 = new Uint8Array(i16.buffer);
    if (isLiveModeActive || isDebateModeActive) {
      // Live/Debate: don't stream silence. It is billed like speech and
      // piles up in the session context over a long homework session.
      const now = performance.now();
      const { send, streamEnd } = micSilenceGate.push(u8, rms, now);
      if (rms > micSilenceGate.threshold && send.length) latency.voice(now);
      for (const chunk of send) wsSend({ type: "audio_chunk", data: uint8ToBase64(chunk) });
      if (streamEnd) {
        wsSend({ type: "audio_stream_end" });
        thinking.expectReply();
      }
    } else {
      wsSend({ type: "audio_chunk", data: uint8ToBase64(u8) });
    }

    if (
      sm.state === STATES.LISTENING_QUESTION &&
      performance.now() - lastVoiceAt > SILENCE_TIMEOUT_MS
    ) {
      // Auto-end the user's turn after 1.5s of silence.
      sm.send(EVENTS.USER_DONE_SPEAKING);
    }
  };

  micSilenceGate.reset();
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
      resetBulletHighlight();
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
        prompt = `Continue reading this slide aloud verbatim from where it was paused, with natural pacing. Do not repeat earlier sentences and do not add any preamble: ${pendingResumeText}`;
        logEvent(`resuming slide (${pendingResumeText.length} chars left)`);
        pendingResumeText = null;
      } else {
        const text = paragraphTextOf(paragraphs[currentIndex]);
        prompt = `Read this slide aloud verbatim, with natural pacing: ${text}`;
      }
      wsSend({ type: "tts_request", text: prompt });
      thinking.expectReply();
    },
    stopTTS: () => {
      // Hard-stop: cut all scheduled buffer sources immediately.
      resetPlayback();
      activeTurnGeneration = null;
      thinking.turnEnded();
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
    sendActivityEnd: () => {
      wsSend({ type: "activity_end" });
      thinking.expectReply();
    },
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
      thinking.turnEnded();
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
      // If the raise-hand that started this Q&A was a follow-up from IDLE
      // (not an interruption of SPEAKING), there's nothing to resume —
      // skip the slice logic and let auto-advance handle the next move.
      if (raiseHandWasFollowUp) {
        raiseHandWasFollowUp = false;
        return;
      }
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
          // Drop chunks when there is no active turn — this happens when
          // the user paused / raised hand / Q&A just ended. Gemini doesn't
          // know we cut and keeps streaming the rest of the model's
          // utterance over the WS; without this guard those late chunks
          // would slip past the schedulePcmChunk generation check
          // (null === null) and keep playing after Pause. Was the
          // "pause doesn't stop the audio" bug in half-duplex.
          if (gen === null) continue;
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
        updateActiveBullet(transcriptText);
      }
      // Server says the model turn is fully generated. Latch the flag and
      // re-check completion (in case audio already drained while we were
      // waiting for this signal — common when chunks arrive in one burst).
      if (payload?.serverContent?.turnComplete) {
        thinking.turnEnded();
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
  // Don't arm in live mode: the live conversation has its own turn-taking
  // (Gemini's automatic VAD + the navigation tools); the half-duplex
  // auto-advance has no business firing CLICK_NEXT here. It would bump
  // `activeTurnGeneration` and silence the live audio stream.
  if (isLiveModeActive) return;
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
  // In live mode the half-duplex state machine is dormant — disable every
  // button that would fire an SM transition. A stray click here would
  // bump `activeTurnGeneration` via the startTTS effect and silence every
  // incoming live audio chunk. Bug #1 in the no-sound report.
  if (isLiveModeActive) {
    prevBtn.disabled = true;
    nextBtn.disabled = true;
    pauseBtn.disabled = true;
    raiseHandBtn.disabled = true;
    doneSpeakingBtn.disabled = true;
    if (saveLessonBtn) saveLessonBtn.disabled = true;
    if (goLiveBtn) goLiveBtn.disabled = true;
    if (debateBtn) debateBtn.disabled = true;
    if (liveProviderSelect) liveProviderSelect.disabled = true;
    paragraphCounter.textContent = `slide ${currentIndex + 1} / ${paragraphs.length}`;
    return;
  }
  // Next is enabled in IDLE except when:
  //   - a resume is pending (auto-resume is firing or user just paused —
  //     Next would skip the rest of the paused paragraph; we keep it
  //     enabled actually, that's the documented "manual override")
  //   - the user is on the last paragraph
  // We keep Next disabled while pending-resume is set ONLY in the brief
  // window where the auto-resume is about to fire (after Q&A); the pause
  // flow sets pendingResumeText AND stays in IDLE long-term, in which
  // case the user should be free to skip ahead via Next.
  // Manual nav (Next/Prev) is allowed whenever the state machine accepts
  // a CLICK_NEXT — i.e. IDLE. If pendingResumeText is set it means either
  // (a) the user paused and may want to skip ahead, or
  // (b) the auto-resume from Q&A is about to fire synchronously and
  //     render() won't be re-entered until after it lands as SPEAKING.
  // Neither case requires us to disable nav.
  const lastParagraph =
    paragraphs.length > 0 && currentIndex >= paragraphs.length - 1;
  nextBtn.disabled = !sm.canClickNext || lastParagraph;
  prevBtn.disabled = !sm.canClickNext || currentIndex <= 0;
  raiseHandBtn.disabled = !sm.canRaiseHand;
  doneSpeakingBtn.disabled = !sm.canSignalDoneSpeaking;

  // Pause button doubles as Resume:
  //   * SPEAKING                   → "Pause" (enabled)
  //   * IDLE + pendingResumeText  → "Resume" (enabled)
  //   * everything else           → disabled
  if (sm.state === STATES.SPEAKING) {
    pauseBtn.textContent = "Pause";
    pauseBtn.disabled = false;
  } else if (sm.state === STATES.IDLE && pendingResumeText !== null) {
    pauseBtn.textContent = "Resume";
    pauseBtn.disabled = false;
  } else {
    pauseBtn.textContent = "Pause";
    pauseBtn.disabled = true;
  }

  // Save is only enabled when there's a live lesson in memory.
  if (saveLessonBtn) {
    saveLessonBtn.disabled =
      currentLessonId === null || isBuildingLesson || isSavingLesson;
  }

  // Go Live is enabled only when a lesson is loaded AND we're not already
  // in some other audio state (would compete with the half-duplex audio).
  if (goLiveBtn) {
    goLiveBtn.disabled =
      currentLessonId === null ||
      isLiveModeActive ||
      isDebateModeActive ||
      sm.state !== STATES.IDLE ||
      isBuildingLesson;
  }
  if (debateBtn) {
    debateBtn.disabled =
      currentLessonId === null ||
      isLiveModeActive ||
      isDebateModeActive ||
      sm.state !== STATES.IDLE ||
      isBuildingLesson;
  }
  // The provider is fixed for the lifetime of a live/debate session; pick
  // a different one by stopping and starting again.
  if (liveProviderSelect) {
    liveProviderSelect.disabled = isLiveModeActive || isDebateModeActive;
  }

  paragraphCounter.textContent = `slide ${
    currentIndex + 1
  } / ${paragraphs.length}`;

  // Drive auto-advance off the rendered state.
  if (sm.state === STATES.IDLE) {
    armAutoAdvance();
  } else {
    clearAutoAdvance();
  }

  // Surface the end-of-lesson quiz launcher when applicable.
  maybeOfferQuiz();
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

// Shared body for Next, Prev, and synthesized resume turns.
// `delta = +1`  → Next: bump currentIndex, swap text+visual, drop pending resume.
// `delta = -1`  → Prev: decrement currentIndex, swap text+visual, drop pending resume.
// `delta =  0`  → Resume same paragraph: leave currentIndex/DOM alone, let
//                  startTTS consume the pendingResumeText that's already set.
async function startParagraphTurn({ delta }) {
  if (!sm.canClickNext) return;
  // CRITICAL: kill any pending auto-advance BEFORE the async work below.
  // Otherwise the timer can fire during `await audioCtx.resume()` while
  // we're still in IDLE, race our own CLICK_NEXT, and ship the model the
  // wrong paragraph. Was bug #2 in the Prev→flip-to-next-page report.
  clearAutoAdvance();
  if (delta !== 0) {
    const target = currentIndex + delta;
    if (target < 0) return;
    if (target >= paragraphs.length) {
      paragraphText.textContent = "All slides done. Refresh to start over.";
      return;
    }
    // Navigating clears any pending resume — user is choosing to skip
    // the rest of the current paragraph.
    if (pendingResumeText !== null) {
      logEvent("pending resume cleared by manual navigation");
      pendingResumeText = null;
    }
    pausedTranscript = "";
    currentIndex = target;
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
  startParagraphTurn({ delta: +1 });
});

prevBtn.addEventListener("click", () => {
  startParagraphTurn({ delta: -1 });
});

// Pause / Resume share one button. While SPEAKING it pauses (cuts audio,
// captures the partial transcript, stays in IDLE without auto-advancing).
// While IDLE with a pending resume it fires the resume turn — startTTS
// consumes `pendingResumeText` and the model continues from the slice.
pauseBtn.addEventListener("click", async () => {
  if (sm.state === STATES.SPEAKING) {
    // Stamp the pause time for the time-based fallback, the same way
    // raise-hand does. (Transcript-based slicing usually wins, but the
    // stamp is cheap and makes pause robust to transcripts being off.)
    interruptedAt = audioCtx ? audioCtx.currentTime : 0;
    sm.send(EVENTS.CLICK_PAUSE);
    // After the SPEAKING→IDLE transition lands, compute the resume slice
    // so a subsequent Pause-button click (now labelled Resume) picks up
    // exactly where we cut.
    const slice = computeResumeSliceForCurrentParagraph();
    if (slice) {
      pendingResumeText = slice;
      logEvent(`paused (${slice.length} chars remaining)`);
    } else {
      logEvent("paused (no resume slice; click Next or Resume to retry)");
    }
    render();
    return;
  }
  // IDLE with pendingResumeText — Resume the paused paragraph.
  if (pendingResumeText !== null && sm.canClickNext) {
    await startParagraphTurn({ delta: 0 });
  }
});

raiseHandBtn.addEventListener("click", () => {
  if (!sm.canRaiseHand) return;
  // Two flavors of raise-hand:
  //   * from SPEAKING: an interruption — afterwards we may need to compute
  //     a resume slice for the partly-read paragraph
  //   * from IDLE: a follow-up / between-paragraph question — we should
  //     NOT try to resume anything; user is just continuing the dialog
  raiseHandWasFollowUp = sm.state === STATES.IDLE;
  // Stamp the interruption time for the time-based fallback when the
  // outputAudioTranscription is empty/unavailable. (Only meaningful for
  // the SPEAKING-interruption flavor; harmless to set for follow-ups.)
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
// Locks the Save button while a save POST is in flight to prevent
// double-saves (also disabled by isBuildingLesson during a build).
let isSavingLesson = false;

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
    prevBtn.disabled = true;
    nextBtn.disabled = true;
    pauseBtn.disabled = true;
    raiseHandBtn.disabled = true;
    doneSpeakingBtn.disabled = true;
    if (saveLessonBtn) saveLessonBtn.disabled = true;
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
  for (const s of sources?.openalex ?? []) {
    if (s?.title) all.push({ label: `OpenAlex: ${s.title}`, url: s.url });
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
  raiseHandWasFollowUp = false;
  resetPlayback();
  clearAutoAdvance();
  closeQuiz();
  if (quizLauncher) quizLauncher.hidden = true;
}

// Level selector lives in a fieldset of <input type="radio" name="level">.
// Reads the currently checked one; falls back to "enthusiast" if none is
// selected (the HTML pre-checks it, but be defensive).
function getSelectedLevel() {
  const checked = document.querySelector('input[name="level"]:checked');
  const v = checked?.value;
  if (v === "beginner" || v === "enthusiast" || v === "advanced") return v;
  return "enthusiast";
}

// Source checkboxes — fieldset of <input type="checkbox" name="source">.
// Returns an array of selected source ids; empty array (= "none picked")
// is left as-is, the server will fall back to its default set.
function getSelectedSources() {
  return [...document.querySelectorAll('input[name="source"]:checked')].map(
    (el) => el.value,
  );
}

async function buildLesson(topic, level, sourceIds) {
  if (isBuildingLesson) return;
  isBuildingLesson = true;
  thinking.setBuilding(true);
  setBuildControlsDisabled(true);
  const sourcesLabel = sourceIds.length ? sourceIds.join(" + ") : "default sources";
  setBuildStatus(`Researching "${topic}" (${sourcesLabel}) at ${level} level…`);
  if (lessonSources) lessonSources.hidden = true;

  try {
    const resp = await fetch("/api/lesson", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, level, sources: sourceIds }),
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
    currentLessonSourceIds = Array.isArray(lesson.sourceIds)
      ? lesson.sourceIds.slice()
      : sourceIds.slice();
    currentLessonQuiz = Array.isArray(lesson.quiz) ? lesson.quiz : null;
    paragraphCounter.textContent = `slide 0 / ${paragraphs.length}`;
    paragraphText.textContent = `Click "Next" to start. Topic: ${lesson.topic}.`;
    await updateVisualForIndex(-1); // hides the figure
    renderSources(lesson.sources);

    setBuildStatus(`Done. ${paragraphs.length} slides ready.`, "done");
    logEvent(`lesson built: ${lesson.lessonId} (${paragraphs.length} slides)`);
  } catch (err) {
    setBuildStatus(`Build failed: ${err?.message ?? err}`, "error");
    logEvent(`lesson build failed: ${err?.message ?? err}`);
  } finally {
    isBuildingLesson = false;
    thinking.setBuilding(false);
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
    const sourceIds = getSelectedSources();
    if (!sourceIds.length) {
      setBuildStatus("Pick at least one research source.", "error");
      return;
    }
    buildLesson(topic, getSelectedLevel(), sourceIds);
  });
}

// ---------- Saved lessons ----------
//
// Save = POST /api/saved-lessons/:id with the current in-memory lesson id.
// List = GET /api/saved-lessons.
// Load = GET /api/saved-lessons/:id (server restores the lesson to the in-
//        memory cache, returns the manifest; we then swap the reader to it).
// Delete = DELETE /api/saved-lessons/:id.
//
// The store is abstract on the server side — backend/lesson-store.js (and
// python_backend/lesson_store.py) hide where these actually persist.

async function saveCurrentLesson() {
  if (!currentLessonId || isSavingLesson) return;
  isSavingLesson = true;
  render();
  setBuildStatus("Saving lesson…");
  try {
    const resp = await fetch(
      `/api/saved-lessons/${encodeURIComponent(currentLessonId)}`,
      { method: "POST" },
    );
    if (!resp.ok) {
      const body = await resp.text();
      let msg = body;
      try {
        msg = JSON.parse(body)?.error ?? body;
      } catch {}
      throw new Error(`HTTP ${resp.status}: ${msg}`);
    }
    const manifest = await resp.json();
    setBuildStatus(
      `Saved "${manifest.topic ?? "lesson"}" (${manifest.paragraphCount ?? "?"} slides).`,
      "done",
    );
    logEvent(`lesson saved: ${manifest.id}`);
    await refreshSavedLessonsList();
  } catch (err) {
    setBuildStatus(`Save failed: ${err?.message ?? err}`, "error");
    logEvent(`save failed: ${err?.message ?? err}`);
  } finally {
    isSavingLesson = false;
    render();
  }
}

async function refreshSavedLessonsList() {
  if (!savedLessonsList) return;
  try {
    const resp = await fetch("/api/saved-lessons");
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const { items } = await resp.json();
    renderSavedLessonsList(items || []);
  } catch (err) {
    savedLessonsList.innerHTML = "";
    const li = document.createElement("li");
    li.className = "saved-empty";
    li.textContent = `Failed to load saved lessons: ${err?.message ?? err}`;
    savedLessonsList.appendChild(li);
  }
}

function formatSavedDate(ms) {
  if (!ms) return "";
  const d = new Date(ms);
  // Local short date+time, e.g. "5/10 14:23".
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function renderSavedLessonsList(items) {
  if (!savedLessonsList) return;
  savedLessonsList.innerHTML = "";
  if (!items.length) {
    const li = document.createElement("li");
    li.className = "saved-empty";
    li.textContent = "No saved lessons yet.";
    savedLessonsList.appendChild(li);
    return;
  }
  for (const item of items) {
    const li = document.createElement("li");
    const info = document.createElement("div");
    info.className = "saved-info";
    const topic = document.createElement("span");
    topic.className = "saved-topic";
    topic.textContent = item.topic || "(untitled)";
    const meta = document.createElement("span");
    meta.className = "saved-meta";
    const parts = [];
    if (item.level) parts.push(item.level);
    if (item.paragraphCount) parts.push(`${item.paragraphCount} slides`);
    if (item.savedAt) parts.push(formatSavedDate(item.savedAt));
    meta.textContent = parts.join(" · ");
    info.appendChild(topic);
    info.appendChild(meta);
    li.appendChild(info);

    const loadBtn = document.createElement("button");
    loadBtn.className = "saved-load";
    loadBtn.textContent = "Load";
    loadBtn.addEventListener("click", () => loadSavedLesson(item.id));
    li.appendChild(loadBtn);

    const delBtn = document.createElement("button");
    delBtn.className = "saved-delete";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", () => deleteSavedLesson(item.id, item.topic));
    li.appendChild(delBtn);

    savedLessonsList.appendChild(li);
  }
}

async function loadSavedLesson(id) {
  if (isBuildingLesson) return;
  setBuildStatus("Loading saved lesson…");
  try {
    const resp = await fetch(`/api/saved-lessons/${encodeURIComponent(id)}`);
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
      throw new Error("Saved lesson is empty");
    }
    // Same swap as a freshly built lesson — reset reader state, point at
    // the lesson's in-memory namespace, render the first card.
    resetReaderState();
    paragraphs = lesson.paragraphs;
    currentIndex = -1;
    currentLessonId = lesson.lessonId;
    currentLessonSourceIds = Array.isArray(lesson.sourceIds)
      ? lesson.sourceIds.slice()
      : null;
    currentLessonQuiz = Array.isArray(lesson.quiz) ? lesson.quiz : null;
    paragraphCounter.textContent = `slide 0 / ${paragraphs.length}`;
    paragraphText.textContent = `Click "Next" to start. Topic: ${lesson.topic}.`;
    await updateVisualForIndex(-1);
    renderSources(lesson.sources);
    setBuildStatus(`Loaded "${lesson.topic}" (${paragraphs.length} slides).`, "done");
    logEvent(`lesson loaded: ${lesson.lessonId} (${paragraphs.length} slides)`);
    render();
  } catch (err) {
    setBuildStatus(`Load failed: ${err?.message ?? err}`, "error");
    logEvent(`load failed: ${err?.message ?? err}`);
  }
}

async function deleteSavedLesson(id, topic) {
  if (!confirm(`Delete saved lesson "${topic ?? id}"?`)) return;
  try {
    const resp = await fetch(`/api/saved-lessons/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
    if (!resp.ok) {
      const body = await resp.text();
      let msg = body;
      try {
        msg = JSON.parse(body)?.error ?? body;
      } catch {}
      throw new Error(`HTTP ${resp.status}: ${msg}`);
    }
    logEvent(`saved lesson deleted: ${id}`);
    await refreshSavedLessonsList();
  } catch (err) {
    setBuildStatus(`Delete failed: ${err?.message ?? err}`, "error");
    logEvent(`delete failed: ${err?.message ?? err}`);
  }
}

if (saveLessonBtn) {
  saveLessonBtn.addEventListener("click", () => {
    saveCurrentLesson();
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

// ---------- End-of-lesson quiz (half-duplex) ----------
//
// Multi-choice quiz that appears after the user reaches the last slide.
// The quiz JSON is generated at lesson-build time and ships in the
// /api/lesson response (and the saved-lesson manifest). The live-mode
// session also gets it in the system instruction so the model can
// conduct it conversationally — see backend/live-tools.js.

function maybeOfferQuiz() {
  if (!quizLauncher) return;
  // Show the launcher when (a) we have a quiz, (b) we're on the last
  // slide, (c) we're in IDLE (model just finished reading it), and
  // (d) we're not in live mode (the model handles it there).
  const lastSlide =
    paragraphs.length > 0 && currentIndex === paragraphs.length - 1;
  const show =
    Array.isArray(currentLessonQuiz) &&
    currentLessonQuiz.length > 0 &&
    lastSlide &&
    sm.state === STATES.IDLE &&
    !isLiveModeActive &&
    quizPanel?.hidden !== false;
  quizLauncher.hidden = !show;
}

function openQuiz() {
  if (!quizPanel || !Array.isArray(currentLessonQuiz) || currentLessonQuiz.length === 0) return;
  // Auto-advance would compete with the quiz; kill it for the duration.
  clearAutoAdvance();
  quizIndex = 0;
  quizScore = 0;
  quizAnswered = false;
  if (quizLauncher) quizLauncher.hidden = true;
  quizPanel.hidden = false;
  renderQuizQuestion();
}

function closeQuiz() {
  if (!quizPanel) return;
  quizPanel.hidden = true;
  if (quizFeedbackEl) quizFeedbackEl.hidden = true;
  if (quizChoicesEl) quizChoicesEl.innerHTML = "";
  quizIndex = 0;
  quizScore = 0;
  quizAnswered = false;
}

function renderQuizQuestion() {
  if (!quizPanel || !Array.isArray(currentLessonQuiz)) return;
  const total = currentLessonQuiz.length;
  if (quizIndex >= total) {
    renderQuizFinished();
    return;
  }
  const q = currentLessonQuiz[quizIndex];
  quizAnswered = false;
  if (quizProgressEl) {
    quizProgressEl.textContent = `${quizIndex + 1} / ${total}  ·  score ${quizScore}`;
  }
  if (quizQuestionEl) quizQuestionEl.textContent = q.question;
  if (quizFeedbackEl) {
    quizFeedbackEl.hidden = true;
    quizFeedbackEl.className = "quiz-feedback";
    quizFeedbackEl.textContent = "";
  }
  if (quizChoicesEl) {
    quizChoicesEl.innerHTML = "";
    q.choices.forEach((choice, i) => {
      const btn = document.createElement("button");
      btn.className = "quiz-choice";
      btn.type = "button";
      btn.textContent = `${String.fromCharCode(65 + i)}. ${choice}`;
      btn.addEventListener("click", () => handleQuizAnswer(i, btn));
      quizChoicesEl.appendChild(btn);
    });
  }
  if (quizNextBtn) {
    quizNextBtn.disabled = true;
    quizNextBtn.textContent =
      quizIndex + 1 >= total ? "See score" : "Next question";
  }
}

function handleQuizAnswer(choiceIndex, btnEl) {
  if (quizAnswered) return;
  const q = currentLessonQuiz?.[quizIndex];
  if (!q) return;
  quizAnswered = true;
  const correctEl = quizChoicesEl?.children?.[q.correct];
  const isCorrect = choiceIndex === q.correct;
  if (isCorrect) {
    quizScore += 1;
    btnEl?.classList.add("is-correct");
  } else {
    btnEl?.classList.add("is-wrong");
    correctEl?.classList.add("is-correct");
  }
  // Disable every choice once an answer is locked in.
  if (quizChoicesEl) {
    for (const c of quizChoicesEl.children) c.disabled = true;
  }
  if (quizFeedbackEl) {
    quizFeedbackEl.hidden = false;
    quizFeedbackEl.classList.add(isCorrect ? "is-correct" : "is-wrong");
    quizFeedbackEl.textContent = isCorrect
      ? `Correct. ${q.explanation || ""}`
      : `Not quite. ${q.explanation || ""}`;
  }
  if (quizProgressEl) {
    quizProgressEl.textContent = `${quizIndex + 1} / ${currentLessonQuiz.length}  ·  score ${quizScore}`;
  }
  if (quizNextBtn) quizNextBtn.disabled = false;
}

function renderQuizFinished() {
  const total = currentLessonQuiz?.length ?? 0;
  if (quizQuestionEl) {
    quizQuestionEl.textContent = `You scored ${quizScore} of ${total}.`;
  }
  if (quizChoicesEl) quizChoicesEl.innerHTML = "";
  if (quizFeedbackEl) {
    quizFeedbackEl.hidden = false;
    quizFeedbackEl.className = "quiz-feedback";
    if (quizScore === total) {
      quizFeedbackEl.textContent =
        "All correct — you've nailed it. Close this to keep using the reader.";
      quizFeedbackEl.classList.add("is-correct");
    } else if (quizScore >= total / 2) {
      quizFeedbackEl.textContent =
        "Solid pass. Review the slides where you missed, or try again.";
    } else {
      quizFeedbackEl.textContent =
        "Worth another pass through the slides. Click Close to revisit them.";
      quizFeedbackEl.classList.add("is-wrong");
    }
  }
  if (quizProgressEl) quizProgressEl.textContent = `done`;
  if (quizNextBtn) {
    quizNextBtn.disabled = false;
    quizNextBtn.textContent = "Restart quiz";
  }
}

if (quizStartBtn) {
  quizStartBtn.addEventListener("click", () => openQuiz());
}
if (quizNextBtn) {
  quizNextBtn.addEventListener("click", () => {
    if (quizIndex + 1 >= (currentLessonQuiz?.length ?? 0) && quizAnswered) {
      // We just finished the last question — show the score screen.
      quizIndex += 1;
      renderQuizQuestion();
      return;
    }
    // From the score screen, Restart resets and re-renders Q1.
    if (quizIndex >= (currentLessonQuiz?.length ?? 0)) {
      quizIndex = 0;
      quizScore = 0;
      renderQuizQuestion();
      return;
    }
    // Normal "next question" path.
    quizIndex += 1;
    renderQuizQuestion();
  });
}
if (quizCloseBtn) {
  quizCloseBtn.addEventListener("click", () => closeQuiz());
}

// ---------- Latency stopwatch (Go live / Debate) ----------

const latency = createLatencyPanel({ logEvent, getProvider: () => liveProvider });

// ---------- Live mode (full-interactive conversational tutoring) ----------
//
// Live mode bypasses the half-duplex state machine entirely. The mic
// stays continuously open, Gemini's automatic VAD decides when to speak
// and when to listen, and the model can call function tools to navigate
// the lesson or run additional research queries.
//
// Wire choreography:
//   1. Browser closes the half-duplex WS (if open).
//   2. Browser opens a new WS to /ws?mode=live.
//   3. Browser sends `live_init { lessonId, startIndex }`.
//   4. Server opens a Gemini Live session pre-configured with the lesson
//      paragraphs in the system instruction + function tools.
//   5. Server sends `live_open`. Browser starts the mic.
//   6. As audio arrives, browser plays it; as user speaks, browser sends
//      `audio_chunk`s; Gemini's VAD decides the turn structure.
//   7. When Gemini emits a toolCall, the browser dispatches it
//      (navigation tools mutate the DOM; searchSources hits /api/research)
//      and sends back `tool_response`.
//   8. Stop-live closes the WS, closes the mic, and reopens the half-
//      duplex WS so the regular reader is ready again.

let isLiveModeActive = false;
let liveAudioGeneration = 0;

// ---------- Realtime provider (Gemini Live vs OpenAI Realtime) ----------
//
// Go live and Debate mode can run on either provider. The server adapts
// OpenAI Realtime events to the Gemini wire shape, so everything below
// the WebSocket URL is provider-agnostic. The half-duplex reader always
// uses Gemini.

const PROVIDER_LABELS = { gemini: "Gemini Live", openai: "OpenAI Realtime" };
const PROVIDER_STORAGE_KEY = "live-test.liveProvider";
let liveProvider = "gemini";
try {
  const saved = localStorage.getItem(PROVIDER_STORAGE_KEY);
  if (saved && PROVIDER_LABELS[saved]) liveProvider = saved;
} catch { /* storage unavailable — keep default */ }
if (liveProviderSelect) {
  liveProviderSelect.value = liveProvider;
  liveProviderSelect.addEventListener("change", () => {
    if (!PROVIDER_LABELS[liveProviderSelect.value]) return;
    liveProvider = liveProviderSelect.value;
    try { localStorage.setItem(PROVIDER_STORAGE_KEY, liveProvider); } catch {}
    logEvent(`realtime provider: ${PROVIDER_LABELS[liveProvider]}`);
  });
}

function liveWsUrl(mode) {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${location.host}/ws?mode=${mode}&provider=${encodeURIComponent(liveProvider)}`;
}

function providerLabel(id) {
  return PROVIDER_LABELS[id] || PROVIDER_LABELS[liveProvider];
}

// Mark providers whose API key the server lacks so the failure is visible
// before the user clicks Go live.
fetch("/healthz")
  .then((r) => (r.ok ? r.json() : null))
  .then((h) => {
    if (!h || !liveProviderSelect) return;
    const missing = { gemini: !h.hasKey, openai: !h.hasOpenAIKey };
    for (const opt of liveProviderSelect.options) {
      if (missing[opt.value]) opt.textContent = `${PROVIDER_LABELS[opt.value]} (no API key)`;
    }
  })
  .catch(() => {});


// Overhead camera for the lookAtPaper tool. `?paperCam=<label text>` in
// the URL picks a specific camera; `?paperCrop=x,y,w,h` (fractions)
// crops the desk out around the page; `?paperFlip=1` mirrors it.
// For the iPad mirror clip, `?paperCorners=...` flattens the slanted,
// mirrored view, and `?paperCalibrate=1` lets you click the corners.
const paperParams = new URLSearchParams(location.search);
const paperCamera = new PaperCamera({
  labelMatch: paperParams.get("paperCam") || undefined,
  crop: parsePaperCrop(paperParams.get("paperCrop")),
  corners: parseCorners(paperParams.get("paperCorners")),
  flip: paperParams.get("paperFlip") === "1",
  readSide: 0, // the page reader only runs in tutor mode (board.js)
  preview: paperPreview,
});

function parsePaperCrop(raw) {
  const n = String(raw || "").split(",").map(Number);
  if (n.length !== 4 || n.some((v) => !Number.isFinite(v))) return null;
  return { x: n[0], y: n[1], w: n[2], h: n[3] };
}

function setPaperStatus(msg) {
  if (paperStatus) paperStatus.textContent = msg;
}

// Opened off the Go-live click so the permission prompt has a gesture.
// A missing camera never blocks live mode; lookAtPaper just reports it.
function openPaperCamera() {
  if (!navigator.mediaDevices?.getUserMedia) {
    setPaperStatus("Paper camera: not supported in this browser.");
    return;
  }
  setPaperStatus("Paper camera: connecting…");
  paperCamera
    .open()
    .then((label) => {
      setPaperStatus(`Paper camera: ${label}`);
      if (paperParams.get("paperCalibrate") === "1") startPaperCalibration();
    })
    .catch((err) => setPaperStatus(`Paper camera: off (${err?.message ?? err})`));
}

// Corner picking for the mirror clip: show the raw frame big, take four
// clicks (the page's top-left, top-right, bottom-right, bottom-left as
// the student reads it), then apply them and put them in the URL.
const CORNER_NAMES = ["top-left", "top-right", "bottom-right", "bottom-left"];

function startPaperCalibration() {
  const raw = paperCamera.rawFrame();
  if (!raw || !paperPreview) {
    setPaperStatus("Paper camera: no frame yet to calibrate.");
    return;
  }
  const picked = [];
  paperPreview.src = raw;
  paperPreview.classList.add("calibrating");
  setPaperStatus(`Click the page's ${CORNER_NAMES[0]} corner.`);
  const onClick = (e) => {
    const r = paperPreview.getBoundingClientRect();
    picked.push({ x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height });
    if (picked.length < 4) {
      setPaperStatus(`Click the page's ${CORNER_NAMES[picked.length]} corner.`);
      return;
    }
    paperPreview.removeEventListener("click", onClick);
    paperPreview.classList.remove("calibrating");
    paperCamera.corners = picked;
    const url = new URL(location.href);
    url.searchParams.set("paperCorners", formatCorners(picked));
    url.searchParams.delete("paperCalibrate");
    history.replaceState(null, "", url);
    paperCamera.snap();
    setPaperStatus("Paper camera: corners saved in the page URL. Bookmark it.");
  };
  paperPreview.addEventListener("click", onClick);
}

function paragraphTexts() {
  return paragraphs.map((p) => paragraphTextOf(p));
}

function setLiveStatus(msg) {
  if (liveStatus) liveStatus.textContent = msg;
}

function pushTranscriptLine(who, text) {
  if (!liveTranscript || !text) return;
  // Coalesce into the most recent line if it's the same speaker — the
  // Live API delivers transcripts in fragments and we don't want a new
  // line per fragment.
  const last = liveTranscript.lastElementChild;
  if (last && last.dataset.who === who) {
    const what = last.querySelector(".what");
    if (what) {
      what.textContent = (what.textContent || "") + text;
      liveTranscript.scrollTop = liveTranscript.scrollHeight;
      return;
    }
  }
  const li = document.createElement("li");
  li.dataset.who = who;
  const whoSpan = document.createElement("span");
  whoSpan.className = `who-${who}`;
  whoSpan.textContent = who === "model" ? "Model" : who === "user" ? "You" : "Tool";
  const whatSpan = document.createElement("span");
  whatSpan.className = "what";
  whatSpan.textContent = text;
  li.appendChild(whoSpan);
  li.appendChild(whatSpan);
  liveTranscript.appendChild(li);
  liveTranscript.scrollTop = liveTranscript.scrollHeight;
}

// Dispatch a single function call returned by Gemini. Returns the
// response payload the browser should send back via `tool_response`.
async function dispatchLiveToolCall(call) {
  if (!LIVE_TOOL_NAMES.has(call.name)) {
    return {
      id: call.id,
      name: call.name,
      response: { ok: false, error: `unknown tool: ${call.name}` },
    };
  }
  if (call.name === "highlightBullet") {
    const raw = Number(call.args?.index);
    const idx0 = Number.isFinite(raw) ? Math.floor(raw) - 1 : -1;
    // Defer the highlight to the playhead so the glow lands on the bullet as
    // the model speaks it, not when the (buffered-ahead) tool frame arrives.
    runAtPlayhead(() => {
      if (activeBulletIdx >= 0 && bulletLis[activeBulletIdx]) {
        bulletLis[activeBulletIdx].removeAttribute("data-active");
      }
      if (idx0 >= 0 && idx0 < bulletLis.length) {
        bulletLis[idx0].setAttribute("data-active", "true");
        activeBulletIdx = idx0;
      } else {
        activeBulletIdx = -1;
      }
    });
    pushTranscriptLine(
      "tool",
      idx0 >= 0 ? `highlightBullet → ${idx0 + 1}` : "highlightBullet → cleared",
    );
    return { id: call.id, name: call.name, response: { ok: true } };
  }

  if (call.name === PAPER_TOOL_NAME) {
    latency.photo();
    // Photo goes up as a realtime video frame first so it is in context
    // by the time the model reads the tool response.
    const snap = paperCamera.snap();
    if (snap) wsSend({ type: "paper_frame", data: snap.base64, mimeType: "image/jpeg" });
    pushTranscriptLine(
      "tool",
      snap ? `lookAtPaper → ${snap.width}×${snap.height}` : "lookAtPaper → no camera",
    );
    return geminiPaperToolResponse(call, snap);
  }

  if (call.name === "searchSources") {
    const query = String(call.args?.query || "").trim();
    if (!query) {
      return {
        id: call.id,
        name: call.name,
        response: { ok: false, error: "empty query" },
      };
    }
    pushTranscriptLine("tool", `searchSources("${query}")`);
    try {
      const sources = (currentLessonSourceIds || []).join(",");
      const url = `/api/research?q=${encodeURIComponent(query)}${sources ? `&sources=${encodeURIComponent(sources)}` : ""}`;
      const resp = await fetch(url);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const payload = await resp.json();
      const excerpts = flattenResearchPayload(payload);
      return searchToolResponse(call, excerpts);
    } catch (err) {
      return {
        id: call.id,
        name: call.name,
        response: { ok: false, error: String(err?.message ?? err) },
      };
    }
  }

  // Navigation tools — pure resolution + UI side-effect. Resolve against
  // liveNavIndex (the model's logical position), not the displayed
  // currentIndex, since the on-screen swap is deferred and a follow-up call
  // could otherwise resolve from a stale base. The visual swap waits for the
  // queued audio to drain so the deck stays in sync with the narration.
  const result = resolveNavigationCall(call, liveNavIndex, paragraphTexts());
  if (result.ok) {
    liveNavIndex = result.newIndex;
    pushTranscriptLine(
      "tool",
      `${call.name} → slide ${result.indexOneBased}/${result.total}`,
    );
    runAtPlayhead(() => {
      currentIndex = result.newIndex;
      renderParagraphCard(paragraphs[currentIndex]);
      updateVisualForIndex(currentIndex);
      render();
    });
  } else {
    pushTranscriptLine("tool", `${call.name} → ${result.error}`);
  }
  return navigationToolResponse(call, result);
}

// Stop any in-flight live-mode playback (e.g. on user interruption or
// when exiting live mode).
function stopLivePlayback() {
  liveAudioGeneration += 1;
  activeTurnGeneration = liveAudioGeneration; // tags any future chunks as stale
  resetPlayback();
}

function handleLiveServerMessage(msg) {
  switch (msg.type) {
    case "live_open":
      setLiveStatus(
        `Live on ${providerLabel(msg.provider)}. Say hi, or ask the model anything about the lesson.`,
      );
      logEvent(`live mode: session open (${providerLabel(msg.provider)})`);
      // Bump generation + tag it so subsequent audio chunks are accepted.
      liveAudioGeneration += 1;
      activeTurnGeneration = liveAudioGeneration;
      latency.reset();
      // Drain any queued wsSends from before the session opened.
      wsReady = true;
      while (wsQueue.length) ws.send(JSON.stringify(wsQueue.shift()));
      // Open the mic now that the server is ready to accept audio.
      openMic().catch((err) => {
        setLiveStatus(`Mic error: ${err?.message ?? err}`);
      });
      break;
    case "live_close":
      logEvent(`live mode: session closed (${msg.reason ?? "?"})`);
      setLiveStatus(`Disconnected${msg.reason ? ` — ${msg.reason}` : ""}.`);
      // Don't auto-exit live mode here — the user might want to read the
      // transcript. Stop-live click handles the full teardown.
      break;
    case "error":
      logEvent(`live mode error: ${msg.message}`);
      setLiveStatus(`Error: ${msg.message}`);
      break;
    case "gemini": {
      const payload = msg.payload;
      // User-interruption signal: stop in-flight audio so it doesn't
      // bleed over the user's voice.
      if (payload?.serverContent?.interrupted) {
        stopLivePlayback();
        latency.turnEnd();
      }
      if (payload?.serverContent?.interrupted || payload?.serverContent?.turnComplete) {
        thinking.turnEnded();
      }
      // Audio chunks → schedule for playback.
      const parts = payload?.serverContent?.modelTurn?.parts || [];
      for (const p of parts) {
        if (p.inlineData?.data) {
          // In live mode the generation bookkeeping isn't used for state-
          // machine transitions — it's just used by stopLivePlayback to
          // invalidate any half-played chunks on user interruption.
          latency.modelAudio("live");
          schedulePcmChunk(p.inlineData.data, liveAudioGeneration, () => {});
        }
      }
      if (payload?.serverContent?.turnComplete) latency.turnEnd();
      // Output transcript (what the model is saying).
      const modelTranscript = payload?.serverContent?.outputTranscription?.text;
      if (typeof modelTranscript === "string") {
        pushTranscriptLine("model", modelTranscript);
      }
      // Input transcript (what the user just said).
      const userTranscript = payload?.serverContent?.inputTranscription?.text;
      if (typeof userTranscript === "string") {
        pushTranscriptLine("user", userTranscript);
      }
      // Tool calls — dispatch each, then send the response back.
      const calls = extractToolCalls(payload);
      for (const call of calls) {
        thinking.toolStarted();
        dispatchLiveToolCall(call)
          .then((response) => {
            wsSend({ type: "tool_response", ...response });
          })
          .finally(() => thinking.toolFinished());
      }
      break;
    }
  }
}

async function enterLiveMode() {
  if (isLiveModeActive || isDebateModeActive) return;
  if (!currentLessonId) {
    setBuildStatus("Build or load a lesson before going live.", "error");
    return;
  }
  isLiveModeActive = true;
  // Seed the model's logical slide position from what's on screen. startIndex
  // sent in live_init is clamped the same way, so the two stay aligned.
  liveNavIndex = currentIndex;
  // Cancel any pending half-duplex auto-advance right away — if one was
  // armed from a prior IDLE moment it must not fire during live mode.
  clearAutoAdvance();
  if (livePanel) livePanel.hidden = false;
  if (liveTranscript) liveTranscript.innerHTML = "";
  setLiveStatus(`Connecting to ${providerLabel()}…`);
  logEvent(`live mode: entering (${providerLabel()})`);

  // Tear down the half-duplex WS — we need a fresh session with the live
  // config.
  try {
    if (ws) {
      ws.onmessage = null;
      ws.onclose = null;
      ws.onerror = null;
      ws.close();
    }
  } catch {}
  wsReady = false;
  wsQueue.length = 0;

  // Resume audioCtx synchronously off the user gesture (this function is
  // invoked from the button click handler).
  await getAudioCtx().resume();
  openPaperCamera();

  // Open the live-mode WS. handleServerMessage routes by isLiveModeActive.
  ws = new WebSocket(liveWsUrl("live"));
  ws.binaryType = "arraybuffer";
  ws.onopen = () => {
    logEvent("live ws open");
    // Send the live_init handshake immediately. The server uses lessonId
    // to look up the in-memory lesson and build the system instruction.
    ws.send(
      JSON.stringify({
        type: "live_init",
        lessonId: currentLessonId,
        startIndex: Math.max(0, currentIndex),
      }),
    );
  };
  ws.onmessage = (ev) => handleLiveServerMessage(JSON.parse(ev.data));
  ws.onerror = () => logEvent("live ws error");
  ws.onclose = () => {
    wsReady = false;
    logEvent("live ws closed");
    // Keep a server error (e.g. missing API key) visible instead of
    // replacing it with a bare "Disconnected."
    if (isLiveModeActive && !liveStatus?.textContent?.startsWith("Error")) {
      setLiveStatus("Disconnected.");
    }
  };

  render();
}

async function exitLiveMode() {
  if (!isLiveModeActive) return;
  isLiveModeActive = false;
  logEvent("live mode: exiting");
  setLiveStatus("Stopping…");

  // Close mic and paper camera, cut any in-flight audio.
  closeMic();
  paperCamera.close();
  stopLivePlayback();
  thinking.reset();

  // Close the live WS. The onclose handler logs but doesn't re-enter.
  try {
    if (ws) {
      ws.onmessage = null;
      ws.onclose = null;
      ws.onerror = null;
      ws.close();
    }
  } catch {}
  wsReady = false;
  wsQueue.length = 0;

  if (livePanel) livePanel.hidden = true;

  // Reopen the half-duplex WS so the regular reader works.
  openWebSocket();
  render();
}

if (goLiveBtn) {
  goLiveBtn.addEventListener("click", () => {
    enterLiveMode();
  });
}
if (stopLiveBtn) {
  stopLiveBtn.addEventListener("click", () => {
    exitLiveMode();
  });
}

// ---------- Debate mode (interactive widgets generated per-question) ----------
//
// Same audio plumbing as live mode (openMic / schedulePcmChunk / echo-gate),
// but the lesson card is hidden and the model drives the UI by calling
// presentInteractiveQuestion. The server intercepts that tool call,
// codegens an SVG widget JS module, and ships it to us in a `debate_widget`
// message. We instantiate it, wire its `opts.onAnswer` callback, and on
// submission send a `debate_response` upstream so the model can react.

let isDebateModeActive = false;
let debateAudioGeneration = 0;
let debateWidgetCleanup = null;
let debateCurrentCallId = null;
let debateCurrentQuestion = "";

function setDebateStatus(msg) {
  if (debateStatus) debateStatus.textContent = msg;
}

function pushDebateTranscript(who, text) {
  if (!debateTranscript || !text) return;
  const last = debateTranscript.lastElementChild;
  if (last && last.dataset.who === who) {
    const what = last.querySelector(".what");
    if (what) {
      what.textContent = (what.textContent || "") + text;
      debateTranscript.scrollTop = debateTranscript.scrollHeight;
      return;
    }
  }
  const li = document.createElement("li");
  li.dataset.who = who;
  const whoSpan = document.createElement("span");
  whoSpan.className = `who-${who}`;
  whoSpan.textContent = who === "model" ? "Tutor" : who === "user" ? "You" : "System";
  const whatSpan = document.createElement("span");
  whatSpan.className = "what";
  whatSpan.textContent = ` ${text}`;
  li.appendChild(whoSpan);
  li.appendChild(whatSpan);
  debateTranscript.appendChild(li);
  debateTranscript.scrollTop = debateTranscript.scrollHeight;
}

function clearDebateWidget() {
  if (typeof debateWidgetCleanup === "function") {
    try { debateWidgetCleanup(); } catch { /* swallow — widget may have torn itself down */ }
  }
  debateWidgetCleanup = null;
  if (debateWidgetEl) debateWidgetEl.innerHTML = "";
  if (debateQuestionEl) debateQuestionEl.textContent = "";
  debateCurrentCallId = null;
  debateCurrentQuestion = "";
}

function renderDebateWidget(widgetKind, questionText, params, callId) {
  clearDebateWidget();
  debateCurrentCallId = callId || null;
  debateCurrentQuestion = questionText || "";
  if (debateQuestionEl) debateQuestionEl.textContent = "";

  const widgetFn = DEBATE_WIDGETS[widgetKind];
  if (typeof widgetFn !== "function") {
    pushDebateTranscript("tool", `unknown widget kind: ${widgetKind}`);
    return { ok: false, error: `unknown widget_kind: ${widgetKind}` };
  }

  let submitted = false;
  try {
    const cleanup = widgetFn(debateWidgetEl, {
      params: params || {},
      questionText: questionText || "",
      onAnswer: (payload) => {
        if (submitted) return;
        submitted = true;
        pushDebateTranscript("user", `submitted: ${JSON.stringify(payload)}`);
        wsSend({
          type: "debate_response",
          payload,
          question_text: debateCurrentQuestion,
          call_id: debateCurrentCallId,
        });
        thinking.expectReply();
      },
    });
    debateWidgetCleanup = typeof cleanup === "function" ? cleanup : null;
    return { ok: true };
  } catch (err) {
    pushDebateTranscript("tool", `widget error: ${err?.message ?? err}`);
    logEvent(`debate widget error: ${err?.message ?? err}`);
    return { ok: false, error: String(err?.message ?? err) };
  }
}

function dispatchDebateToolCall(call) {
  if (call.name === "presentInteractiveQuestion") {
    const args = call.args || {};
    const result = renderDebateWidget(
      args.widget_kind,
      args.question_text,
      args.params,
      call.id,
    );
    return Promise.resolve({
      id: call.id,
      name: call.name,
      response: result.ok
        ? { ok: true, status: "Widget rendered. Waiting for the learner to submit." }
        : { ok: false, error: result.error },
    });
  }
  return dispatchLiveToolCall(call);
}

function handleDebateServerMessage(msg) {
  switch (msg.type) {
    case "live_open":
      setDebateStatus(
        `Live on ${providerLabel(msg.provider)}. The tutor will pose interactive questions; answer through each widget.`,
      );
      logEvent(`debate mode: session open (${providerLabel(msg.provider)})`);
      debateAudioGeneration += 1;
      latency.reset();
      activeTurnGeneration = debateAudioGeneration;
      wsReady = true;
      while (wsQueue.length) ws.send(JSON.stringify(wsQueue.shift()));
      openMic().catch((err) => {
        setDebateStatus(`Mic error: ${err?.message ?? err}`);
      });
      break;
    case "live_close":
      logEvent(`debate mode: session closed (${msg.reason ?? "?"})`);
      setDebateStatus(`Disconnected${msg.reason ? ` — ${msg.reason}` : ""}.`);
      break;
    case "error":
      logEvent(`debate mode error: ${msg.message}`);
      setDebateStatus(`Error: ${msg.message}`);
      pushDebateTranscript("tool", `error: ${msg.message}`);
      break;
    case "gemini": {
      const payload = msg.payload;
      if (payload?.serverContent?.interrupted) {
        stopLivePlayback();
        latency.turnEnd();
      }
      if (payload?.serverContent?.interrupted || payload?.serverContent?.turnComplete) {
        thinking.turnEnded();
      }
      const parts = payload?.serverContent?.modelTurn?.parts || [];
      for (const p of parts) {
        if (p.inlineData?.data) {
          latency.modelAudio("debate");
          schedulePcmChunk(p.inlineData.data, debateAudioGeneration, () => {});
        }
      }
      if (payload?.serverContent?.turnComplete) latency.turnEnd();
      const modelTranscript = payload?.serverContent?.outputTranscription?.text;
      if (typeof modelTranscript === "string") {
        pushDebateTranscript("model", modelTranscript);
      }
      const userTranscript = payload?.serverContent?.inputTranscription?.text;
      if (typeof userTranscript === "string") {
        pushDebateTranscript("user", userTranscript);
      }
      // presentInteractiveQuestion → render pre-baked widget; everything
      // else (e.g. searchSources) → the live-mode dispatcher.
      const calls = extractToolCalls(payload);
      for (const call of calls) {
        thinking.toolStarted();
        dispatchDebateToolCall(call)
          .then((response) => {
            wsSend({ type: "tool_response", ...response });
          })
          .finally(() => thinking.toolFinished());
      }
      break;
    }
  }
}

async function enterDebateMode() {
  if (isDebateModeActive || isLiveModeActive) return;
  if (!currentLessonId) {
    setBuildStatus("Build or load a lesson before starting debate mode.", "error");
    return;
  }
  isDebateModeActive = true;
  clearAutoAdvance();
  if (debatePanel) debatePanel.hidden = false;
  if (paragraphLayoutEl) paragraphLayoutEl.classList.add("debate-hidden");
  if (controlsEl) controlsEl.classList.add("debate-hidden");
  if (debateTranscript) debateTranscript.innerHTML = "";
  clearDebateWidget();
  setDebateStatus(`Connecting to ${providerLabel()}…`);
  logEvent(`debate mode: entering (${providerLabel()})`);

  try {
    if (ws) {
      ws.onmessage = null;
      ws.onclose = null;
      ws.onerror = null;
      ws.close();
    }
  } catch {}
  wsReady = false;
  wsQueue.length = 0;

  await getAudioCtx().resume();

  ws = new WebSocket(liveWsUrl("debate"));
  ws.binaryType = "arraybuffer";
  ws.onopen = () => {
    logEvent("debate ws open");
    ws.send(
      JSON.stringify({
        type: "live_init",
        lessonId: currentLessonId,
        startIndex: 0,
      }),
    );
  };
  ws.onmessage = (ev) => handleDebateServerMessage(JSON.parse(ev.data));
  ws.onerror = () => logEvent("debate ws error");
  ws.onclose = () => {
    wsReady = false;
    logEvent("debate ws closed");
    if (isDebateModeActive && !debateStatus?.textContent?.startsWith("Error")) {
      setDebateStatus("Disconnected.");
    }
  };

  render();
}

async function exitDebateMode() {
  if (!isDebateModeActive) return;
  isDebateModeActive = false;
  logEvent("debate mode: exiting");
  setDebateStatus("Stopping…");

  closeMic();
  stopLivePlayback();
  thinking.reset();
  clearDebateWidget();

  try {
    if (ws) {
      ws.onmessage = null;
      ws.onclose = null;
      ws.onerror = null;
      ws.close();
    }
  } catch {}
  wsReady = false;
  wsQueue.length = 0;

  if (debatePanel) debatePanel.hidden = true;
  if (paragraphLayoutEl) paragraphLayoutEl.classList.remove("debate-hidden");
  if (controlsEl) controlsEl.classList.remove("debate-hidden");

  openWebSocket();
  render();
}

if (debateBtn) {
  debateBtn.addEventListener("click", () => {
    enterDebateMode();
  });
}
if (stopDebateBtn) {
  stopDebateBtn.addEventListener("click", () => {
    exitDebateMode();
  });
}

// ---------- Boot ----------
loadParagraphs().then(() => {
  openWebSocket();
  render();
  // Hydrate the saved-lessons panel asynchronously — failure here is
  // non-fatal; we render an empty/error state and move on.
  refreshSavedLessonsList();
});
