// backend/server.js
//
// Single-file Express + ws server. Three responsibilities:
//   1. Serve the static frontend from /frontend.
//   2. Accept browser WebSocket connections at /ws and relay them to a fresh
//      Gemini Live session, so the API key never leaves the server.
//   3. Build dynamic lessons on demand from a topic input via Wikipedia +
//      arXiv → Gemini synthesis → per-paragraph visual generation.
//
// The Live relay is intentionally thin: messages from the browser are decoded
// as JSON and dispatched to typed methods on the live session
// (sendRealtimeInput / sendActivityStart / sendActivityEnd), and messages from
// Gemini are forwarded to the browser as JSON. This keeps the wire schema
// readable and the server stateless beyond a per-connection live session.
//
// Lesson state is held in-memory only — the spec is explicit about not
// persisting lessons across restarts. We cap the cache at MAX_LESSONS by
// LRU-evicting the oldest on insert.

import "dotenv/config";
import express from "express";
import { WebSocketServer } from "ws";
import http from "node:http";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
import { GoogleGenAI, Modality } from "@google/genai";
import {
  gatherSources,
  normalizeSourceIds,
  SOURCE_IDS,
  SOURCE_LABELS,
} from "./research.js";
import {
  synthesizeLesson,
  synthesizeQuiz,
  DEFAULT_LESSON_MODEL,
  normalizeLevel,
} from "./lesson.js";
import { DEFAULT_VISUAL_MODEL } from "./visual-generator.js";
import { routeVisual } from "./visual-router.js";
import { createLessonStore } from "./lesson-store.js";
import {
  LIVE_TOOL_DECLARATIONS,
  buildLiveSystemInstruction,
} from "./live-tools.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, "..");
const FRONTEND_DIR = path.join(PROJECT_ROOT, "frontend");

const PORT = Number(process.env.PORT) || 3000;
const API_KEY = process.env.GEMINI_API_KEY;
// We do NOT throw if the key is missing — that would prevent the smoke-test
// `node backend/server.js` with GEMINI_API_KEY=fake from binding a port. We
// only refuse to open Live sessions when the key is the obvious placeholder.
if (!API_KEY) {
  console.warn(
    "[server] WARNING: GEMINI_API_KEY is not set. /ws connections will be rejected and /api/lesson will fail.",
  );
}

// Currently published Flash Live model that supports native audio dialog.
// Override via env if the user wants to pin a different revision.
const LIVE_MODEL =
  process.env.GEMINI_LIVE_MODEL ||
  "gemini-2.5-flash-preview-native-audio-dialog";

// Soft cap — we keep the most recent N lessons in memory and evict older
// entries on insert. Documented in README.
const MAX_LESSONS = 8;
const TOPIC_CAP = 200;

// Persistence layer (swappable via LESSON_STORE env var). Defaults to a
// disk-backed store under ./saved-lessons. The in-memory `lessons` Map
// above remains the runtime cache; Save copies into the store, Load
// copies back into the cache. See backend/lesson-store.js.
const lessonStore = createLessonStore();

const app = express();
// JSON body limit kept small — topic input + nothing else for /api/lesson.
app.use(express.json({ limit: "16kb" }));

// Serve the static frontend (index.html, app.js, state-machine.js, styles.css).
app.use(express.static(FRONTEND_DIR));

// Expose the paragraph list to the frontend.
app.get("/paragraphs.json", (req, res) => {
  res.sendFile(path.join(PROJECT_ROOT, "paragraphs.json"));
});

// Health endpoint useful for the smoke test in the README.
app.get("/healthz", (req, res) => {
  res.json({ ok: true, model: LIVE_MODEL, hasKey: Boolean(API_KEY) });
});

// ---------- Lesson cache (in-memory, per-process) ----------
//
// `Map` preserves insertion order, so eviction = drop the first key.
//   key:   lessonId (short hex string)
//   value: { topic, paragraphs: string[], visuals: Map<idx, jsCode>, sources, createdAt }
const lessons = new Map();

