// frontend/paper-capture.js
//
// "Look at my paper" tool: lets the live model take a still of the
// student's handwritten work from an overhead USB camera.
//
// The tool is declared once here in a provider-neutral shape and
// converted for each backend:
//   * Gemini Live: the server declares it (python_backend/live_tools.py
//     mirrors PAPER_TOOL). On a call, the browser sends the JPEG as a
//     `paper_frame` (server forwards it as a realtime video frame), then
//     the usual `tool_response`.
//   * OpenAI Realtime: add openaiPaperTool() to session.update's `tools`,
//     and answer a call with the events from openaiPaperResponseEvents().
//
// Camera access and canvas work need a browser; everything else in this
// module is pure so tests can pin the shapes.

export const PAPER_TOOL_NAME = "lookAtPaper";

export const PAPER_TOOL = Object.freeze({
  name: PAPER_TOOL_NAME,
  description:
    "Take a photo of the student's paper with the overhead camera and look " +
    "at it. Use whenever you need to see their handwritten work: when they " +
    "say 'look at this', 'is this right?', 'I'm stuck here', or when they " +
    "finish a step. The photo arrives right after this call returns; read " +
    "it carefully before responding.",
  parameters: {
    type: "object",
    properties: {
      reason: {
        type: "string",
        description: "Short note on what you are checking, e.g. 'step 2 of problem 4'.",
      },
    },
  },
});

// OpenAI Realtime `session.update` tool entry.
export function openaiPaperTool() {
  return { type: "function", ...structuredClone(PAPER_TOOL) };
}

// Gemini expects the long side at about 768 px; a little more keeps
// pencil strokes legible after the server-side downscale.
export const DEFAULT_MAX_SIDE = 1024;
export const DEFAULT_JPEG_QUALITY = 0.85;

// Fit (w, h) into maxSide on the long edge, never upscaling.
export function fitWithin(width, height, maxSide = DEFAULT_MAX_SIDE) {
  if (!(width > 0) || !(height > 0)) return { width: 0, height: 0 };
  const scale = Math.min(1, maxSide / Math.max(width, height));
  return { width: Math.round(width * scale), height: Math.round(height * scale) };
}

// Turn a fractional crop { x, y, w, h } (0..1 of the frame) into pixel
// coordinates, clamped to the frame. Lets the 3D-printed rig crop out
// the desk around the page without any per-frame vision work.
export function cropRect(frameWidth, frameHeight, crop) {
  const c = crop ?? { x: 0, y: 0, w: 1, h: 1 };
  const clamp = (v) => Math.min(1, Math.max(0, Number(v) || 0));
  const x0 = clamp(c.x);
  const y0 = clamp(c.y);
  const x1 = clamp(x0 + (c.w ?? 1 - x0));
  const y1 = clamp(y0 + (c.h ?? 1 - y0));
  return {
    sx: Math.round(x0 * frameWidth),
    sy: Math.round(y0 * frameHeight),
    sw: Math.max(1, Math.round((x1 - x0) * frameWidth)),
    sh: Math.max(1, Math.round((y1 - y0) * frameHeight)),
  };
}

// Pick the overhead camera from enumerateDevices() output. An explicit
// deviceId or label match wins; otherwise prefer anything that doesn't
// look like the laptop/tablet's built-in camera.
const BUILT_IN = /facetime|built-?in|integrated|front|back camera|rear camera|isight/i;

export function pickPaperCamera(devices, { deviceId, labelMatch } = {}) {
  const cams = (devices || []).filter((d) => d && d.kind === "videoinput");
  if (!cams.length) return null;
  if (deviceId) {
    const exact = cams.find((d) => d.deviceId === deviceId);
    if (exact) return exact;
  }
  if (labelMatch) {
    const needle = String(labelMatch).toLowerCase();
    const byLabel = cams.find((d) => (d.label || "").toLowerCase().includes(needle));
    if (byLabel) return byLabel;
  }
  return cams.find((d) => d.label && !BUILT_IN.test(d.label)) ?? cams[0];
}

// Strip a data URL down to its base64 payload.
export function dataUrlToBase64(dataUrl) {
  const i = String(dataUrl).indexOf(",");
  return i >= 0 ? dataUrl.slice(i + 1) : "";
}

