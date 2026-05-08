// backend/server.js
//
// Single-file Express + ws server. Two responsibilities:
//   1. Serve the static frontend from /frontend.
//   2. Accept browser WebSocket connections at /ws and relay them to a fresh
//      Gemini Live session, so the API key never leaves the server.
//
// The relay is intentionally thin: messages from the browser are decoded as
// JSON and dispatched to typed methods on the live session
// (sendRealtimeInput / sendActivityStart / sendActivityEnd), and messages from
// Gemini are forwarded to the browser as JSON. This keeps the wire schema
// readable and the server stateless beyond a per-connection live session.

import "dotenv/config";
import express from "express";
import { WebSocketServer } from "ws";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { GoogleGenAI, Modality } from "@google/genai";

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
    "[server] WARNING: GEMINI_API_KEY is not set. /ws connections will be rejected.",
  );
}

// Currently published Flash Live model that supports native audio dialog.
// Override via env if the user wants to pin a different revision.
const LIVE_MODEL =
  process.env.GEMINI_LIVE_MODEL ||
  "gemini-2.5-flash-preview-native-audio-dialog";

const app = express();
app.use(express.json());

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

const server = http.createServer(app);
const wss = new WebSocketServer({ server, path: "/ws" });

wss.on("connection", async (clientWs) => {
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
});
