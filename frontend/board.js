// frontend/board.js
//
// Blackboard homework tutor (index.html). One button starts a live voice
// session (/ws?mode=tutor on Gemini Live or OpenAI Realtime); the tutor
// talks, looks at the student's paper through the overhead camera
// (lookAtPaper) and draws on the blackboard (showOnBoard / drawDiagram /
// showManipulative / clearBoard).
// When the student is really stuck it can ask for a Manim animation
// (explainWithAnimation): the server draws it in the background and the
// board plays it when it is ready.
// The top bar has the tutor's voice and the Avatar menu (pick the tutor's
// character or hide it; the avatar sits bottom-left).
// Everything else (transcript, event log, camera, voice model) lives in
// the debug panel.

import { createEchoGuard, createSilenceGate } from "/silence-gate.js";
import { base64ToUint8, createMic, createSpeaker } from "/audio-io.js";
import { createLiveAvatar } from "/avatar-live.js";
import { createThinkingTracker } from "/thinking.js";
import { createLatencyPanel } from "/latency-panel.js";
import {
  PAPER_TOOL_NAME,
  PaperCamera,
  dataUrlToBase64,
  geminiPaperToolResponse,
  listPaperCameras,
} from "/paper-capture.js";
import { extractToolCalls } from "/tool-calls.js";
import {
  animationBoard,
  boardToReturnTo,
  courseOfUnit,
  normalizeBoardArgs,
  practiceBoard,
  practicePick,
  rememberCourse,
  renderBoard,
  withRecentCourses,
  renderSpokenText,
} from "/board-render.js";
import { chalkSettings, chalkWrite } from "/chalk-write.js";
import { buildManipulative } from "/manipulatives.js";
import { buildDiagram } from "/diagram.js";
import { WATCH_DEFAULTS, createRecentFrames, createResponseWatcher } from "/paper-watch.js";
import { FOCUS_DEFAULTS, createFocusWatch } from "/focus-watch.js";
import { CHARACTERS, DEFAULT_CHARACTER, DOCK_LABELS, avatarSvg, characterVoice, createAvatar, dockState, menuPick } from "/avatar.js";
import { EVENT_LINES, createFeedback, dataUrlBase64 } from "/feedback.js";
import { LEARNER_KEY, chipName, learnerInitial, learnerMenuItems, learnerQuery, pickLearner, recentCoursesKey } from "/learner-menu.js";

const $ = (id) => document.getElementById(id);
const startBtn = $("start-btn");
const debugBtn = $("debug-btn");
const moreBtn = $("more-btn");
const moreMenu = $("more-menu");
const debugPanel = $("debug-panel");
const statusDot = $("status-dot");
const statusText = $("status-text");
const providerSelect = $("provider-select");
const paperStatus = $("paper-status");
const paperPreview = $("paper-preview");
const paperCameraSelect = $("paper-camera-select");
const rotateToggle = $("rotate-toggle");
const straightenToggle = $("straighten-toggle");
const pageDetectStatus = $("page-detect-status");
const pageTurnAuto = $("page-turn-auto");
const transcriptEl = $("transcript");
const eventLogEl = $("event-log");
const thinkingBrain = $("thinking-brain");
const thinkingText = $("thinking-text");
const captureStatus = $("capture-status");
const captureDownload = $("capture-download");
const animBadge = $("anim-badge");
const tutorialBtn = $("tutorial-btn");
// The current problem's exact-fit clip is ready (animation_prebuild
// "ready"); the Tutorial button plays it. Hidden while one is drawing.
let tutorialReady = false;
function updateTutorialBtn() {
  if (tutorialBtn) tutorialBtn.hidden = !(tutorialReady && live && animBadge.hidden && backBtn.hidden);
}
// After a clip finishes, a quiet "Back to the problem" pill (same spot)
// puts the board the student had before it back: problem, steps and
// highlights, since a board is one whole picture (showBoard).
const backBtn = $("anim-back-btn");
let returnBoard = null;
function setBackBtn(show) {
  backBtn.hidden = !show;
  updateTutorialBtn();
}
backBtn.addEventListener("click", () => {
  const board = returnBoard;
  const concept = lastBoard?.kind === "video" ? lastBoard.caption : "";
  if (!board) return setBackBtn(false);
  showBoard(board);
  logEvent("student went back to the problem");
  pushTranscript("tool", "back to the problem");
  if (live) wsSend({ type: "animation_back", concept });
});
tutorialBtn?.addEventListener("click", () => {
  logEvent("student tapped Tutorial");
  wsSend({ type: "tutorial_request" });
});
let boardContent = $("board-content");

const params = new URLSearchParams(location.search);

// ---------- Debug panel ----------

function setDebug(on) {
  debugPanel.hidden = !on;
  debugBtn.setAttribute("aria-pressed", String(on));
  try {
    localStorage.setItem("mytutor.debug", on ? "1" : "0");
  } catch {}
}

let debugInitial = params.get("debug") === "1";
try {
  debugInitial ||= localStorage.getItem("mytutor.debug") === "1";
} catch {}
setDebug(debugInitial);
debugBtn.addEventListener("click", () => {
  setDebug(debugPanel.hidden);
  setMoreMenu(false);
});

// "More" menu (the ⋯ button): the tutor's voice, Debug, parent reports.
function setMoreMenu(open) {
  moreMenu.hidden = !open;
  moreBtn.setAttribute("aria-expanded", String(open));
}
moreBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  setMoreMenu(moreMenu.hidden);
});
moreMenu.addEventListener("click", (e) => e.stopPropagation());
document.addEventListener("click", () => {
  if (!moreMenu.hidden) setMoreMenu(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !moreMenu.hidden) {
    setMoreMenu(false);
    moreBtn.focus();
  }
});

function logEvent(msg) {
  const li = document.createElement("li");
  li.textContent = `${new Date().toLocaleTimeString()} ${msg}`;
  eventLogEl.prepend(li);
  while (eventLogEl.children.length > 200) eventLogEl.lastChild.remove();
}

const latency = createLatencyPanel({ logEvent, getProvider: () => provider });

// Streaming transcripts arrive a few words at a time; grow the current
// line until the speaker changes.
function pushTranscript(who, text) {
  if (!text) return;
  const last = transcriptEl.lastElementChild;
  if (who !== "tool" && last && last.dataset.who === who) {
    last.dataset.raw = (last.dataset.raw ?? last.textContent) + text;
    renderSpokenText(last, last.dataset.raw, { katex: window.katex });
  } else {
    const li = document.createElement("li");
    li.dataset.who = who;
    if (who === "tool") li.textContent = text;
    else {
      li.dataset.raw = text;
      renderSpokenText(li, text, { katex: window.katex });
    }
    transcriptEl.appendChild(li);
  }
  transcriptEl.scrollTop = transcriptEl.scrollHeight;
}

function setStatus(text, kind = "") {
  statusText.textContent = text;
  statusDot.title = text;
  statusDot.classList.toggle("is-live", kind === "live");
  statusDot.classList.toggle("is-error", kind === "error");
}

// ---------- Voice model ----------

// The Debug panel's menu also offers the previous Gemini Live model
// ("gemini-previous"): same provider and voices, older model, sent as
// ?liveModel=previous at Start (agent.pick_live_model).
const PROVIDER_LABELS = { gemini: "Gemini Live", openai: "OpenAI Realtime" };
const VOICE_MODELS = { gemini: "gemini", "gemini-previous": "gemini", openai: "openai" };
let voiceModel = params.get("provider") || "gemini";
try {
  voiceModel = localStorage.getItem("mytutor.provider") || voiceModel;
} catch {}
if (!VOICE_MODELS[voiceModel]) voiceModel = "gemini";
let provider = VOICE_MODELS[voiceModel];
const liveModelQuery = () => (voiceModel === "gemini-previous" ? "&liveModel=previous" : "");
providerSelect.value = voiceModel;
providerSelect.addEventListener("change", () => {
  voiceModel = providerSelect.value;
  provider = VOICE_MODELS[voiceModel] || "gemini";
  try {
    localStorage.setItem("mytutor.provider", voiceModel);
  } catch {}
  fillVoices();
});

