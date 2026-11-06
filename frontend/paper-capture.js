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

import {
  DETECT_SIDE,
  ORIENT_SIDE,
  PageOrienter,
  PageTracker,
  detectPage,
  marginOrientation,
  quadSize,
  rgbaToGrey,
  smallSize,
  textOrientation,
} from "./page-detect.js";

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

// Sharper copy for the server's page reader (python_backend/paper_reader.py).
// The live model looks at photos at low resolution; a full vision call on
// this copy reads the exact digits and signs and hands the tutor text.
export const READ_MAX_SIDE = 2048;
// Long side of the live page view (the "Your page" pane, a couple of
// frames a second). Small enough to straighten in a few tens of ms.
export const LIVE_MAX_SIDE = 768;

// Stretch contrast so the paper is near white and pencil near black.
// Cheap cameras (and night-vision boards in B/W mode) give grey, washed
// out pages. Levels come from the brightness histogram: `low` of pixels
// end up black, `high` sets the white point. The same stretch goes on
// every channel so colours keep their hue. Edits RGBA `data` in place;
// returns { lo, hi }, or null when the image is already contrasty or
// flat (a blank or covered lens) and is left alone.
export function autoLevels(data, { low = 0.01, high = 0.9, minRange = 48, maxRange = 230 } = {}) {
  const n = data.length >> 2;
  if (!n) return null;
  const hist = new Uint32Array(256);
  for (let i = 0; i < data.length; i += 4) {
    hist[(data[i] * 77 + data[i + 1] * 150 + data[i + 2] * 29) >> 8] += 1;
  }
  const level = (frac) => {
    const target = frac * n;
    let acc = 0;
    for (let v = 0; v < 256; v++) {
      acc += hist[v];
      if (acc > target) return v;
    }
    return 255;
  };
  const lo = level(low);
  const hi = level(high);
  const range = hi - lo;
  if (range < minRange || range > maxRange) return null;
  const lut = new Uint8ClampedArray(256);
  for (let v = 0; v < 256; v++) lut[v] = ((v - lo) * 255) / range;
  for (let i = 0; i < data.length; i += 4) {
    data[i] = lut[data[i]];
    data[i + 1] = lut[data[i + 1]];
    data[i + 2] = lut[data[i + 2]];
  }
  return { lo, hi };
}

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

// Page corners for a slanted camera (the iPad mirror clip), as fractions
// of the raw frame: "x1,y1,x2,y2,x3,y3,x4,y4" for the page's top-left,
// top-right, bottom-right and bottom-left. Because the corners name the
// page's own corners, the warp also undoes the mirror's left-right flip.
export function parseCorners(raw) {
  const n = String(raw || "").split(",").map(Number);
  if (n.length !== 8 || n.some((v) => !Number.isFinite(v))) return null;
  return [0, 2, 4, 6].map((i) => ({ x: n[i], y: n[i + 1] }));
}

export function formatCorners(corners) {
  return corners.map((p) => `${p.x.toFixed(3)},${p.y.toFixed(3)}`).join(",");
}

// 3x3 homography (row-major, h[8] = 1) taking each from[i] to to[i].
// Solves the usual 8x8 system with Gaussian elimination.
export function homography(from, to) {
  const A = [];
  const b = [];
  for (let i = 0; i < 4; i++) {
    const { x, y } = from[i];
    const { x: u, y: v } = to[i];
    A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]);
    b.push(u);
    A.push([0, 0, 0, x, y, 1, -v * x, -v * y]);
    b.push(v);
  }
  for (let c = 0; c < 8; c++) {
    let piv = c;
    for (let r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[piv][c])) piv = r;
    if (Math.abs(A[piv][c]) < 1e-12) return null;
    [A[c], A[piv]] = [A[piv], A[c]];
    [b[c], b[piv]] = [b[piv], b[c]];
    for (let r = 0; r < 8; r++) {
      if (r === c) continue;
      const f = A[r][c] / A[c][c];
      if (!f) continue;
      for (let k = c; k < 8; k++) A[r][k] -= f * A[c][k];
      b[r] -= f * b[c];
    }
  }
  return [...b.map((v, i) => v / A[i][i]), 1];
}