// Function response for either provider. Kept small: the image itself
// travels separately because neither Live API reliably accepts images
// inside a function result.
export function paperToolResult(call, snap) {
  if (!snap) {
    return {
      ok: false,
      error: "No paper camera is connected. Ask the student to describe their work or hold it up.",
    };
  }
  return {
    ok: true,
    width: snap.width,
    height: snap.height,
    note: "Photo of the student's paper sent as the next image input.",
    reason: call?.args?.reason ?? null,
  };
}

// Gemini Live tool_response payload (same shape as navigationToolResponse).
export function geminiPaperToolResponse(call, snap) {
  return { id: call.id, name: call.name, response: paperToolResult(call, snap) };
}

// OpenAI Realtime client events answering a lookAtPaper call: the
// function output, the photo as a user image item, then a nudge to
// respond. Send them in order over the data channel or WebSocket.
export function openaiPaperResponseEvents(callId, snap) {
  const events = [
    {
      type: "conversation.item.create",
      item: {
        type: "function_call_output",
        call_id: callId,
        output: JSON.stringify(paperToolResult(null, snap)),
      },
    },
  ];
  if (snap) {
    events.push({
      type: "conversation.item.create",
      item: {
        type: "message",
        role: "user",
        content: [{ type: "input_image", image_url: `data:image/jpeg;base64,${snap.base64}` }],
      },
    });
  }
  events.push({ type: "response.create" });
  return events;
}

// ---------- Browser-only below ----------

// Owns the overhead camera stream and a hidden <video> to grab stills
// from. open() asks for camera permission, so call it from a user
// gesture (e.g. "Go live") rather than mid-conversation.
export class PaperCamera {
  constructor({ deviceId, labelMatch, crop, maxSide, quality, preview } = {}) {
    this.opts = { deviceId, labelMatch };
    this.crop = crop ?? null;
    this.maxSide = maxSide ?? DEFAULT_MAX_SIDE;
    this.quality = quality ?? DEFAULT_JPEG_QUALITY;
    this.preview = preview ?? null; // optional <img> showing the last snap
    this.stream = null;
    this.video = null;
    this.label = null;
  }

  get isOpen() {
    return !!this.stream;
  }

  async open() {
    if (this.stream) return this.label;
    const md = navigator.mediaDevices;
    // Labels are blank until the page has camera permission, so ask once
    // with any camera, then pick the overhead one and reopen if needed.
    let stream = await md.getUserMedia({ video: true, audio: false });
    const choice = pickPaperCamera(await md.enumerateDevices(), this.opts);
    const current = stream.getVideoTracks()[0]?.getSettings?.().deviceId;
    if (choice && choice.deviceId && choice.deviceId !== current) {
      stream.getTracks().forEach((t) => t.stop());
      stream = await md.getUserMedia({
        video: {
          deviceId: { exact: choice.deviceId },
          width: { ideal: 1920 },
          height: { ideal: 1080 },
        },
        audio: false,
      });
    }
    const video = document.createElement("video");
    video.muted = true;
    video.playsInline = true;
    video.srcObject = stream;
    await video.play();
    this.stream = stream;
    this.video = video;
    this.label = choice?.label || stream.getVideoTracks()[0]?.label || "camera";
    return this.label;
  }

  // Grab one still. Returns { base64, width, height } or null if the
  // camera isn't open or hasn't produced a frame yet.
  snap() {
    const v = this.video;
    if (!v || !v.videoWidth) return null;
    const { sx, sy, sw, sh } = cropRect(v.videoWidth, v.videoHeight, this.crop);
    const { width, height } = fitWithin(sw, sh, this.maxSide);
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    canvas.getContext("2d").drawImage(v, sx, sy, sw, sh, 0, 0, width, height);
    const dataUrl = canvas.toDataURL("image/jpeg", this.quality);
    if (this.preview) this.preview.src = dataUrl;
    return { base64: dataUrlToBase64(dataUrl), width, height };
  }

  close() {
    this.stream?.getTracks().forEach((t) => t.stop());
    if (this.video) this.video.srcObject = null;
    this.stream = null;
    this.video = null;
  }
}