function newLessonId() {
  return crypto.randomBytes(6).toString("hex"); // 12 chars
}

function evictIfNeeded() {
  while (lessons.size > MAX_LESSONS) {
    const oldest = lessons.keys().next().value;
    if (oldest === undefined) break;
    lessons.delete(oldest);
  }
}

// ---------- WebSocket connection registry ----------
//
// We broadcast `lesson_progress` messages to every currently-connected
// WebSocket while a /api/lesson request is in flight. This is a small
// scope (single-user demo app) so we don't tag clients per-session — any
// open WS sees progress, which is fine for this app.
const liveClients = new Set();
function broadcastProgress(phase, message, extra = {}) {
  const payload = JSON.stringify({
    type: "lesson_progress",
    phase,
    message,
    ...extra,
  });
  for (const ws of liveClients) {
    try {
      if (ws.readyState === ws.OPEN) ws.send(payload);
    } catch {
      /* ignore — the close handler will clean up */
    }
  }
}

// ---------- /api/research ----------
app.get("/api/research", async (req, res) => {
  const q = String(req.query.q || "").slice(0, TOPIC_CAP).trim();
  if (!q) {
    res.status(400).json({ error: "missing query parameter `q`" });
    return;
  }
  // `?sources=wikipedia,arxiv` (comma-separated). Missing → all sources.
  const requestedSources = typeof req.query.sources === "string"
    ? req.query.sources.split(",")
    : undefined;
  const sourceIds = normalizeSourceIds(requestedSources);
  try {
    const sources = await gatherSources(q, { sources: sourceIds });
    res.json({ query: q, sources: sourceIds, ...sources });
  } catch (err) {
    res.status(500).json({ error: String(err?.message ?? err) });
  }
});

// Public source registry — clients render UI from this rather than
// hardcoding the list. Order matches SOURCE_IDS.
app.get("/api/sources", (req, res) => {
  res.json({
    sources: SOURCE_IDS.map((id) => ({ id, label: SOURCE_LABELS[id] })),
    default: [...SOURCE_IDS],
  });
});