export function applyHomography(h, x, y) {
  const w = h[6] * x + h[7] * y + h[8];
  return { x: (h[0] * x + h[1] * y + h[2]) / w, y: (h[3] * x + h[4] * y + h[5]) / w };
}

// Output size for a flattened page: long side maxSide, short side from
// the page's height/width ratio (letter 11/8.5).
export const LETTER_ASPECT = 11 / 8.5;

export function pageSize(maxSide = DEFAULT_MAX_SIDE, aspect = LETTER_ASPECT) {
  return aspect >= 1
    ? { width: Math.round(maxSide / aspect), height: maxSide }
    : { width: maxSide, height: Math.round(maxSide * aspect) };
}

// Flatten the page: for every output pixel, look up where it sits in the
// source frame and sample it bilinearly. `src` is ImageData-shaped
// ({ data, width, height }, RGBA); corners are in source pixels.
export function warpPage(src, corners, width, height) {
  const out = new Uint8ClampedArray(width * height * 4);
  const h = homography(
    [
      { x: 0, y: 0 },
      { x: width, y: 0 },
      { x: width, y: height },
      { x: 0, y: height },
    ],
    corners,
  );
  if (!h) return out;
  const { data, width: sw, height: sh } = src;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const p = applyHomography(h, x + 0.5, y + 0.5);
      const o = (y * width + x) * 4;
      // Off the photo (a page that runs out of view): blank paper.
      if (p.x < -1 || p.y < -1 || p.x > sw + 1 || p.y > sh + 1) {
        out[o] = out[o + 1] = out[o + 2] = out[o + 3] = 255;
        continue;
      }
      const fx = Math.min(sw - 1, Math.max(0, p.x - 0.5));
      const fy = Math.min(sh - 1, Math.max(0, p.y - 0.5));
      const x0 = Math.floor(fx);
      const y0 = Math.floor(fy);
      const x1 = Math.min(sw - 1, x0 + 1);
      const y1 = Math.min(sh - 1, y0 + 1);
      const ax = fx - x0;
      const ay = fy - y0;
      for (let c = 0; c < 4; c++) {
        const top = data[(y0 * sw + x0) * 4 + c] * (1 - ax) + data[(y0 * sw + x1) * 4 + c] * ax;
        const bot = data[(y1 * sw + x0) * 4 + c] * (1 - ax) + data[(y1 * sw + x1) * 4 + c] * ax;
        out[o + c] = top * (1 - ay) + bot * ay;
      }
    }
  }
  return out;
}

// Pick the overhead camera from enumerateDevices() output. An explicit
// deviceId or label match wins; otherwise prefer anything that doesn't
// look like the laptop/tablet's built-in camera.
// Newer Macs call theirs "MacBook Pro Camera"; Continuity Camera adds the
// iPhone ("iPhone Camera", "Desk View Camera").
const BUILT_IN =
  /facetime|built-?in|integrated|front|back camera|rear camera|isight|macbook|imac|studio display|iphone|ipad|desk view|continuity/i;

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


function cameraConstraints(deviceId) {
  return {
    video: { deviceId: { exact: deviceId }, width: { ideal: 1920 }, height: { ideal: 1080 } },
    audio: false,
  };
}

// Cameras for the Debug panel picker: [{ deviceId, label }]. Labels are
// blank until the page has had camera permission once.
export async function listPaperCameras() {
  const devices = (await navigator.mediaDevices?.enumerateDevices?.()) ?? [];
  return devices
    .filter((d) => d.kind === "videoinput")
    .map((d, i) => ({ deviceId: d.deviceId, label: d.label || `Camera ${i + 1}` }));
}

function enhanceCanvas(canvas) {
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  const img = ctx.getImageData(0, 0, canvas.width, canvas.height);
  if (autoLevels(img.data)) ctx.putImageData(img, 0, 0);
}

// Clockwise turn by 0/90/180/270.
function rotateCanvas(src, turn) {
  const t = ((turn % 360) + 360) % 360;
  if (!t) return src;
  const canvas = document.createElement("canvas");
  canvas.width = t === 180 ? src.width : src.height;
  canvas.height = t === 180 ? src.height : src.width;
  const ctx = canvas.getContext("2d");
  ctx.translate(canvas.width / 2, canvas.height / 2);
  ctx.rotate((t * Math.PI) / 180);
  ctx.drawImage(src, -src.width / 2, -src.height / 2);
  return canvas;
}