// ---------- Voice (top bar) ----------
// The voices of the active voice model come from /healthz (voices.py).
// The pick is remembered per model on this device and sent at Start;
// ?voice= overrides it for one visit. With no pick, the avatar's own voice
// is used (each character has one per model, avatar-characters.js), so
// changing the avatar changes the voice until the student picks one.

const voiceSelect = $("voice-select");
const voiceRow = $("voice-row");
const voiceKey = () => `mytutor.voice.${provider}`;
let voiceCatalog = null;

function savedVoice() {
  if (params.get("voice")) return params.get("voice");
  try {
    return localStorage.getItem(voiceKey()) || "";
  } catch {
    return "";
  }
}

// The current avatar's voice for this model, if the catalog knows it.
function avatarVoice() {
  const want = characterVoice(avatar.character, provider).toLowerCase();
  return voiceCatalog?.[provider]?.voices?.find((v) => v.id.toLowerCase() === want)?.id || "";
}

// What Start sends: the student's pick, else the avatar's voice.
function chosenVoice() {
  return (voiceSelect.hidden ? savedVoice() : voiceSelect.value) || avatarVoice() || characterVoice(avatar.character, provider);
}

function fillVoices() {
  const entry = voiceCatalog?.[provider];
  if (!entry?.voices?.length) {
    voiceSelect.hidden = true;
    voiceRow.hidden = true;
    return;
  }
  const own = avatarVoice();
  const def = own || entry.default;
  const label = own ? `Voice: ${own} (${avatar.character.name}'s)` : def ? `Voice: ${def}` : "Voice: default";
  const opts = [new Option(label, "")];
  for (const v of entry.voices) {
    if (v.id === def) continue;
    opts.push(new Option(`${v.id} · ${v.note}`, v.id));
  }
  voiceSelect.replaceChildren(...opts);
  const want = savedVoice().toLowerCase();
  const match = entry.voices.find((v) => v.id.toLowerCase() === want && v.id !== def);
  voiceSelect.value = match ? match.id : "";
  voiceSelect.hidden = false;
  voiceRow.hidden = false;
}

voiceSelect.addEventListener("change", () => {
  try {
    if (voiceSelect.value) localStorage.setItem(voiceKey(), voiceSelect.value);
    else localStorage.removeItem(voiceKey());
  } catch {}
});

// Debug panel: which tutor tools this server can offer, and why any are off.
const toolsStatus = $("tools-status");
function showTools(tools) {
  toolsStatus.replaceChildren(
    ...tools.map((t) => {
      const li = document.createElement("li");
      li.className = t.ready ? "is-ready" : "is-off";
      li.textContent = `${t.ready ? "✓" : "✗"} ${t.name}${t.note ? ` (${t.note})` : ""}`;
      return li;
    }),
  );
}

fetch("/healthz")
  .then((r) => (r.ok ? r.json() : null))
  .then((h) => {
    if (!h) return;
    if (Array.isArray(h.tools)) {
      showTools(h.tools);
      const off = h.tools.filter((t) => !t.ready).map((t) => `${t.name} (${t.note})`);
      logEvent(`tools: ${h.tools.filter((t) => t.ready).length} ready${off.length ? `; off: ${off.join(", ")}` : ""}`);
    }
    if (h.voices) {
      voiceCatalog = h.voices;
      fillVoices();
    }
    // Name the Gemini models, and drop the previous-model choice when the
    // server has none (GEMINI_LIVE_PREVIOUS_MODEL empty).
    const geminiNow = providerSelect.querySelector('option[value="gemini"]');
    const geminiPrev = providerSelect.querySelector('option[value="gemini-previous"]');
    if (geminiNow && h.model) geminiNow.textContent = `Gemini Live (${h.model})`;
    if (geminiPrev && h.previousModel) geminiPrev.textContent = `Gemini Live (${h.previousModel}, previous)`;
    else if (geminiPrev && "previousModel" in h) {
      geminiPrev.remove();
      if (voiceModel === "gemini-previous") {
        voiceModel = "gemini";
        providerSelect.value = "gemini";
      }
    }
    const missing = { gemini: !h.hasKey, openai: !h.hasOpenAIKey };
    for (const opt of providerSelect.options) {
      if (missing[VOICE_MODELS[opt.value]]) opt.textContent += " (no API key)";
    }
  })
  .catch(() => {});

// ---------- Thinking brain ----------

const THINKING_LABELS = { tool: "Working on it", looking: "Looking at your page" };
// lookAtPaper is out: the tutor said "let me take a look" and is now
// waiting for the page to be read (a few seconds of quiet). Cleared when
// it talks again.
let lookingAtPage = false;
const thinking = createThinkingTracker({
  onChange: (on, reason) => {
    thinkingBrain.hidden = !on;
    if (on) thinkingText.textContent = THINKING_LABELS[lookingAtPage ? "looking" : reason] ?? "Thinking";
    document.dispatchEvent(
      new CustomEvent("tutor:thinking", { detail: { thinking: on, reason } }),
    );
  },
});

// ---------- Blackboard ----------

let lastBoard = null; // for feedback (feedback.js)
// Chalk writing (chalk-write.js): on unless ?chalk=0, localStorage
// "mytutor.chalk" = "0", or reduced motion; ?chalkMs= caps its length.
const chalk = chalkSettings(location.search, localStorage, {
  reducedMotion: matchMedia("(prefers-reduced-motion: reduce)").matches,
});
let chalkRun = null;
function showBoard(board) {
  chalkRun?.finish();
  chalkRun = null;
  returnBoard = boardToReturnTo(returnBoard, lastBoard, board);
  lastBoard = board ?? null;
  boardContent = renderBoard(boardContent, board, { katex: window.katex });
  if (board?.idle) boardContent.firstElementChild?.classList.add("board-idle");
  else if (board) chalkRun = chalkWrite(boardContent, chalk);
  setBackBtn(false);
  const video = board?.kind === "video" && returnBoard ? boardContent.querySelector("video") : null;
  if (video) {
    const offer = () => {
      if (lastBoard === board) setBackBtn(true);
    };
    video.addEventListener("ended", offer);
    video.addEventListener("error", offer);
  }
}

function idleBoard(text) {
  showBoard({ kind: "text", content: text, idle: true });
}

// ---------- Audio out and mic in (audio-io.js) ----------

const speaker = createSpeaker({
  onStart: () => {
    lookingAtPage = false;
    thinking.audioStarted();
  },
  onDrained: () => thinking.audioDrained(),
});
const gate = createSilenceGate();
const echo = createEchoGuard();
const mic = createMic({
  context: speaker.context,
  speakerLevel: speaker.level,
  gate,
  echo,
  onChunk: (data) => wsSend({ type: "audio_chunk", data }),
  onVoice: (now) => latency.voice(now),
  onStreamEnd: () => {
    wsSend({ type: "audio_stream_end" });
    thinking.expectReply();
  },
  log: logEvent,
});

// ---------- Paper camera ----------

const PAPER_CAM_KEY = "mytutor.paperCamera";
let savedPaperCam = "";
try {
  savedPaperCam = localStorage.getItem(PAPER_CAM_KEY) || "";
} catch {}

const paperCamera = new PaperCamera({
  deviceId: savedPaperCam || undefined,
  labelMatch: params.get("paperCam") || undefined,
  crop: parseCrop(params.get("paperCrop")),
  preview: paperPreview,
});