// ---------- /api/lesson ----------
app.post("/api/lesson", async (req, res) => {
  if (!API_KEY) {
    res.status(503).json({ error: "Server has no GEMINI_API_KEY configured." });
    return;
  }
  const topic = String(req.body?.topic || "").slice(0, TOPIC_CAP).trim();
  if (!topic) {
    res.status(400).json({ error: "missing or empty `topic`" });
    return;
  }
  // Validate + normalize level (beginner / enthusiast / advanced).
  // normalizeLevel falls back to the default when the value is missing
  // or unrecognized, so passing nothing is fine.
  const level = normalizeLevel(req.body?.level);
  // Validate + normalize the source list (e.g. ['wikipedia', 'arxiv']).
  // Unknown ids are silently dropped; an empty/absent list defaults to all.
  const sourceIds = normalizeSourceIds(req.body?.sources);

  const lessonId = newLessonId();
  const ai = new GoogleGenAI({ apiKey: API_KEY });

  try {
    const sourceLabels = sourceIds.map((id) => SOURCE_LABELS[id] || id).join(" + ");
    broadcastProgress(
      "research",
      `Searching ${sourceLabels} for "${topic}"…`,
      { lessonId, level, sources: sourceIds },
    );
    const sources = await gatherSources(topic, { sources: sourceIds });
    const counts = sourceIds
      .map((id) => `${(sources[id] || []).length} ${SOURCE_LABELS[id] || id}`)
      .join(", ");
    broadcastProgress(
      "research_done",
      `Found ${counts || "no"} source(s).`,
      { lessonId, sources: sourceIds },
    );

    broadcastProgress(
      "synthesize",
      `Synthesizing 5 paragraphs at ${level} level…`,
      { lessonId, level },
    );
    const lesson = await synthesizeLesson(ai, topic, sources, { level });
    broadcastProgress("synthesize_done", "Paragraphs ready.", { lessonId });

    // Generate visuals for all 5 paragraphs in parallel. The router lets
    // the model pick between a Wikimedia Commons photograph (for real-world
    // subjects) and a custom interactive JS+SVG diagram (for abstract
    // concepts) — either way the result is served as a JS module.
    broadcastProgress(
      "visuals",
      `Generating ${lesson.paragraphs.length} visuals + quiz (Wikimedia Commons + interactive JS)…`,
      { lessonId },
    );
    // Quiz runs in parallel with the visuals — same call to Gemini, just
    // a different prompt. If it fails the lesson still works without one.
    const quizPromise = synthesizeQuiz(ai, lesson.topic, lesson.paragraphs, {
      level: lesson.level,
    }).then(
      (q) => {
        broadcastProgress(
          q ? "quiz_done" : "quiz_skipped",
          q ? `Quiz ready (${q.length} questions).` : "Quiz synthesis failed; lesson is still usable.",
          { lessonId },
        );
        return q;
      },
      () => null,
    );
    let completed = 0;
    const visualPromises = lesson.paragraphs.map(async (p, i) => {
      // Paragraphs are now `{ text, bullets }` objects from the synthesizer.
      // The visual is grounded in the full paragraph text (more signal than
      // the bullet summary); legacy bare-string shape is tolerated.
      const text = typeof p === "string" ? p : (p && p.text) || "";
      const result = await routeVisual(ai, text, { model: DEFAULT_VISUAL_MODEL });
      completed += 1;
      broadcastProgress(
        "visual_done",
        result.kind === "image"
          ? `Visual ${completed} of ${lesson.paragraphs.length}: Wikimedia photo "${result.meta?.query ?? ""}".`
          : `Visual ${completed} of ${lesson.paragraphs.length}: interactive diagram.`,
        {
          lessonId,
          index: i,
          completed,
          total: lesson.paragraphs.length,
          kind: result.kind,
        },
      );
      return result;
    });
    const [visualResults, quiz] = await Promise.all([
      Promise.all(visualPromises),
      quizPromise,
    ]);

    const visuals = new Map();
    const visualKinds = new Map();
    visualResults.forEach((r, i) => {
      visuals.set(i, r.code);
      visualKinds.set(i, r.kind);
    });

    lessons.set(lessonId, {
      topic: lesson.topic,
      paragraphs: lesson.paragraphs,
      sources: lesson.sources,
      sourceIds,
      level: lesson.level,
      visuals,
      visualKinds,
      quiz: quiz || null,
      createdAt: Date.now(),
    });
    evictIfNeeded();

    broadcastProgress("done", "Lesson ready.", { lessonId });

    res.json({
      lessonId,
      topic: lesson.topic,
      paragraphs: lesson.paragraphs,
      sources: lesson.sources,
      sourceIds,
      model: lesson.model,
      level: lesson.level,
      quiz: quiz || null,
    });
  } catch (err) {
    const message = String(err?.message ?? err);
    console.error("[server] /api/lesson failed:", message);
    broadcastProgress("error", `Build failed: ${message}`, { lessonId });
    if (!res.headersSent) {
      res.status(500).json({ error: message });
    }
  }
});

// ---------- /api/saved-lessons ----------
//
// Persistence endpoints. The server keeps the runtime in-memory cache as
// the source of truth for the visual-serving route; saved-lessons sits
// alongside as durable storage that the user explicitly opts into. The
// concrete backing store is pluggable — see backend/lesson-store.js.

// List all saved lessons (metadata only — no paragraphs / visuals).
app.get("/api/saved-lessons", async (req, res) => {
  try {
    const items = await lessonStore.list();
    res.json({ items });
  } catch (err) {
    res.status(500).json({ error: String(err?.message ?? err) });
  }
});