function scaledCanvas(src, maxSide, copy = false) {
  const { width, height } = fitWithin(src.width, src.height, maxSide);
  if (!copy && width === src.width && height === src.height) return src;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(src, 0, 0, width, height);
  return canvas;
}

function greyOf(canvas, side) {
  const { width, height } = smallSize(canvas.width, canvas.height, side);
  const small = document.createElement("canvas");
  small.width = width;
  small.height = height;
  const ctx = small.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(canvas, 0, 0, width, height);
  const rgba = ctx.getImageData(0, 0, width, height).data;
  return { grey: rgbaToGrey(rgba, width, height), rgba, width, height };
}

// Look for the page in `frame` (a canvas of the camera's view) and
// flatten it. Returns { base, found, reason }: base is the flattened page
// (long side up to `side`, never more pixels than the camera has on it),
// or the whole frame when no page-shaped outline turns up. With a
// tracker (a PageTracker) the outline is held steady across frames: this
// frame's own outline is only used once it has shown up a few frames in
// a row, so the live view doesn't jump about.
export function findAndFlattenPage(frame, side, { tracker = null } = {}) {
  const small = greyOf(frame, DETECT_SIDE);
  const hit = detectPage(small.grey, small.width, small.height);
  const k = frame.width / small.width;
  let corners = hit.corners && !hit.fills ? hit.corners.map((p) => ({ x: p.x * k, y: p.y * k })) : null;
  let reason = corners
    ? `page ${Math.round(hit.area * 100)}% of photo${hit.clipped ? ", part in view" : ""}`
    : hit.corners
      ? "page fills the photo"
      : `no page outline (${hit.reason})`;
  if (tracker) {
    const t = tracker.update(corners, Math.hypot(frame.width, frame.height));
    if (t.held) reason = corners ? `held outline (this frame: ${reason})` : `held outline (${reason})`;
    corners = t.corners;
  }
  if (!corners) {
    return { base: scaledCanvas(frame, side), found: false, reason, hit };
  }
  const q = quadSize(corners);
  const { width, height } = fitWithin(Math.round(q.width), Math.round(q.height), side);
  const base = document.createElement("canvas");
  base.width = width;
  base.height = height;
  const src = frame.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, frame.width, frame.height);
  base.getContext("2d").putImageData(new ImageData(warpPage(src, corners, width, height), width, height), 0, 0);
  return { base, found: true, reason, hit, corners };
}

// Turn a flattened page upright with `orienter` (a PageOrienter). With
// peek, an orienter that already knows the page's turn is not asked
// again: the live view runs a couple of times a second and a hand over
// the page must not flip it. Photos for the tutor still update it.
// corners are the page corners the flattening used (null for a plain
// photo or the manual mirror clip), so a page twisted on the desk keeps
// its facing.
// read: false skips the orientation check outright (the live view
// rate-limits it while the turn is still unsettled).
export function turnUpright(base, orienter, { peek = false, corners = null, read = true } = {}) {
  orienter.align(corners);
  if (orienter.locked || (peek && (orienter.trusted || !read))) {
    return { canvas: rotateCanvas(base, orienter.turn), turn: orienter.turn, reading: null };
  }
  const small = greyOf(base, ORIENT_SIDE);
  // A ruled page's red margin line beats the writing cues (which can't
  // always tell up from down, e.g. centred maths).
  const margin = marginOrientation(small.rgba, small.width, small.height);
  const reading = margin.turn != null ? margin : textOrientation(small.grey, small.width, small.height);
  const turn = orienter.update(reading);
  return { canvas: rotateCanvas(base, turn), turn, reading };
}