// Scanner-style straightening (page-detect.js): find the page in the
// photo, flatten it and turn it upright, for the tutor, the page reader
// and the "Your page" pane alike. On by default; ?paperStraighten=0 or
// the Debug switch turns it off. A turn from the pane's button is
// remembered on this device until "Back to automatic".
const STRAIGHTEN_KEY = "mytutor.paperStraighten";
const PAGE_TURN_KEY = "mytutor.pageTurn";
try {
  straightenToggle.checked =
    params.get("paperStraighten") !== "0" && localStorage.getItem(STRAIGHTEN_KEY) !== "0";
} catch {}
paperCamera.straighten = straightenToggle.checked;
straightenToggle.addEventListener("change", () => {
  paperCamera.straighten = straightenToggle.checked;
  try {
    localStorage.setItem(STRAIGHTEN_KEY, straightenToggle.checked ? "1" : "0");
  } catch {}
  refreshPagePreview();
});

// Upside-down camera: remembered on this device; ?paperRotate=180 forces it.
const ROTATE_KEY = "mytutor.paperRotate";
try {
  rotateToggle.checked = params.get("paperRotate") === "180" || localStorage.getItem(ROTATE_KEY) === "180";
} catch {}
paperCamera.rotate180 = rotateToggle.checked;
rotateToggle.addEventListener("change", () => {
  paperCamera.rotate180 = rotateToggle.checked;
  try {
    localStorage.setItem(ROTATE_KEY, rotateToggle.checked ? "180" : "0");
  } catch {}
  refreshPagePreview();
});

try {
  const saved = localStorage.getItem(PAGE_TURN_KEY);
  if (saved !== null && saved !== "") paperCamera.lockTurn(Number(saved));
} catch {}

function setPageTurn(turn) {
  paperCamera.lockTurn(turn);
  try {
    if (turn == null) localStorage.removeItem(PAGE_TURN_KEY);
    else localStorage.setItem(PAGE_TURN_KEY, String(turn));
  } catch {}
  refreshPagePreview();
}

// Re-take the preview so a setting change shows at once. Nothing goes
// to the tutor: snap() only updates the preview images.
function refreshPagePreview() {
  if (paperCamera.isOpen) paperCamera.snap();
  showPageDetect();
}

function showPageDetect() {
  const info = paperCamera.lastPage;
  pageTurnAuto.hidden = !paperCamera.orienter.locked;
  if (!paperCamera.straighten) {
    pageDetectStatus.textContent = "straightening off";
    return;
  }
  if (!info) return;
  const turn = info.turn ? `turned ${info.turn}°` : "not turned";
  pageDetectStatus.textContent = `${info.found ? "found" : "not found"} (${info.reason}), ${turn}${info.locked ? " by hand" : ""}`;
}

// ---------- Your page (side pane) ----------
// Shows the student their page live, next to the board: a straightened,
// upright frame a couple of times a second (pageLive below), so their
// handwriting appears as they write. Nothing in the live view goes to
// the tutor; the tutor gets a photo when the student talks (paperWatch).
// With ?pageFps=0 the pane falls back to the last photo the tutor got.

const pagePane = $("page-pane");
const pageBtn = $("page-btn");
const pageImage = $("page-image");
const pageEmpty = $("page-empty");
const pageLiveDot = $("page-live");
const pagePausedNote = $("page-paused");
const PAGE_PANE_KEY = "mytutor.pagePane";

// Shows on the page when the tutor is checking it: "Reading your page..."
// from the moment a photo goes to the tutor until the page reader's
// transcription lands, then "Checked" for a few seconds. Without it the
// student couldn't tell whether the tutor had looked at a fix they just
// made (2026-12-03).
const pageCheck = (() => {
  const el = $("page-check");
  const body = pagePane.querySelector(".page-pane-body");
  let timer = null;
  function show(state, text, holdMs = 0) {
    clearTimeout(timer);
    el.className = `page-check is-${state}`;
    el.textContent = text;
    el.hidden = false;
    body.classList.toggle("is-checking", state === "reading");
    body.classList.toggle("is-checked", state === "checked");
    if (holdMs) timer = setTimeout(clear, holdMs);
  }
  function clear() {
    clearTimeout(timer);
    el.hidden = true;
    body.classList.remove("is-checking", "is-checked");
  }
  return {
    reading: () => show("reading", "Reading your page…", 40000),
    checked: () => show("checked", "✓ Checked your page", 4000),
    failed: () => show("failed", "Couldn't read the page", 5000),
    clear,
  };
})();

// The pane only takes room once there is a page to show (the camera's
// first frame); until then the board has the whole width. On a phone it is
// a snapshot in the board's corner; tapping it makes it big (and back).
let pagePaneWanted = true;
let pageShown = false;

function applyPagePane() {
  pagePane.hidden = !(pagePaneWanted && pageShown);
  if (pagePane.hidden) pagePane.classList.remove("is-big");
}

function setPagePane(on) {
  pagePaneWanted = on;
  applyPagePane();
  pageBtn.setAttribute("aria-pressed", String(on));
  try {
    localStorage.setItem(PAGE_PANE_KEY, on ? "1" : "0");
  } catch {}
}

let pagePaneInitial = true;
try {
  pagePaneInitial = localStorage.getItem(PAGE_PANE_KEY) !== "0";
} catch {}
if (params.has("page")) pagePaneInitial = params.get("page") !== "0";
setPagePane(pagePaneInitial);
pageBtn.addEventListener("click", () => setPagePane(!pagePaneWanted));
$("page-hide").addEventListener("click", (e) => {
  e.stopPropagation();
  setPagePane(false);
});
pagePane.addEventListener("click", (e) => {
  if (e.target.closest("button")) return;
  if (matchMedia("(max-width: 760px)").matches) pagePane.classList.toggle("is-big");
});

// Stopping the mic stops the camera too: nothing more is sent to the
// tutor and the pane keeps the last frame, greyed out and marked paused,
// until the mic is started again.
function setPagePaused(paused) {
  pagePane.classList.toggle("is-paused", paused);
  pageLiveDot.textContent = paused ? "paused" : "live";
  pagePausedNote.hidden = !paused || pageImage.hidden;
}

function showOnPane(src) {
  pageImage.src = src;
  pageImage.hidden = false;
  pageEmpty.hidden = true;
  pagePane.dataset.empty = "false";
  if (!pageShown) {
    pageShown = true;
    applyPagePane();
  }
}

paperPreview.addEventListener("load", () => {
  if (!pageLive.running) showOnPane(paperPreview.src);
  showPageDetect();
});

// How many page frames go to the tutor when the student starts talking:
// the newest photo plus up to N-1 older frames from the live view (see
// createRecentFrames). Debug menu, or ?pageFrames=N; remembered here.
const PAGE_FRAMES_KEY = "mytutor.pageFrames";
const pageFramesSelect = $("page-frames");
function clampFrames(n) {
  return Math.min(4, Math.max(1, Math.floor(Number(n)) || 1));
}
let pageFrames = 1;
try {
  pageFrames = clampFrames(localStorage.getItem(PAGE_FRAMES_KEY) ?? 1);
} catch {}
if (params.has("pageFrames")) pageFrames = clampFrames(params.get("pageFrames"));
pageFramesSelect.value = String(pageFrames);
pageFramesSelect.addEventListener("change", () => {
  pageFrames = clampFrames(pageFramesSelect.value);
  try {
    localStorage.setItem(PAGE_FRAMES_KEY, String(pageFrames));
  } catch {}
  pageLive.setFrames(pageFrames);
});

// Live page view: a few straightened frames a second (?pageFps, default
// 2, 0 = off) while the camera is on and the pane is open (or older
// frames are wanted). Backs off on a slow device so it never takes more
// than about a fifth of the time.
const PAGE_FPS = (() => {
  const raw = params.get("pageFps");
  const n = raw == null ? 2 : Number(raw);
  return Number.isFinite(n) ? Math.min(10, Math.max(0, n)) : 2;
})();
const LIVE_JPEG_QUALITY = 0.8;