// Save the lesson currently in the in-memory cache under `:lessonId`.
// Returns the persisted manifest.
app.post("/api/saved-lessons/:lessonId", async (req, res) => {
  const { lessonId } = req.params;
  const lesson = lessons.get(lessonId);
  if (!lesson) {
    res
      .status(404)
      .json({ error: "lesson not in memory; rebuild before saving" });
    return;
  }
  try {
    const manifest = await lessonStore.save(lessonId, lesson);
    res.json(manifest);
  } catch (err) {
    res.status(500).json({ error: String(err?.message ?? err) });
  }
});

// Load a saved lesson. As a side-effect we restore it into the in-memory
// cache so the existing /lessons/:id/visuals/... route keeps serving from
// memory (no per-request disk reads).
app.get("/api/saved-lessons/:lessonId", async (req, res) => {
  const { lessonId } = req.params;
  let lesson;
  try {
    lesson = await lessonStore.load(lessonId);
  } catch (err) {
    res.status(500).json({ error: String(err?.message ?? err) });
    return;
  }
  if (!lesson) {
    res.status(404).json({ error: "saved lesson not found" });
    return;
  }
  lessons.set(lessonId, {
    topic: lesson.topic,
    paragraphs: lesson.paragraphs,
    sources: lesson.sources,
    sourceIds: lesson.sourceIds,
    level: lesson.level,
    visuals: lesson.visuals,
    visualKinds: lesson.visualKinds,
    quiz: lesson.quiz || null,
    createdAt: lesson.createdAt,
  });
  evictIfNeeded();
  res.json({
    lessonId,
    topic: lesson.topic,
    paragraphs: lesson.paragraphs,
    sources: lesson.sources,
    sourceIds: lesson.sourceIds,
    level: lesson.level,
    quiz: lesson.quiz || null,
    savedAt: lesson.savedAt,
    createdAt: lesson.createdAt,
  });
});

// Delete a saved lesson. The in-memory cache is untouched (it'll evict
// on its own when something else gets added).
app.delete("/api/saved-lessons/:lessonId", async (req, res) => {
  try {
    const ok = await lessonStore.delete(req.params.lessonId);
    res.json({ ok });
  } catch (err) {
    res.status(500).json({ error: String(err?.message ?? err) });
  }
});

// ---------- /lessons/:lessonId/visuals/paragraph-NN.js ----------
app.get(
  "/lessons/:lessonId/visuals/paragraph-:idx.js",
  (req, res) => {
    const { lessonId, idx } = req.params;
    const lesson = lessons.get(lessonId);
    if (!lesson) {
      res.status(404).type("text/plain").send("// lesson not found");
      return;
    }
    const i = Number.parseInt(idx, 10);
    if (!Number.isInteger(i) || i < 0) {
      res.status(404).type("text/plain").send("// bad index");
      return;
    }
    const code = lesson.visuals.get(i);
    if (!code) {
      res.status(404).type("text/plain").send("// visual not found");
      return;
    }
    res
      .set("Content-Type", "application/javascript; charset=utf-8")
      .set("Cache-Control", "no-store")
      .send(code);
  },
);

const server = http.createServer(app);
const wss = new WebSocketServer({ server, path: "/ws" });