// Owns the overhead camera stream and a hidden <video> to grab stills
// from. open() asks for camera permission, so call it from a user
// gesture (e.g. "Go live") rather than mid-conversation.
export class PaperCamera {
  constructor({
    deviceId,
    labelMatch,
    crop,
    corners,
    flip,
    rotate180,
    straighten,
    maxSide,
    readSide,
    enhance,
    quality,
    preview,
  } = {}) {
    this.opts = { deviceId, labelMatch };
    this.crop = crop ?? null;
    // corners (see parseCorners) flatten a slanted, mirrored view; flip
    // just mirrors left-right when the view is already top-down.
    this.corners = corners ?? null;
    this.flip = !!flip;
    // A camera mounted facing the student sees the page upside down;
    // models read upright handwriting much better.
    this._rotate180 = !!rotate180;
    // Scan-app style: find the page in the photo, flatten it and turn it
    // so the writing reads upright (page-detect.js). Falls back to the
    // plain photo when no page-shaped outline is found.
    this.straighten = straighten ?? true;
    this.orienter = new PageOrienter({ turn: this._rotate180 ? 180 : 0 });
    this.lastPage = null; // { found, reason, turn, locked } for the debug panel
    // Holds the page outline steady between frames (live view and photos
    // alike), and how often the live view may check which way is up
    // while that is still unsettled.
    this.tracker = new PageTracker();
    this.liveReadMs = 2000;
    this.liveReadAt = -Infinity;
    this.maxSide = maxSide ?? DEFAULT_MAX_SIDE;
    // 0 turns the sharper reading copy off.
    this.readSide = readSide ?? READ_MAX_SIDE;
    this.enhance = enhance ?? true;
    this.quality = quality ?? DEFAULT_JPEG_QUALITY;
    this.preview = preview ?? null; // optional <img> showing the last snap
    this.stream = null;
    // Bumped by close(): an open() still waiting for the camera when the
    // session stops lets its stream go instead of leaving the camera on.
    this.openEpoch = 0;
    this.video = null;
    this.label = null;
  }

  get isOpen() {
    return !!this.stream;
  }

  // Point at a specific camera (from listPaperCameras). Takes effect on
  // the next open(); close() first to switch a running camera.
  setDevice(deviceId) {
    this.opts = { ...this.opts, deviceId: deviceId || undefined };
  }

  async open() {
    if (this.stream) return this.label;
    const epoch = this.openEpoch;
    const md = navigator.mediaDevices;
    // Labels are blank until the page has camera permission. With
    // permission already granted, pick first so the laptop's own camera
    // never switches on. Otherwise ask once with any camera, then pick
    // the overhead one and reopen if needed.
    let devices = await md.enumerateDevices();
    let choice = devices.some((d) => d.kind === "videoinput" && d.label)
      ? pickPaperCamera(devices, this.opts)
      : null;
    let stream = choice?.deviceId
      ? await md.getUserMedia(cameraConstraints(choice.deviceId)).catch(() => null)
      : null;
    if (!stream) {
      stream = await md.getUserMedia({ video: true, audio: false });
      choice = pickPaperCamera(await md.enumerateDevices(), this.opts);
      const current = stream.getVideoTracks()[0]?.getSettings?.().deviceId;
      if (choice && choice.deviceId && choice.deviceId !== current) {
        stream.getTracks().forEach((t) => t.stop());
        stream = await md.getUserMedia(cameraConstraints(choice.deviceId));
      }
    }
    const video = document.createElement("video");
    video.muted = true;
    video.playsInline = true;
    video.srcObject = stream;
    await video.play();
    // Closed while we waited (the mic was stopped), or another open()
    // got there first: let this stream go so the camera turns off.
    if (epoch !== this.openEpoch || this.stream) {
      stream.getTracks().forEach((t) => t.stop());
      video.srcObject = null;
      if (epoch === this.openEpoch) return this.label;
      throw new Error("camera closed");
    }
    this.stream = stream;
    this.video = video;
    this.label = choice?.label || stream.getVideoTracks()[0]?.label || "camera";
    return this.label;
  }

  // "Turn the photo upside down": the starting guess for which way is
  // up, and the whole answer when straightening is off.
  get rotate180() {
    return this._rotate180;
  }

  set rotate180(on) {
    this._rotate180 = !!on;
    if (!this.orienter.locked) this.orienter = new PageOrienter({ turn: on ? 180 : 0 });
  }

