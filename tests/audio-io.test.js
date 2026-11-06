// Tests for the pure parts of frontend/audio-io.js (the Web Audio parts
// are covered by tests/smoke/board.smoke.mjs).
import { test } from "node:test";
import assert from "node:assert/strict";
import { base64ToUint8, uint8ToBase64 } from "../frontend/audio-io.js";

test("base64 round-trips PCM bytes", () => {
  const bytes = new Uint8Array([0, 1, 127, 128, 255, 16, 32]);
  const b64 = uint8ToBase64(bytes);
  assert.equal(b64, Buffer.from(bytes).toString("base64"));
  assert.deepEqual([...base64ToUint8(b64)], [...bytes]);
});