// The WS path is /ws. The query string opts in to live mode:
//   /ws            → half-duplex paragraph reader (default)
//   /ws?mode=live  → full-live conversational tutoring (automatic VAD on,
//                    tools enabled, system instruction with lesson context,
//                    waits for a `live_init` message before opening Gemini)
wss.on("connection", async (clientWs, req) => {
  liveClients.add(clientWs);
  clientWs.on("close", () => {
    liveClients.delete(clientWs);
  });

  if (!API_KEY) {
    clientWs.send(
      JSON.stringify({
        type: "error",
        message: "Server has no GEMINI_API_KEY configured.",
      }),
    );
    clientWs.close(1011, "no api key");
    return;
  }

  // Parse the mode query param off the incoming HTTP upgrade URL.
  let mode = "halfduplex";
  try {
    const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
    if (url.searchParams.get("mode") === "live") mode = "live";
  } catch {
    /* ignore — fall back to default */
  }

  const ai = new GoogleGenAI({ apiKey: API_KEY });
  let liveSession = null;
  // Buffer messages that arrive from the browser before the live session is
  // fully open. Without this we can drop the very first sendActivityStart.
  const pending = [];
  let sessionReady = false;

  const safeSendToClient = (obj) => {
    if (clientWs.readyState === clientWs.OPEN) {
      clientWs.send(JSON.stringify(obj));
    }
  };

  // -----------------------------------------------------------------
  // Common callbacks (used by both half-duplex and live configs).
  // -----------------------------------------------------------------
  const sessionCallbacks = {
    onopen: () => {
      sessionReady = true;
      safeSendToClient({ type: "live_open", mode });
      for (const m of pending.splice(0)) handleClientMessage(m);
    },
    onmessage: (msg) => {
      // Forward Gemini messages verbatim. The browser decodes
      // serverContent.modelTurn.parts[*].inlineData (audio chunks),
      // turnComplete, AND in live mode also `toolCall.functionCalls`.
      safeSendToClient({ type: "gemini", payload: msg });
    },
    onerror: (err) => {
      safeSendToClient({
        type: "error",
        message: String(err?.message ?? err),
      });
    },
    onclose: (ev) => {
      safeSendToClient({
        type: "live_close",
        reason: ev?.reason ?? "closed",
      });
      if (clientWs.readyState === clientWs.OPEN) clientWs.close();
    },
  };

  // -----------------------------------------------------------------
  // Half-duplex bring-up: open the Live session immediately with the
  // existing config. No live_init handshake needed.
  // -----------------------------------------------------------------
  async function openHalfDuplexSession() {
    try {
      liveSession = await ai.live.connect({
        model: LIVE_MODEL,
        config: {
          responseModalities: [Modality.AUDIO],
          // Manual turn signaling — server controls when the user "turn"
          // begins/ends so the half-duplex contract is enforced end-to-end.
          realtimeInputConfig: {
            automaticActivityDetection: { disabled: true },
          },
          // Side-stream transcript of the model's own audio output. The
          // frontend accumulates these chunks during SPEAKING and uses them
          // to compute resume-after-question slice points. See app.js +
          // frontend/resume-slice.js.
          outputAudioTranscription: {},
        },
        callbacks: sessionCallbacks,
      });
    } catch (err) {
      safeSendToClient({
        type: "error",
        message: `Failed to open Gemini Live session: ${err?.message ?? err}`,
      });
      clientWs.close(1011, "live connect failed");
    }
  }

  // -----------------------------------------------------------------
  // Live bring-up: wait for the first message — must be a `live_init`
  // carrying { lessonId, startIndex } — pull the lesson from the in-
  // memory cache, build a system instruction from it, then connect with
  // tools + automatic VAD enabled.
  // -----------------------------------------------------------------
  async function openLiveSession(initPayload) {
    const lessonId = String(initPayload?.lessonId || "");
    const lesson = lessons.get(lessonId);
    if (!lesson) {
      safeSendToClient({
        type: "error",
        message: `Lesson ${JSON.stringify(lessonId)} is not in memory. Build or load a lesson before going live.`,
      });
      clientWs.close(1011, "no lesson");
      return;
    }
    const startIndex = Number.isInteger(initPayload?.startIndex)
      ? initPayload.startIndex
      : 0;
    const systemInstruction = buildLiveSystemInstruction({
      topic: lesson.topic,
      paragraphs: lesson.paragraphs,
      sourceIds: lesson.sourceIds,
      level: lesson.level,
      startIndex,
      quiz: lesson.quiz || null,
    });
    try {
      liveSession = await ai.live.connect({
        model: LIVE_MODEL,
        config: {
          responseModalities: [Modality.AUDIO],
          // Automatic VAD on — the model decides when to speak/listen
          // based on detected user voice activity. The browser sends a
          // continuous audio stream; no manual activityStart/End needed.
          realtimeInputConfig: {
            automaticActivityDetection: {},
          },
          outputAudioTranscription: {},
          inputAudioTranscription: {},
          tools: [{ functionDeclarations: LIVE_TOOL_DECLARATIONS }],
          systemInstruction: {
            parts: [{ text: systemInstruction }],
          },
        },
        callbacks: sessionCallbacks,
      });
    } catch (err) {
      safeSendToClient({
        type: "error",
        message: `Failed to open Gemini Live session (live mode): ${err?.message ?? err}`,
      });
      clientWs.close(1011, "live connect failed");
    }
  }

  if (mode === "halfduplex") {
    await openHalfDuplexSession();
  }
  // In live mode we don't connect yet — wait for live_init below.

  function handleClientMessage(parsed) {
    if (!liveSession) return;
    try {
      switch (parsed.type) {
        case "tts_request":
          // Half-duplex only: paragraph text for the model to read aloud.
          // See the README + protocol doc for why this goes through
          // sendRealtimeInput rather than sendClientContent.
          liveSession.sendRealtimeInput({ text: parsed.text });
          break;
        case "activity_start":
          liveSession.sendRealtimeInput({ activityStart: {} });
          break;
        case "activity_end":
          liveSession.sendRealtimeInput({ activityEnd: {} });
          break;
        case "audio_chunk":
          // Browser sends 16-bit PCM little-endian @ 16 kHz, base64 encoded.
          liveSession.sendRealtimeInput({
            audio: {
              data: parsed.data,
              mimeType: "audio/pcm;rate=16000",
            },
          });
          break;
        case "tool_response": {
          // Live mode only. Browser executed a function call and is
          // returning the result so the model can continue talking.
          // `id` and `name` come from the original toolCall; `response`
          // is whatever the browser-side handler returned.
          liveSession.sendToolResponse({
            functionResponses: [
              {
                id: parsed.id,
                name: parsed.name,
                response: parsed.response ?? {},
              },
            ],
          });
          break;
        }
        default:
          safeSendToClient({
            type: "error",
            message: `Unknown message type: ${parsed.type}`,
          });
      }
    } catch (err) {
      safeSendToClient({
        type: "error",
        message: `Relay error: ${err?.message ?? err}`,
      });
    }
  }

  clientWs.on("message", (raw) => {
    let parsed;
    try {
      parsed = JSON.parse(raw.toString());
    } catch {
      safeSendToClient({ type: "error", message: "Invalid JSON" });
      return;
    }

    // Live-mode handshake: the FIRST message must be `live_init`. Once
    // received, we open the Gemini session and the regular handling
    // path takes over.
    if (mode === "live" && !liveSession) {
      if (parsed.type === "live_init") {
        openLiveSession(parsed);
      } else {
        safeSendToClient({
          type: "error",
          message:
            "live mode requires `live_init` as the first message; got " +
            JSON.stringify(parsed.type),
        });
      }
      return;
    }

    if (!sessionReady) {
      pending.push(parsed);
      return;
    }
    handleClientMessage(parsed);
  });

  clientWs.on("close", () => {
    try {
      liveSession?.close?.();
    } catch {
      /* ignore */
    }
  });
});

server.listen(PORT, () => {
  console.log(`[server] http://localhost:${PORT}`);
  console.log(`[server] live model: ${LIVE_MODEL}`);
  console.log(`[server] lesson model: ${DEFAULT_LESSON_MODEL}`);
  console.log(`[server] visual model: ${DEFAULT_VISUAL_MODEL}`);
});

// Exported for tests that want to poke at the cache without spinning HTTP.
export { lessons, MAX_LESSONS, evictIfNeeded };