const pageLive = (() => {
  const recent = createRecentFrames({ keep: pageFrames - 1 });
  let timer = null;
  let running = false;

  function tick() {
    const started = performance.now();
    try {
      if (!paperCamera.isOpen || document.hidden) return;
      const wantPane = pagePaneWanted;
      const wantRecent = recent.due(started);
      if (!wantPane && !wantRecent) return;
      const canvas = paperCamera.liveFrame();
      if (!canvas) return;
      const dataUrl = canvas.toDataURL("image/jpeg", LIVE_JPEG_QUALITY);
      if (wantPane) {
        showOnPane(dataUrl);
        if (!debugPanel.hidden) showPageDetect();
      }
      if (wantRecent) {
        recent.offer({ sig: paperCamera.signature(), now: started, make: () => dataUrlToBase64(dataUrl) });
      }
    } catch (err) {
      console.warn("live page view failed", err);
    } finally {
      if (running) {
        const took = performance.now() - started;
        timer = setTimeout(tick, Math.max(1000 / PAGE_FPS, took * 5));
      }
    }
  }

  return {
    get running() {
      return running;
    },
    start() {
      if (running || PAGE_FPS <= 0) return;
      running = true;
      recent.reset();
      tick();
    },
    stop() {
      running = false;
      clearTimeout(timer);
      timer = null;
    },
    setFrames(n) {
      recent.setKeep(n - 1);
    },
    // Older frames to send with a photo just taken (oldest first).
    olderFrames(since, latestSig) {
      return recent.take({ since, now: performance.now(), latestSig });
    },
  };
})();

// A quarter turn clockwise per tap, kept from then on (the camera stays
// put on its stand).
$("page-turn").addEventListener("click", () => {
  // Start from what the student sees: take a photo first if none yet.
  if (paperCamera.isOpen && !paperCamera.lastPage && paperCamera.straighten) paperCamera.snap();
  const now = paperCamera.straighten
    ? paperCamera.lastPage?.turn ?? paperCamera.orienter.turn
    : paperCamera.rotate180
      ? 180
      : 0;
  if (!paperCamera.straighten) {
    straightenToggle.checked = true;
    paperCamera.straighten = true;
  }
  setPageTurn((now + 90) % 360);
});
pageTurnAuto.addEventListener("click", () => setPageTurn(null));

// Debug panel camera picker. "Automatic" skips the laptop's own camera;
// a pick is remembered on this device.
async function refreshCameraPicker() {
  let cams = [];
  try {
    cams = await listPaperCameras();
  } catch {}
  const keep = paperCameraSelect.value || savedPaperCam;
  paperCameraSelect.length = 1;
  for (const cam of cams) paperCameraSelect.add(new Option(cam.label, cam.deviceId));
  paperCameraSelect.value = cams.some((c) => c.deviceId === keep) ? keep : "";
}
refreshCameraPicker();
navigator.mediaDevices?.addEventListener?.("devicechange", refreshCameraPicker);
paperCameraSelect.addEventListener("change", () => {
  savedPaperCam = paperCameraSelect.value;
  try {
    if (savedPaperCam) localStorage.setItem(PAPER_CAM_KEY, savedPaperCam);
    else localStorage.removeItem(PAPER_CAM_KEY);
  } catch {}
  paperCamera.setDevice(savedPaperCam);
  if (paperCamera.isOpen) {
    paperCamera.close();
    openPaperCamera();
  }
});

function parseCrop(raw) {
  const n = String(raw || "").split(",").map(Number);
  if (n.length !== 4 || n.some((v) => !Number.isFinite(v))) return null;
  return { x: n[0], y: n[1], w: n[2], h: n[3] };
}

function openPaperCamera() {
  if (!navigator.mediaDevices?.getUserMedia) {
    paperStatus.textContent = "not supported in this browser";
    return;
  }
  paperStatus.textContent = "connecting…";
  paperCamera
    .open()
    .then((label) => {
      paperStatus.textContent = label;
      refreshCameraPicker(); // labels appear once permission is granted
    })
    .catch((err) => {
      // A camera that was still opening when the mic was stopped is
      // just off, not broken.
      if (live) paperStatus.textContent = `off (${err?.message ?? err})`;
    });
}

// ---------- Tools ----------

// Debug capture on (Debug open at Start): photos for the tutor also carry
// the plain camera view, saved next to them (camera-NNN.jpg) so page
// finding can be checked afterwards. Never sent to the model.
let capturing = false;
function withCameraView(msg) {
  if (capturing) {
    const camera = paperCamera.cameraFrame();
    if (camera) msg.camera = camera;
  }
  return msg;
}

// Tools the server runs (python_backend/tutor_mode.py TOOLS, "server").
const SERVER_TOOLS = new Set(["explainWithAnimation", "showPracticeMenu", "givePracticeProblem", "recordPracticeResult", "setCourseUnit"]);

function dispatchTool(call) {
  if (call.name === PAPER_TOOL_NAME) {
    latency.photo();
    const snap = paperCamera.snap();
    if (snap) {
      // Same page as the photo pushed when the student started talking:
      // the server keeps that reading (often nearly done) instead of
      // restarting it for this photo.
      const reuse = paperWatch.looksUnchanged();
      wsSend(withCameraView({ type: "paper_frame", data: snap.base64, hires: snap.hires, mimeType: "image/jpeg", reuse }));
      paperWatch.sentElsewhere();
      pageCheck.reading();
    }
    pushTranscript("tool", snap ? `lookAtPaper → ${snap.width}×${snap.height}` : "lookAtPaper → no camera");
    // The answer comes after the page is read: show that it is looking
    // rather than leaving a silent gap.
    lookingAtPage = true;
    thinking.expectReply();
    return geminiPaperToolResponse(call, snap);
  }
  if (call.name === "showOnBoard") {
    const board = normalizeBoardArgs(call.args);
    if (!board.ok) {
      pushTranscript("tool", `showOnBoard → ${board.error}`);
      return { id: call.id, name: call.name, response: { ok: false, error: board.error } };
    }
    showBoard(board);
    pushTranscript("tool", `showOnBoard(${board.kind})`);
    return { id: call.id, name: call.name, response: { ok: true } };
  }
  if (call.name === "drawDiagram") {
    const dg = buildDiagram(call.args);
    if (!dg.ok) {
      pushTranscript("tool", `drawDiagram → ${dg.error}`);
      return { id: call.id, name: call.name, response: { ok: false, error: dg.error } };
    }
    showBoard({ kind: "svg", content: dg.svg, caption: dg.caption });
    pushTranscript("tool", `drawDiagram → ${dg.summary}`);
    // The summary tells the model exactly what the student now sees.
    return { id: call.id, name: call.name, response: { ok: true, drawn: dg.summary } };
  }
  if (call.name === "showManipulative") {
    const m = buildManipulative(call.args);
    if (!m.ok) {
      pushTranscript("tool", `showManipulative → ${m.error}`);
      return { id: call.id, name: call.name, response: { ok: false, error: m.error } };
    }
    showBoard({ kind: "svg", content: m.svg, caption: m.caption });
    pushTranscript("tool", `showManipulative(${m.kind}: ${call.args?.value ?? ""})`);
    return { id: call.id, name: call.name, response: { ok: true } };
  }
  if (SERVER_TOOLS.has(call.name)) {
    // The server answers these itself as soon as the model calls them
    // (python_backend/tutor_mode.py TOOLS) and sends the board or the
    // animation_* messages; here they only go in the transcript.
    const a = call.args ?? {};
    const detail = call.name === "explainWithAnimation"
      ? a.concept ?? ""
      : call.name === "setCourseUnit"
        ? `${a.course ?? ""}, ${a.unit ?? ""}`
        : call.name === "recordPracticeResult"
          ? a.outcome ?? ""
        : `${a.unit ?? a.course ?? ""}${a.topic ? `, ${a.topic}` : ""}${a.difficulty ? `, ${a.difficulty}` : ""}`;
    pushTranscript("tool", `${call.name}(${detail})`);
    return null;
  }
  if (call.name === "clearBoard") {
    showBoard(null);
    pushTranscript("tool", "clearBoard");
    return { id: call.id, name: call.name, response: { ok: true } };
  }
  pushTranscript("tool", `unknown tool ${call.name}`);
  return { id: call.id, name: call.name, response: { ok: false, error: `unknown tool: ${call.name}` } };
}

