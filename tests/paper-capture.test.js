// Tests for the pure helpers in frontend/paper-capture.js: tool shapes
// for both providers, crop/resize math, and overhead-camera selection.
// PaperCamera itself needs getUserMedia and a canvas, so it's exercised
// manually with a real USB camera.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  PAPER_TOOL,
  PAPER_TOOL_NAME,
  openaiPaperTool,
  fitWithin,
  cropRect,
  pickPaperCamera,
  dataUrlToBase64,
  geminiPaperToolResponse,
  openaiPaperResponseEvents,
  parseCorners,
  formatCorners,
  homography,
  applyHomography,
  pageSize,
  warpPage,
  autoLevels,
  READ_MAX_SIDE,
  DEFAULT_MAX_SIDE,
} from "../frontend/paper-capture.js";
import { LIVE_TOOL_NAMES } from "../frontend/live-mode.js";

const SNAP = { base64: "QUJD", width: 1024, height: 768 };

test("lookAtPaper is a registered live tool", () => {
  assert.equal(PAPER_TOOL_NAME, "lookAtPaper");
  assert.equal(PAPER_TOOL.name, PAPER_TOOL_NAME);
  assert.ok(LIVE_TOOL_NAMES.has(PAPER_TOOL_NAME));
});

test("openaiPaperTool is a Realtime function tool with a JSON schema", () => {
  const t = openaiPaperTool();
  assert.equal(t.type, "function");
  assert.equal(t.name, "lookAtPaper");
  assert.equal(t.parameters.type, "object");
  assert.equal(t.parameters.properties.reason.type, "string");
  // Returned copy must not alias the frozen shared spec.
  t.parameters.properties.extra = {};
  assert.equal(PAPER_TOOL.parameters.properties.extra, undefined);
});

test("fitWithin scales the long side down and never upscales", () => {
  assert.deepEqual(fitWithin(1920, 1080, 1024), { width: 1024, height: 576 });
  assert.deepEqual(fitWithin(1080, 1920, 1024), { width: 576, height: 1024 });
  assert.deepEqual(fitWithin(640, 480, 1024), { width: 640, height: 480 });
  assert.deepEqual(fitWithin(0, 480), { width: 0, height: 0 });
});

test("cropRect maps fractional crops to pixels and clamps", () => {
  assert.deepEqual(cropRect(1000, 500, null), { sx: 0, sy: 0, sw: 1000, sh: 500 });
  assert.deepEqual(cropRect(1000, 500, { x: 0.1, y: 0.2, w: 0.5, h: 0.5 }), {
    sx: 100,
    sy: 100,
    sw: 500,
    sh: 250,
  });
  // Overhanging crop is clamped to the frame edge.
  assert.deepEqual(cropRect(1000, 500, { x: 0.8, y: 0, w: 0.5, h: 1 }), {
    sx: 800,
    sy: 0,
    sw: 200,
    sh: 500,
  });
});

test("pickPaperCamera prefers an external camera over the built-in one", () => {
  const devices = [
    { kind: "audioinput", deviceId: "mic", label: "Built-in Microphone" },
    { kind: "videoinput", deviceId: "ft", label: "FaceTime HD Camera" },
    { kind: "videoinput", deviceId: "usb", label: "USB Camera (1bcf:2c99)" },
  ];
  assert.equal(pickPaperCamera(devices).deviceId, "usb");
  assert.equal(pickPaperCamera(devices, { labelMatch: "facetime" }).deviceId, "ft");
  assert.equal(pickPaperCamera(devices, { deviceId: "ft" }).deviceId, "ft");
  assert.equal(pickPaperCamera([{ kind: "audioinput" }]), null);
  // Unlabeled (no permission yet) falls back to the first camera.
  assert.equal(
    pickPaperCamera([{ kind: "videoinput", deviceId: "a", label: "" }]).deviceId,
    "a",
  );
});

test("pickPaperCamera skips Mac and Continuity Camera names", () => {
  const devices = [
    { kind: "videoinput", deviceId: "mbp", label: "MacBook Pro Camera" },
    { kind: "videoinput", deviceId: "phone", label: "Keyvan's iPhone Camera" },
    { kind: "videoinput", deviceId: "desk", label: "Desk View Camera" },
    { kind: "videoinput", deviceId: "usb", label: "Arducam OV2710 USB Camera" },
  ];
  assert.equal(pickPaperCamera(devices).deviceId, "usb");
  assert.equal(pickPaperCamera(devices, { deviceId: "mbp" }).deviceId, "mbp");
});

test("dataUrlToBase64 strips the data URL prefix", () => {
  assert.equal(dataUrlToBase64("data:image/jpeg;base64,QUJD"), "QUJD");
  assert.equal(dataUrlToBase64("nope"), "");
});

test("geminiPaperToolResponse reports the photo or the missing camera", () => {
  const call = { id: "c1", name: "lookAtPaper", args: { reason: "problem 4" } };
  const ok = geminiPaperToolResponse(call, SNAP);
  assert.equal(ok.id, "c1");
  assert.equal(ok.name, "lookAtPaper");
  assert.equal(ok.response.ok, true);
  assert.equal(ok.response.reason, "problem 4");
  assert.equal(ok.response.width, 1024);
  const missing = geminiPaperToolResponse(call, null);
  assert.equal(missing.response.ok, false);
  assert.match(missing.response.error, /no paper camera/i);
});

