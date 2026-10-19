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