// ---------- Paper watch ----------
//
// Sends the page to the model once per student response, the moment they
// start talking (paper-watch.js), so the page is being read while they
// speak and the tutor can answer "is this right?" in one turn instead of
// calling lookAtPaper and waiting for a second turn.

const watchToggle = $("watch-toggle");
const watchStatus = $("watch-status");

function storedToggle(el, key) {
  try {
    el.checked = localStorage.getItem(key) !== "off";
  } catch {}
  el.addEventListener("change", () => {
    try {
      localStorage.setItem(key, el.checked ? "on" : "off");
    } catch {}
  });
}
storedToggle(watchToggle, "mytutor.paperWatch");

const paperWatch = (() => {
  const watcher = createResponseWatcher();
  let timer = null;
  let sends = 0;
  let lastSentAt = -Infinity; // last photo the tutor got, any route

  function tick() {
    if (!watchToggle.checked || !paperCamera.isOpen) return;
    const r = watcher.update({
      studentTalking: gate.isOpen,
      tutorTalking: speaker.playing,
      signature: () => paperCamera.signature(),
      now: performance.now(),
    });
    if (r.unchanged) {
      watchStatus.textContent = `page unchanged · ${sends} sent`;
      return;
    }
    if (!r.send) return;
    const snap = paperCamera.snap();
    if (!snap) return;
    sends += 1;
    const recent = pageLive.olderFrames(lastSentAt, paperCamera.signature());
    lastSentAt = performance.now();
    const msg = { type: "paper_update", data: snap.base64, hires: snap.hires, mimeType: "image/jpeg", nudge: false };
    if (recent.length) msg.recent = recent;
    wsSend(withCameraView(msg));
    pageCheck.reading();
    watchStatus.textContent = `${sends} sent`;
    const extra = recent.length ? ` + ${recent.length} older` : "";
    pushTranscript("tool", `page sent ${snap.width}×${snap.height}${extra}`);
  }

  return {
    start() {
      watcher.reset();
      sends = 0;
      lastSentAt = -Infinity;
      watchStatus.textContent = "waiting for the student to talk";
      clearInterval(timer);
      timer = setInterval(tick, WATCH_DEFAULTS.sampleMs);
    },
    stop() {
      clearInterval(timer);
      timer = null;
      watchStatus.textContent = "off";
    },
    looksUnchanged() {
      return watcher.looksUnchanged(paperCamera.signature());
    },
    // lookAtPaper just sent a photo: don't send the same page again.
    sentElsewhere() {
      lastSentAt = performance.now();
      watcher.markSent(paperCamera.signature(), performance.now());
    },
  };
})();

// ---------- Focus watch ----------
//
// Student switched to another window or tab (focus-watch.js). The server
// gives the tutor a quiet note after a while and has it welcome them back
// on return; both go into the parent report.

const focusWatch = (() => {
  const watch = createFocusWatch();
  let timer = null;

  function tick() {
    const away = document.hidden || !document.hasFocus();
    const ev = watch.update(away, performance.now());
    if (!ev) return;
    logEvent(ev.type === "away" ? `student away ${ev.awaySec}s` : `student back after ${ev.awaySec}s`);
    if (ev.type === "back" && ev.noticed) thinking.expectReply();
    wsSend({ type: "focus", state: ev.type, awaySec: ev.awaySec, noticed: !!ev.noticed });
  }

  return {
    start() {
      watch.reset();
      clearInterval(timer);
      timer = setInterval(tick, FOCUS_DEFAULTS.pollMs);
      // React to the return at once instead of on the next poll.
      document.addEventListener("visibilitychange", tick);
      window.addEventListener("focus", tick);
    },
    stop() {
      clearInterval(timer);
      timer = null;
      document.removeEventListener("visibilitychange", tick);
      window.removeEventListener("focus", tick);
    },
  };
})();

// ---------- Avatar (bottom-left) ----------
// The tutor's face under the board (avatar.js): asleep until Start, then
// listening / thinking / looking / talking. Optional; the Avatar menu
// hides it and that is remembered on this device (?avatar=0|1 overrides).

const tutorBar = $("tutor-bar");
const avatarBtn = $("avatar-btn");
const avatarEl = $("avatar");
const avatar = createAvatar(avatarEl, null);
const avatarBtnFace = $("avatar-btn-face");
const micState = $("mic-state");
const micHint = $("mic-hint");
let dockShown = null;
const AVATAR_KEY = "mytutor.avatar";
let avatarFrame = null;

// The tutor bar is always there: the face (optional), a caption of what
// the tutor is saying, and the big Start / mic button whose look and
// label follow who has the floor (dockState in avatar.js).
let avatarOn = true;

function tutorState() {
  return {
    live,
    connected,
    speaking: speaker.playing,
    listening: gate.isOpen,
    thinking: thinking.thinking,
    looking: lookingAtPage,
  };
}

function showDockState(st) {
  const d = dockState(st);
  if (d === dockShown) return;
  dockShown = d;
  tutorBar.dataset.state = d;
  const label = DOCK_LABELS[d];
  micState.textContent = label.state;
  micHint.textContent = label.hint;
  startBtn.setAttribute("aria-label", live ? "Stop the session" : "Start");
  startBtn.title = live ? "Stop the session" : "Start talking to your tutor";
}

function avatarTick() {
  const st = tutorState();
  showDockState(st);
  if (avatarOn) avatar.update({ ...st, level: speaker.level() });
  avatarFrame = requestAnimationFrame(avatarTick);
}

function setAvatar(on) {
  avatarOn = on;
  if (!on) liveAvatar.close();
  else if (live && liveAvatar.state === "off") startLiveAvatar();
  showLiveAvatar();
  document.body.classList.toggle("has-avatar", on);
  avatarBtn.setAttribute("aria-pressed", String(on));
  try {
    localStorage.setItem(AVATAR_KEY, on ? "1" : "0");
  } catch {}
  if (avatarFrame === null) avatarFrame = requestAnimationFrame(avatarTick);
}

function showCharacterName() {
  $("tutor-name").textContent = liveShowing() ? faceLabel(liveFace) : avatar.character.name;
  avatarBtnFace.innerHTML = avatarSvg(avatar.character, "avbtn");
}

// The live avatar (avatar-live.js): a real person's photo that lip-syncs
// to the tutor's voice, rendered on a GPU machine. Only offered when the
// backend says that machine is up (GET /api/avatar); it runs while a
// session is live, and whenever it is not showing (not picked, machine
// off, stalled) the drawn character is there as before.
const avatarLiveEl = $("avatar-live");
const LIVE_FACE_KEY = "mytutor.liveFace";
let liveFaces = [];
let liveFace = null;
try {
  liveFace = localStorage.getItem(LIVE_FACE_KEY) || null;
} catch {}

function faceLabel(face) {
  return String(face ?? "").replace(/[-_]+/g, " ").replace(/^./, (c) => c.toUpperCase());
}

const liveAvatar = createLiveAvatar({
  canvas: avatarLiveEl,
  speaker,
  base64ToUint8,
  log: logEvent,
  onState: (state, detail) => {
    logEvent(`live avatar ${state}${detail ? ` (${detail})` : ""}`);
    showLiveAvatar();
  },
});

function liveShowing() {
  return avatarOn && liveAvatar.state === "live";
}

function showLiveAvatar() {
  const on = liveShowing();
  avatarLiveEl.hidden = !on;
  avatarEl.hidden = !avatarOn || on;
  showCharacterName();
}

function startLiveAvatar() {
  if (avatarOn && liveFace && liveFaces.includes(liveFace)) liveAvatar.connect(liveFace);
}

function setLiveFace(face) {
  liveFace = face;
  try {
    if (face) localStorage.setItem(LIVE_FACE_KEY, face);
    else localStorage.removeItem(LIVE_FACE_KEY);
  } catch {}
  if (!face) liveAvatar.close();
  else if (live) startLiveAvatar();
}