  // Pin the page's orientation (the pane's turn button); null unpins.
  lockTurn(turn) {
    if (turn == null) this.orienter = new PageOrienter({ turn: this._rotate180 ? 180 : 0 });
    else this.orienter.lock(turn);
  }

  // Grab one still. Returns { base64, width, height } or null if the
  // camera isn't open or hasn't produced a frame yet. When the camera
  // gives more pixels than maxSide, also `hires` (base64 JPEG up to
  // readSide) for the server's page reader.
  snap() {
    const v = this.video;
    if (!v || !v.videoWidth) return null;
    let page;
    if (this.straighten) {
      try {
        page = this.straightenFrame(v);
      } catch (err) {
        console.warn("page straightening failed", err);
      }
    }
    let grab;
    if (page) {
      grab = (side) => {
        // Always a fresh canvas: enhancing must not touch `page`, which
        // the second (sharper) grab reuses.
        const canvas = scaledCanvas(page, side, true);
        if (this.enhance) enhanceCanvas(canvas);
        return canvas;
      };
    } else {
      grab = (side) => {
        let canvas = this.corners ? this.flattenFrame(v, side) : this.cropFrame(v, side);
        if (this._rotate180) canvas = rotateCanvas(canvas, 180);
        if (this.enhance) enhanceCanvas(canvas);
        return canvas;
      };
    }
    const canvas = grab(this.maxSide);
    const dataUrl = canvas.toDataURL("image/jpeg", this.quality);
    if (this.preview) this.preview.src = dataUrl;
    const out = { base64: dataUrlToBase64(dataUrl), width: canvas.width, height: canvas.height };
    if (this.readSide > this.maxSide) {
      const big = grab(this.readSide);
      if (big.width > canvas.width) {
        out.hires = dataUrlToBase64(big.toDataURL("image/jpeg", 0.9));
        out.hiresWidth = big.width;
        out.hiresHeight = big.height;
      }
    }
    return out;
  }

  // One small straightened, upright frame for the live page view, or
  // null before the camera has a frame. Nothing goes to the tutor and
  // the debug preview (last photo the tutor got) is left alone.
  liveFrame(side = LIVE_MAX_SIDE) {
    const v = this.video;
    if (!v || !v.videoWidth) return null;
    let canvas = null;
    if (this.straighten) {
      try {
        canvas = this.straightenFrame(v, { side, peek: true });
      } catch (err) {
        console.warn("live page straightening failed", err);
      }
    }
    if (!canvas) {
      canvas = this.corners ? this.flattenFrame(v, side) : this.cropFrame(v, side);
      if (this._rotate180) canvas = rotateCanvas(canvas, 180);
    }
    if (this.enhance) enhanceCanvas(canvas);
    return canvas;
  }

  // Find, flatten and turn the page. Returns a canvas at up to readSide
  // (never more pixels than the camera has on the page), turned upright.
  straightenFrame(v, { side = Math.max(this.maxSide, this.readSide || 0), peek = false } = {}) {
    // The page area: the manual corners (mirror clip) already flatten it;
    // otherwise the crop, then look for the page inside it.
    let base;
    let found = false;
    let reason = "";
    let corners = null;
    if (this.corners) {
      base = this.flattenFrame(v, side);
      found = true;
      reason = "manual corners";
    } else {
      const { sx, sy, sw, sh } = cropRect(v.videoWidth, v.videoHeight, this.crop);
      const frame = document.createElement("canvas");
      frame.width = sw;
      frame.height = sh;
      const fctx = frame.getContext("2d", { willReadFrequently: true });
      if (this.flip) {
        fctx.translate(sw, 0);
        fctx.scale(-1, 1);
      }
      fctx.drawImage(v, sx, sy, sw, sh, 0, 0, sw, sh);
      ({ base, found, reason, corners = null } = findAndFlattenPage(frame, side, { tracker: this.tracker }));
    }
    let read = true;
    if (peek) {
      const now = performance.now();
      read = now - this.liveReadAt >= this.liveReadMs;
      if (read && !this.orienter.trusted && !this.orienter.locked) this.liveReadAt = now;
    }
    const { canvas, turn, reading } = turnUpright(base, this.orienter, { peek, corners, read });
    this.lastPage = { found, reason, turn, corners, locked: this.orienter.locked, reading: reading ?? this.lastPage?.reading ?? null };
    return canvas;
  }

