// PaperCamera.open()/close() with a fake camera: stopping the mic while
// the camera is still opening must leave the camera off (the light goes
// out and no more frames are taken).

import { test } from "node:test";
import assert from "node:assert/strict";
import { PaperCamera } from "../frontend/paper-capture.js";

function fakeCamera() {
  const streams = [];
  let release;
  const gate = new Promise((r) => (release = r));
  const stream = () => {
    const track = { stopped: false, stop() { this.stopped = true; }, getSettings: () => ({ deviceId: "usb" }), label: "USB cam" };
    const s = { track, getTracks: () => [track], getVideoTracks: () => [track] };
    streams.push(s);
    return s;
  };
  Object.defineProperty(globalThis, "navigator", {
    configurable: true,
    value: {
      mediaDevices: {
        enumerateDevices: async () => [{ kind: "videoinput", deviceId: "usb", label: "USB cam" }],
        getUserMedia: async () => {
          await gate;
          return stream();
        },
      },
    },
  });
  globalThis.document = { createElement: () => ({ play: async () => {}, srcObject: null }) };
  return { streams, release };
}

test("closing while the camera is still opening turns it off", async () => {
  const cam = fakeCamera();
  const pc = new PaperCamera({});
  const opening = pc.open();
  pc.close(); // the mic is stopped before the camera answers
  cam.release();
  await assert.rejects(opening, /camera closed/);
  assert.equal(pc.isOpen, false);
  assert.equal(cam.streams.length, 1);
  assert.ok(cam.streams[0].track.stopped);
});

test("a camera opened and then closed is off, and opens again", async () => {
  const cam = fakeCamera();
  cam.release();
  const pc = new PaperCamera({});
  await pc.open();
  assert.equal(pc.isOpen, true);
  pc.close();
  assert.equal(pc.isOpen, false);
  assert.ok(cam.streams[0].track.stopped);
  await pc.open();
  assert.equal(pc.isOpen, true);
  assert.equal(cam.streams[1].track.stopped, false);
});

test("two opens at once keep one stream and stop the other", async () => {
  const cam = fakeCamera();
  const pc = new PaperCamera({});
  const a = pc.open();
  const b = pc.open();
  cam.release();
  await Promise.all([a, b]);
  assert.equal(pc.isOpen, true);
  assert.equal(cam.streams.filter((s) => !s.track.stopped).length, 1);
});