fetch("/api/avatar")
  .then((r) => (r.ok ? r.json() : null))
  .then((info) => {
    liveFaces = info?.available ? info.faces : [];
    if (live) startLiveAvatar();
  })
  .catch(() => {});

// Avatar menu (the Avatar button opens it): who the tutor looks like. The
// characters are data in avatar-characters.js. Picking one shows it; tapping
// the one already showing hides the avatar. The character is remembered on
// this device; ?character=<id> overrides it for one visit.
const avatarMenu = $("avatar-menu");
const CHARACTER_KEY = "mytutor.character";

function fillAvatarMenu() {
  const showing = avatarOn;
  const current = avatar.character.id;
  avatarMenu.replaceChildren(
    ...CHARACTERS.map((c) => {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "avatar-menu-item";
      item.setAttribute("role", "menuitemradio");
      item.setAttribute("aria-checked", String(showing && !liveFace && c.id === current));
      item.dataset.character = c.id;
      item.innerHTML = `<span class="avatar-menu-face">${avatarSvg(c, `avmenu-${c.id}`)}</span>`;
      const text = document.createElement("span");
      text.className = "avatar-menu-text";
      text.append(Object.assign(document.createElement("b"), { textContent: c.name }));
      if (c.kind) text.append(Object.assign(document.createElement("small"), { textContent: c.kind }));
      item.append(text);
      return item;
    }),
    ...liveFaces.map((face) => {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "avatar-menu-item";
      item.setAttribute("role", "menuitemradio");
      item.setAttribute("aria-checked", String(showing && liveFace === face));
      item.dataset.live = face;
      item.innerHTML = `<span class="avatar-menu-face avatar-menu-live" aria-hidden="true">▶</span>`;
      const text = document.createElement("span");
      text.className = "avatar-menu-text";
      text.append(Object.assign(document.createElement("b"), { textContent: faceLabel(face) }));
      text.append(Object.assign(document.createElement("small"), { textContent: "live video" }));
      item.append(text);
      return item;
    }),
    Object.assign(document.createElement("p"), {
      className: "avatar-menu-hint",
      textContent: showing ? "Tap your tutor again to hide it." : "The avatar is hidden. Pick one to show it.",
    }),
  );
}

function setAvatarMenu(open) {
  if (open) fillAvatarMenu();
  avatarMenu.hidden = !open;
  avatarBtn.setAttribute("aria-expanded", String(open));
  if (open) avatarMenu.querySelector('[aria-checked="true"], .avatar-menu-item')?.focus();
}

avatarBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  setAvatarMenu(avatarMenu.hidden);
});
avatarMenu.addEventListener("click", (e) => {
  e.stopPropagation();
  const item = e.target.closest(".avatar-menu-item");
  if (!item) return;
  if (item.dataset.live) {
    // A live face: same rule, picking the one showing hides the avatar.
    const hide = avatarOn && liveFace === item.dataset.live;
    setLiveFace(item.dataset.live);
    setAvatar(!hide);
    setAvatarMenu(false);
    avatarBtn.focus();
    return;
  }
  setLiveFace(null);
  const next = menuPick({ current: avatar.character.id, visible: avatarOn }, item.dataset.character);
  const c = avatar.setCharacter(next.character);
  showCharacterName();
  fillVoices(); // the default voice follows the avatar
  try {
    localStorage.setItem(CHARACTER_KEY, c.id);
  } catch {}
  saveLearnerPrefs({ avatar: c.id });
  setAvatar(next.visible);
  setAvatarMenu(false);
  avatarBtn.focus();
});
document.addEventListener("click", () => {
  if (!avatarMenu.hidden) setAvatarMenu(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !avatarMenu.hidden) {
    setAvatarMenu(false);
    avatarBtn.focus();
  }
});

let characterInitial = DEFAULT_CHARACTER;
try {
  characterInitial = localStorage.getItem(CHARACTER_KEY) || DEFAULT_CHARACTER;
} catch {}
if (params.get("character")) characterInitial = params.get("character");
avatar.setCharacter(characterInitial);
showCharacterName();

// ---------- Who is learning (learner-menu.js) ----------
//
// The name chip at the left of the top bar picks the learner whose
// history this session writes. It is locked while a session is live.
// Their avatar comes with them; adding and renaming is on the parent page.

const learnerBtn = $("learner-btn");
const learnerMenu = $("learner-menu");
let learners = [];
let learnerId = null;

function currentLearner() {
  return learners.find((l) => l.id === learnerId) ?? null;
}

function showLearner() {
  const l = currentLearner();
  learnerBtn.hidden = !l;
  if (!l) return;
  $("learner-initial").textContent = learnerInitial(l.name);
  $("learner-name").textContent = chipName(l.name);
  learnerBtn.title = live ? `${l.name} is learning (stop the session to switch)` : `${l.name} is learning. Tap to switch.`;
}

function setLearner(id, { applyPrefs = true } = {}) {
  learnerId = id;
  try {
    if (id) localStorage.setItem(LEARNER_KEY, id);
  } catch {}
  practiceCatalog = null; // unit dots are per learner
  const l = currentLearner();
  if (applyPrefs && l?.avatar && !params.get("character")) {
    avatar.setCharacter(l.avatar);
    showCharacterName();
    fillVoices();
  }
  showLearner();
}

function saveLearnerPrefs(prefs) {
  const l = currentLearner();
  if (!l) return;
  Object.assign(l, prefs);
  fetch(`/api/learners/${l.id}/prefs`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(prefs),
  }).catch(() => {});
}

function setLearnerMenu(open) {
  learnerMenu.hidden = !open;
  learnerBtn.setAttribute("aria-expanded", String(open));
  if (!open) return;
  learnerMenu.replaceChildren();
  for (const it of learnerMenuItems(learners, learnerId)) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "learner-menu-item" + (it.current ? " is-current" : "");
    b.setAttribute("role", "menuitemradio");
    b.setAttribute("aria-checked", String(it.current));
    b.dataset.learner = it.id;
    const i = document.createElement("span");
    i.className = "learner-initial";
    i.textContent = it.initial;
    b.append(i, document.createTextNode(it.name));
    learnerMenu.appendChild(b);
  }
  const manage = document.createElement("a");
  manage.className = "learner-menu-item is-manage";
  manage.href = "/parent.html#learners";
  manage.textContent = "Manage learners…";
  learnerMenu.appendChild(manage);
}

learnerBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  if (live) {
    showCaption("Stop the session to switch learners.", { fresh: true });
    return;
  }
  setLearnerMenu(learnerMenu.hidden);
});
learnerMenu.addEventListener("click", (e) => {
  e.stopPropagation();
  const item = e.target.closest("[data-learner]");
  if (!item) return;
  setLearner(item.dataset.learner);
  setLearnerMenu(false);
  learnerBtn.focus();
});
document.addEventListener("click", () => {
  if (!learnerMenu.hidden) setLearnerMenu(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !learnerMenu.hidden) setLearnerMenu(false);
});

async function loadLearners() {
  try {
    const res = await fetch("/api/learners");
    if (!res.ok) return;
    const data = await res.json();
    learners = Array.isArray(data.learners) ? data.learners : [];
    let stored = null;
    try {
      stored = localStorage.getItem(LEARNER_KEY);
    } catch {}
    // Keep this device's avatar on load; a switch brings the learner's.
    setLearner(pickLearner(learners, params.get("learner") || stored, data.default), { applyPrefs: false });
  } catch (err) {
    logEvent(`learners: ${err?.message ?? err}`);
  }
}
loadLearners();

// ---------- Session ----------

let ws = null;
let live = false;
let connected = false; // the voice model's session is open
let captureId = null;

function wsSend(obj) {
  if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj));
}