  // What the camera sees (cropped, mirrored as set, not straightened or
  // turned), as base64 JPEG, for the Debug capture's before/after pairs.
  cameraFrame(maxSide = this.maxSide) {
    const v = this.video;
    if (!v || !v.videoWidth) return null;
    return dataUrlToBase64(this.cropFrame(v, maxSide).toDataURL("image/jpeg", 0.8));
  }

  cropFrame(v, maxSide = this.maxSide) {
    const { sx, sy, sw, sh } = cropRect(v.videoWidth, v.videoHeight, this.crop);
    const { width, height } = fitWithin(sw, sh, maxSide);
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (this.flip) {
      ctx.translate(width, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(v, sx, sy, sw, sh, 0, 0, width, height);
    return canvas;
  }

  flattenFrame(v, maxSide = this.maxSide) {
    const fw = v.videoWidth;
    const fh = v.videoHeight;
    const full = document.createElement("canvas");
    full.width = fw;
    full.height = fh;
    const fctx = full.getContext("2d", { willReadFrequently: true });
    fctx.drawImage(v, 0, 0);
    const src = fctx.getImageData(0, 0, fw, fh);
    // Never stretch past the pixels the camera actually has on the page.
    const pagePx = Math.max(
      ...this.corners.map((p, i) => {
        const q = this.corners[(i + 1) % 4];
        return Math.hypot((q.x - p.x) * fw, (q.y - p.y) * fh);
      }),
    );
    const { width, height } = pageSize(Math.min(maxSide, Math.max(this.maxSide, Math.round(pagePx))));
    const px = this.corners.map((p) => ({ x: p.x * fw, y: p.y * fh }));
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    ctx.putImageData(new ImageData(warpPage(src, px, width, height), width, height), 0, 0);
    return canvas;
  }

  // Raw, uncorrected frame for picking the page corners.
  rawFrame() {
    const v = this.video;
    if (!v || !v.videoWidth) return null;
    const canvas = document.createElement("canvas");
    canvas.width = v.videoWidth;
    canvas.height = v.videoHeight;
    canvas.getContext("2d").drawImage(v, 0, 0);
    return canvas.toDataURL("image/jpeg", this.quality);
  }

  // Tiny greyscale thumbnail of the page area for paper-watch.js
  // (Uint8Array, `width` wide), or null before the first frame. Cheap
  // enough to run several times a second.
  signature(width = 120) {
    const v = this.video;
    if (!v || !v.videoWidth) return null;
    let { sx, sy, sw, sh } = cropRect(v.videoWidth, v.videoHeight, this.crop);
    if (this.corners) {
      const xs = this.corners.map((p) => p.x * v.videoWidth);
      const ys = this.corners.map((p) => p.y * v.videoHeight);
      sx = Math.max(0, Math.min(...xs));
      sy = Math.max(0, Math.min(...ys));
      sw = Math.max(1, Math.min(v.videoWidth, Math.max(...xs)) - sx);
      sh = Math.max(1, Math.min(v.videoHeight, Math.max(...ys)) - sy);
    }
    const w = width;
    const h = Math.max(1, Math.round((sh / sw) * width));
    if (!this.sigCanvas) this.sigCanvas = document.createElement("canvas");
    const canvas = this.sigCanvas;
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(v, sx, sy, sw, sh, 0, 0, w, h);
    const rgba = ctx.getImageData(0, 0, w, h).data;
    const grey = new Uint8Array(w * h);
    for (let i = 0; i < grey.length; i++) {
      grey[i] = (rgba[i * 4] * 77 + rgba[i * 4 + 1] * 150 + rgba[i * 4 + 2] * 29) >> 8;
    }
    return grey;
  }

  close() {
    this.openEpoch += 1;
    this.stream?.getTracks().forEach((t) => t.stop());
    if (this.video) this.video.srcObject = null;
    this.stream = null;
    this.video = null;
    this.tracker.reset(); // a new session may have the page somewhere else
  }
}
