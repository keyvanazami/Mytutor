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
import { gatherSources } from "./research.js";
import { synthesizeLesson, DEFAULT_LESSON_MODEL } from "./lesson.js";
import {
  generateVisualModule,
  DEFAULT_VISUAL_MODEL,
} from "./visual-generator.js";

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
  try {
    const sources = await gatherSources(q);
    res.json({ query: q, ...sources });
  } catch (err) {
    res.status(500).json({ error: String(err?.message ?? err) });
  }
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

  const lessonId = newLessonId();
  const ai = new GoogleGenAI({ apiKey: API_KEY });

  try {
    broadcastProgress("research", `Searching Wikipedia and arXiv for "${topic}"…`, {
      lessonId,
    });
    const sources = await gatherSources(topic);
    const wikiCount = sources.wikipedia.length;
    const arxivCount = sources.arxiv.length;
    broadcastProgress(
      "research_done",
      `Found ${wikiCount} Wikipedia and ${arxivCount} arXiv source(s).`,
      { lessonId },
    );

    broadcastProgress(
      "synthesize",
      "Synthesizing 5 paragraphs from sources…",
      { lessonId },
    );
    const lesson = await synthesizeLesson(ai, topic, sources);
    broadcastProgress("synthesize_done", "Paragraphs ready.", { lessonId });

    // Generate visuals for all 5 paragraphs in parallel.
    broadcastProgress(
      "visuals",
      `Generating ${lesson.paragraphs.length} interactive visuals in parallel…`,
      { lessonId },
    );
    let completed = 0;
    const visualPromises = lesson.paragraphs.map(async (p, i) => {
      // Paragraphs are now `{ text, bullets }` objects from the synthesizer.
      // The visual module is grounded in the full paragraph text (more
      // signal than the bullet summary), but we tolerate the legacy
      // bare-string shape just in case.
      const text = typeof p === "string" ? p : (p && p.text) || "";
      const code = await generateVisualModule(ai, text, DEFAULT_VISUAL_MODEL);
      completed += 1;
      broadcastProgress(
        "visual_done",
        `Generated visual ${completed} of ${lesson.paragraphs.length}.`,
        { lessonId, index: i, completed, total: lesson.paragraphs.length },
      );
      return code;
    });
    const visualsArr = await Promise.all(visualPromises);

    const visuals = new Map();
    visualsArr.forEach((code, i) => visuals.set(i, code));

    lessons.set(lessonId, {
      topic: lesson.topic,
      paragraphs: lesson.paragraphs,
      sources: lesson.sources,
      visuals,
      createdAt: Date.now(),
    });
    evictIfNeeded();

    broadcastProgress("done", "Lesson ready.", { lessonId });

    res.json({
      lessonId,
      topic: lesson.topic,
      paragraphs: lesson.paragraphs,
      sources: lesson.sources,
      model: lesson.model,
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

wss.on("connection", async (clientWs) => {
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

  try {
    liveSession = await ai.live.connect({
      model: LIVE_MODEL,
      config: {
        responseModalities: [Modality.AUDIO],
        // Manual turn signaling — see README and state-machine comments. The
        // server controls when the user "turn" begins/ends so the half-duplex
        // contract is enforced end-to-end.
        realtimeInputConfig: {
          automaticActivityDetection: { disabled: true },
        },
        // Side-stream transcript of the model's own audio output. The frontend
        // accumulates these chunks during SPEAKING and uses them to compute
        // where to resume the paragraph after a raise-hand → Q&A round-trip.
        // See frontend/resume-slice.js + the resume logic in app.js.
        outputAudioTranscription: {},
      },
      callbacks: {
        onopen: () => {
          sessionReady = true;
          safeSendToClient({ type: "live_open" });
          for (const m of pending.splice(0)) handleClientMessage(m);
        },
        onmessage: (msg) => {
          // Forward Gemini messages verbatim. The browser knows how to decode
          // serverContent.modelTurn.parts[*].inlineData (audio chunks) and
          // turnComplete signals.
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
      },
    });
  } catch (err) {
    safeSendToClient({
      type: "error",
      message: `Failed to open Gemini Live session: ${err?.message ?? err}`,
    });
    clientWs.close(1011, "live connect failed");
    return;
  }

  function handleClientMessage(parsed) {
    if (!liveSession) return;
    try {
      switch (parsed.type) {
        case "tts_request": {
          // Send the paragraph text for the model to read aloud.
          //
          // For gemini-3.1-flash-live-preview, sendClientContent is restricted
          // to seeding initial history only (any post-open use → "Precondition
          // check failed"). All real-time text must go through
          // sendRealtimeInput({ text }), which the server treats as a complete
          // user turn and responds with audio. See:
          //   https://ai.google.dev/gemini-api/docs/live-api/capabilities
          //
          // The 2.5 native-audio family ALSO accepts this form, so we use it
          // unconditionally to support both model generations.
          liveSession.sendRealtimeInput({ text: parsed.text });
          break;
        }
        case "activity_start":
          liveSession.sendRealtimeInput({ activityStart: {} });
          break;
        case "activity_end":
          liveSession.sendRealtimeInput({ activityEnd: {} });
          break;
        case "audio_chunk": {
          // Browser sends 16-bit PCM little-endian @ 16 kHz, base64 encoded.
          liveSession.sendRealtimeInput({
            audio: {
              data: parsed.data,
              mimeType: "audio/pcm;rate=16000",
            },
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