function handleServerMessage(msg) {
  switch (msg.type) {
    case "live_open":
      connected = true;
      setStatus(`Live on ${PROVIDER_LABELS[msg.provider] ?? msg.provider}`, "live");
      logEvent(`session open (${msg.model || msg.provider}${msg.voice ? `, voice ${msg.voice}` : ""})`);
      if ($("prebuild-status")) $("prebuild-status").textContent = "none yet";
      if (Array.isArray(msg.tools)) logEvent(`tutor given: ${msg.tools.join(", ")}`);
      latency.reset();
      paperWatch.start();
      focusWatch.start();
      mic.open().catch((err) => {
        setStatus(`Mic error: ${err?.message ?? err}`, "error");
        idleBoard("I can't hear you. Allow the microphone and tap Start again.");
      });
      break;
    case "capture_open":
      captureId = msg.sessionId;
      captureStatus.textContent = `recording ${msg.sessionId} (prompt ${msg.promptVersion})`;
      captureDownload.href = `/api/captures/${encodeURIComponent(msg.sessionId)}.zip`;
      captureDownload.hidden = false;
      logEvent(`prompt capture ${msg.sessionId}`);
      break;
    case "live_close":
      logEvent(`session closed (${msg.reason ?? "?"})`);
      // A daily or per-session time limit (hosted server) says why.
      if (live) stopSession(msg.message || "Disconnected. Tap Start to talk again.");
      break;
    case "paper_read":
      // What the page reader made of the newest photo (paper_reader.py).
      pushTranscript("tool", `page read:\n${msg.text}`);
      pageCheck.checked();
      break;
    case "paper_read_status": {
      // The page reading was slow, failed or was replaced by a newer photo.
      const secs = msg.seconds != null ? ` after ${msg.seconds} s` : "";
      const label = {
        slow: "page read slow, still waiting",
        late: `page read landed late${secs}`,
        timeout: "page read gave up (too slow)",
        failed: `page read failed${secs}${msg.error ? `: ${msg.error}` : ""}`,
        replaced: "page read skipped (newer photo)",
        older: `page read of the previous photo landed${secs}; reading the newer one`,
      }[msg.state] ?? `page read ${msg.state}`;
      pushTranscript("tool", label);
      logEvent(label);
      if (msg.state === "failed" || msg.state === "timeout") pageCheck.failed();
      break;
    }
    case "reply_nudge": {
      // The tutor sent nothing back after the student spoke, so the
      // server asked it to answer (tutor_session.py reply_watch).
      const label = `no reply after ${msg.seconds ?? "?"} s, asked the tutor to answer`;
      pushTranscript("tool", label);
      logEvent(label);
      break;
    }
    case "animation_status":
      animBadge.hidden = msg.state !== "drawing";
      updateTutorialBtn();
      logEvent(`animation ${msg.state}: ${msg.concept}${msg.error ? ` (${msg.error})` : ""}`);
      if (msg.state === "failed") pushTranscript("tool", `animation failed: ${msg.error ?? "?"}`);
      break;
    case "animation_prebuild": {
      // The problem's animation being drawn ahead of time (animation_prebuild.py).
      const el = $("prebuild-status");
      const label = { drawing: "drawing", paused: "paused", ready: "ready", failed: "failed", cancelled: "cancelled (problem changed)", limit: "not drawn (session limit)" }[msg.state] ?? msg.state;
      const text = `${label}: ${msg.concept ?? "?"}${msg.error ? ` (${msg.error})` : ""}`;
      if (el) {
        el.textContent = text;
        el.title = [msg.problem, msg.why, msg.critic].filter(Boolean).join("\n");
      }
      if (msg.current !== false) {
        tutorialReady = msg.state === "ready";
        if (tutorialBtn) tutorialBtn.title = msg.concept ?? "";
        updateTutorialBtn();
      }
      logEvent(`prepared animation ${text}${msg.problem ? ` for "${msg.problem}"` : ""}${msg.why ? ` [${msg.why}]` : ""}${msg.critic ? ` {${msg.critic}}` : ""}`);
      break;
    }
    case "animation_ready": {
      animBadge.hidden = true;
      const board = animationBoard(msg);
      if (!board) break;
      showBoard(board);
      updateTutorialBtn();
      logEvent(`animation ready${msg.cached ? " (cached)" : ""}: ${msg.concept}${msg.clip ? ` = ${msg.clip}` : ""}${msg.why ? ` [${msg.why}]` : ""}${msg.critic ? ` {${msg.critic}}` : ""}`);
      pushTranscript("tool", `animation on the board${msg.tutorial ? " (Tutorial)" : ""}: ${msg.concept}`);
      // Have the tutor talk it through now unless someone is mid-sentence.
      const nudge = !(speaker.playing || thinking.thinking || gate.isOpen);
      if (nudge) thinking.expectReply();
      wsSend({ type: "animation_shown", concept: msg.concept, nudge, ...(msg.tutorial ? { by: "student" } : {}) });
      break;
    }
    case "tutorial":
      // Tapped Tutorial but the clip is gone (problem changed).
      if (msg.available === false) {
        tutorialReady = false;
        updateTutorialBtn();
      }
      break;
    case "practice_board": {
      const board = withRecentCourses(practiceBoard(msg.board), recentCourses());
      if (!board) break;
      showBoard(board);
      if (board.kind === "practice_problem") showCourseChip(board.heading);
      logEvent(`practice: ${board.kind === "practice_menu" ? board.title : board.heading}`);
      break;
    }
    case "error":
      logEvent(`error: ${msg.message}`);
      setStatus(`Error: ${msg.message}`, "error");
      break;
    case "gemini": {
      const sc = msg.payload?.serverContent;
      if (sc?.interrupted) {
        liveAvatar.interrupt();
        speaker.stop();
      }
      if (sc?.interrupted || sc?.turnComplete) thinking.turnEnded();
      if (sc?.interrupted) latency.turnEnd();
      for (const p of sc?.modelTurn?.parts || []) {
        if (p.inlineData?.data) {
          latency.modelAudio("tutor");
          liveAvatar.play(p.inlineData.data);
        }
      }
      if (sc?.turnComplete) latency.turnEnd();
      if (sc?.turnComplete) liveAvatar.endTurn();
      // A unit picked before Start goes in once the greeting is done.
      if (sc?.turnComplete) sendPendingPractice();
      if (typeof sc?.outputTranscription?.text === "string") {
        pushTranscript("tutor", sc.outputTranscription.text);
        showCaption(sc.outputTranscription.text);
      }
      if (sc?.turnComplete || sc?.interrupted) captionFresh = true;
      if (typeof sc?.inputTranscription?.text === "string") pushTranscript("user", sc.inputTranscription.text);
      for (const call of extractToolCalls(msg.payload)) {
        thinking.toolStarted();
        try {
          const res = dispatchTool(call);
          if (res) wsSend({ type: "tool_response", ...res });
        } finally {
          thinking.toolFinished();
        }
      }
      break;
    }
  }
}

// Caption under the board: the tutor's current sentence(s), streamed in
// as Live transcribes them; a new tutor turn starts a fresh caption.
const captionText = $("caption-text");
let captionFresh = true;
// Raw streamed text; re-rendered each chunk so LaTeX shows as math once
// its closing delimiter arrives.
let captionRaw = "";
function showCaption(text, { fresh = false } = {}) {
  if (fresh || captionFresh) {
    captionRaw = text.trimStart();
    captionFresh = false;
  } else {
    captionRaw += text;
  }
  renderSpokenText(captionText, captionRaw, { katex: window.katex });
  // Keep the newest words in view when the caption is longer than its box.
  const box = captionText.parentElement;
  box.scrollTop = box.scrollHeight;
}

// Course chip in the top bar: which course and unit, and how many
// problems this session.
const courseChip = $("course-chip");
let problemCount = 0;
function showCourseChip(heading) {
  if (!heading) return;
  problemCount += 1;
  courseChip.textContent = `${heading} · problem ${problemCount}`;
  courseChip.hidden = false;
}