test("openaiPaperResponseEvents sends output, image, then response.create", () => {
  const events = openaiPaperResponseEvents("call_9", SNAP);
  assert.deepEqual(
    events.map((e) => e.type),
    ["conversation.item.create", "conversation.item.create", "response.create"],
  );
  assert.equal(events[0].item.type, "function_call_output");
  assert.equal(events[0].item.call_id, "call_9");
  assert.equal(JSON.parse(events[0].item.output).ok, true);
  const img = events[1].item.content[0];
  assert.equal(events[1].item.role, "user");
  assert.equal(img.type, "input_image");
  assert.equal(img.image_url, "data:image/jpeg;base64,QUJD");
});

test("openaiPaperResponseEvents skips the image when there is no camera", () => {
  const events = openaiPaperResponseEvents("call_9", null);
  assert.deepEqual(
    events.map((e) => e.type),
    ["conversation.item.create", "response.create"],
  );
  assert.equal(JSON.parse(events[0].item.output).ok, false);
});

test("parseCorners reads four fractional points and rejects junk", () => {
  const c = parseCorners("0.1,0.2,0.9,0.2,1,0.95,0,0.95");
  assert.deepEqual(c, [
    { x: 0.1, y: 0.2 },
    { x: 0.9, y: 0.2 },
    { x: 1, y: 0.95 },
    { x: 0, y: 0.95 },
  ]);
  assert.equal(formatCorners(c), "0.100,0.200,0.900,0.200,1.000,0.950,0.000,0.950");
  assert.equal(parseCorners("1,2,3"), null);
  assert.equal(parseCorners(null), null);
});

test("homography maps each source corner onto its target", () => {
  const from = [
    { x: 0, y: 0 },
    { x: 100, y: 0 },
    { x: 100, y: 200 },
    { x: 0, y: 200 },
  ];
  // A keystoned quad, like a page seen at a slant.
  const to = [
    { x: 30, y: 10 },
    { x: 170, y: 10 },
    { x: 199, y: 150 },
    { x: 1, y: 150 },
  ];
  const h = homography(from, to);
  for (let i = 0; i < 4; i++) {
    const p = applyHomography(h, from[i].x, from[i].y);
    assert.ok(Math.abs(p.x - to[i].x) < 1e-6 && Math.abs(p.y - to[i].y) < 1e-6);
  }
  assert.equal(homography(from, [to[0], to[0], to[0], to[0]]), null);
});

test("pageSize keeps letter proportions with the long side at maxSide", () => {
  assert.deepEqual(pageSize(1100), { width: 850, height: 1100 });
});

// Tiny RGBA image where each pixel's red channel encodes its x and green
// its y, so we can see where warped pixels came from.
function gradient(w, h) {
  const data = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const o = (y * w + x) * 4;
      data[o] = x * 10;
      data[o + 1] = y * 10;
      data[o + 3] = 255;
    }
  return { data, width: w, height: h };
}

test("warpPage with the frame's own corners is the identity", () => {
  const src = gradient(8, 6);
  const out = warpPage(src, [
    { x: 0, y: 0 },
    { x: 8, y: 0 },
    { x: 8, y: 6 },
    { x: 0, y: 6 },
  ], 8, 6);
  assert.deepEqual(Array.from(out), Array.from(src.data));
});

test("warpPage undoes a mirror when corners are given left-right swapped", () => {
  const src = gradient(8, 6);
  const out = warpPage(src, [
    { x: 8, y: 0 },
    { x: 0, y: 0 },
    { x: 0, y: 6 },
    { x: 8, y: 6 },
  ], 8, 6);
  // Output column 0 comes from source column 7.
  assert.equal(out[0], 70);
  assert.equal(out[(0 * 8 + 7) * 4], 0);
  assert.equal(out[(5 * 8 + 0) * 4 + 1], 50);
});

// RGBA pixels from grey levels.
function greyPixels(levels) {
  const data = new Uint8ClampedArray(levels.length * 4);
  levels.forEach((v, i) => data.set([v, v, v, 255], i * 4));
  return data;
}

test("autoLevels turns a washed-out page white with dark pencil", () => {
  // 90% grey paper at 170, 10% pencil at 110: a dim night-vision frame.
  const levels = [...Array(90).fill(170), ...Array(10).fill(110)];
  const data = greyPixels(levels);
  assert.deepEqual(autoLevels(data, { high: 0.5 }), { lo: 110, hi: 170 });
  assert.equal(data[0], 255); // paper
  assert.equal(data[90 * 4], 0); // pencil
  assert.equal(data[3], 255); // alpha untouched
});

test("autoLevels leaves contrasty and blank frames alone", () => {
  const crisp = greyPixels([...Array(80).fill(250), ...Array(20).fill(5)]);
  const before = crisp.slice();
  assert.equal(autoLevels(crisp), null);
  assert.deepEqual(crisp, before);
  const blank = greyPixels(Array(100).fill(30)); // covered lens
  assert.equal(autoLevels(blank), null);
  assert.equal(blank[0], 30);
});

test("the reading copy is sharper than the live frame", () => {
  assert.ok(READ_MAX_SIDE > DEFAULT_MAX_SIDE);
});