async function startSession() {
  if (live) return;
  live = true;
  connected = false;
  problemCount = 0;
  courseChip.hidden = true;
  showCaption("Hi! One moment while I connect.", { fresh: true });
  captionFresh = true;
  startBtn.classList.add("is-live");
  setStatus(`Connecting to ${PROVIDER_LABELS[provider]}…`);
  idleBoard("Connecting…");
  // Resume audio inside the click handler (autoplay policy).
  await speaker.context().resume();
  startLiveAvatar();
  openPaperCamera();
  pageLive.start(); // waits for the camera's first frame by itself
  setPagePaused(false);
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  // Debug mode records the session server-side for prompt tuning.
  const capture = debugPanel.hidden ? "" : "&capture=1";
  capturing = Boolean(capture);
  captureStatus.textContent = capture ? "starting…" : "off (open Debug before Start)";
  const voice = chosenVoice();
  const voiceQ = voice ? `&voice=${encodeURIComponent(voice)}` : "";
  voiceSelect.disabled = true; // a voice is fixed for the whole session
  showLearner(); // locked while live
  ws = new WebSocket(
    `${proto}//${location.host}/ws?mode=tutor&provider=${encodeURIComponent(provider)}${liveModelQuery()}${voiceQ}${capture}${learnerQuery(learnerId)}`,
  );
  ws.onopen = () => {
    logEvent("ws open");
    showBoard(null);
  };
  ws.onmessage = (ev) => handleServerMessage(JSON.parse(ev.data));
  ws.onerror = () => logEvent("ws error");
  ws.onclose = () => {
    logEvent("ws closed");
    if (live) stopSession("Disconnected. Tap Start to talk again.");
  };
}

function stopSession(boardText = "Tap Start and say hi.") {
  live = false;
  connected = false;
  pendingPractice = null;
  pageCheck.clear();
  startBtn.classList.remove("is-live");
  showCaption(boardText, { fresh: true });
  captionFresh = true;
  mic.close();
  paperWatch.stop();
  pageLive.stop();
  setPagePaused(true);
  focusWatch.stop();
  liveAvatar.close();
  speaker.stop();
  lookingAtPage = false;
  thinking.reset();
  voiceSelect.disabled = false;
  showLearner();
  paperCamera.close();
  paperStatus.textContent = "off";
  animBadge.hidden = true;
  tutorialReady = false;
  updateTutorialBtn();
  if (captureId) captureStatus.textContent = `saved ${captureId}`;
  captureId = null;
  if (ws) {
    ws.onclose = ws.onmessage = ws.onerror = null;
    try {
      ws.close();
    } catch {}
    ws = null;
  }
  if (!statusText.textContent.startsWith("Error")) setStatus("Not connected");
  idleBoard(boardText);
}

startBtn.addEventListener("click", () => (live ? stopSession() : startSession()));

// ---------- Courses menu and practice picker ----------
//
// The Courses button shows the catalogued courses on the board at any
// time. In a session the server shows them and tells the tutor; before
// Start the pickers come from /api/practice/catalog and are browsed
// here, and tapping a unit starts a session with that unit's first
// problem (sent once the tutor's greeting is over).

const coursesBtn = $("courses-btn");
let practiceCatalog = null;

// Courses the student picked lately, pinned at the top of the picker.
function recentCourses() {
  try {
    // Per learner; the old device-wide list is the first learner's start.
    const list = JSON.parse(localStorage.getItem(recentCoursesKey(learnerId)) ?? localStorage.getItem(recentCoursesKey(null)) ?? "[]");
    return rememberCourse(list, "");
  } catch {
    return [];
  }
}

function noteRecentCourse(courseId) {
  if (!courseId) return;
  try {
    localStorage.setItem(recentCoursesKey(learnerId), JSON.stringify(rememberCourse(recentCourses(), courseId)));
  } catch {}
}
let pendingPractice = null; // unit picked before Start

async function loadPracticeCatalog() {
  if (!practiceCatalog) {
    const res = await fetch(`/api/practice/catalog${learnerId ? `?learner=${learnerId}` : ""}`);
    if (!res.ok) throw new Error(`catalog ${res.status}`);
    practiceCatalog = await res.json();
  }
  return practiceCatalog;
}

async function showOfflinePicker(courseId = null) {
  try {
    const cat = await loadPracticeCatalog();
    const board = withRecentCourses(practiceBoard(courseId ? cat.units?.[courseId] : cat.courses), recentCourses());
    if (board) showBoard(board);
  } catch (err) {
    logEvent(`courses menu: ${err?.message ?? err}`);
  }
}

coursesBtn.addEventListener("click", () => {
  if (live) {
    pushTranscript("tool", "opened Courses");
    thinking.expectReply();
    wsSend({ type: "practice_pick", open: true });
  } else {
    showOfflinePicker();
  }
});

function sendPendingPractice() {
  if (!pendingPractice) return;
  wsSend({ type: "practice_pick", unit: pendingPractice, pending: true });
  thinking.expectReply();
  pendingPractice = null;
}

// Taps on the practice picker (course or unit tiles on the board).
$("board").addEventListener("click", (ev) => {
  const tile = ev.target.closest?.(".practice-tile");
  if (!tile) return;
  const pick = practicePick(tile.dataset);
  if (!pick) return;
  tile.classList.add("is-picked");
  noteRecentCourse(pick.course ?? courseOfUnit(pick.unit));
  if (!live) {
    if (pick.unit) {
      pendingPractice = pick.unit;
      startSession();
    } else {
      showOfflinePicker(pick.course ?? null);
    }
    return;
  }
  pushTranscript("tool", `tapped ${tile.querySelector(".practice-label")?.textContent ?? "a choice"}`);
  thinking.expectReply();
  wsSend(pick);
});

let avatarInitial = true;
try {
  avatarInitial = localStorage.getItem(AVATAR_KEY) !== "0";
} catch {}
if (params.has("avatar")) avatarInitial = params.get("avatar") !== "0";
setAvatar(avatarInitial);

// ---------- Feedback (feedback.js) ----------
// A faint pencil in the corner of the board and of the page pane: a
// picture of that pane, a short note and what the app knew right then go
// to the server (data/feedback/<id>/) for future training.
function boardForFeedback() {
  if (!lastBoard) return null;
  try {
    const json = JSON.stringify(lastBoard);
    return json.length > 200_000 ? { kind: lastBoard.kind, truncated: true } : JSON.parse(json);
  } catch {
    return { kind: lastBoard?.kind ?? null, unreadable: true };
  }
}

createFeedback({
  boardEl: $("board"),
  pageEl: pagePane,
  logEvent,
  getContext: () => ({
    captureId,
    live,
    connected,
    provider,
    voice: chosenVoice() || null,
    tutorState: dockState(tutorState()),
    course: courseChip.hidden ? null : courseChip.textContent,
    problemCount,
    board: boardForFeedback(),
    boardText: (boardContent?.innerText ?? "").slice(0, 4000),
    caption: captionText.textContent,
    transcript: [...transcriptEl.children].map((li) => ({ who: li.dataset.who, text: li.textContent })),
    page: {
      ...(paperCamera.lastPage ?? {}),
      cameraOpen: paperCamera.isOpen,
      straighten: paperCamera.straighten,
      rotate180: paperCamera.rotate180,
      turnPinned: paperCamera.orienter.locked,
      status: pageDetectStatus.textContent,
      paused: pagePane.classList.contains("is-paused"),
      paneShown: !pagePane.hidden,
    },
    prebuild: $("prebuild-status")?.textContent ?? null,
    tutorialReady,
    events: [...eventLogEl.children].slice(0, EVENT_LINES).map((li) => li.textContent),
    viewport: { width: innerWidth, height: innerHeight, dpr: devicePixelRatio },
    userAgent: navigator.userAgent,
    query: location.search,
  }),
  pageImages: () => ({
    camera: paperCamera.isOpen ? paperCamera.cameraFrame(1280) : null,
    tutorPhoto: dataUrlBase64(paperPreview.src),
  }),
});
