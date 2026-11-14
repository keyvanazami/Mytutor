// The live photo avatar's pure parts (frontend/avatar-live.js).
import test from "node:test";
import assert from "node:assert/strict";
import { FRAME_S, FrameQueue, Pending, parseFrame } from "../frontend/avatar-live.js";

function frame(gen, seq, audio, jpeg) {
  const buf = new ArrayBuffer(9 + audio.length + jpeg.length);
  const v = new DataView(buf);
  v.setUint8(0, 1);
  v.setUint16(1, gen, true);
  v.setUint32(3, seq, true);
  v.setUint16(7, audio.length, true);
  new Uint8Array(buf).set(audio, 9);
  new Uint8Array(buf).set(jpeg, 9 + audio.length);
  return buf;
}

test("parseFrame splits a service message into audio and picture", () => {
  const f = parseFrame(frame(3, 70000, [1, 2, 3, 4], [0xff, 0xd8, 9]));
  assert.equal(f.gen, 3);
  assert.equal(f.seq, 70000);
  assert.deepEqual([...f.audio], [1, 2, 3, 4]);
  assert.deepEqual([...f.jpeg], [0xff, 0xd8, 9]);
});

test("parseFrame: an idle frame has no audio; junk is ignored", () => {
  assert.equal(parseFrame(frame(0, 1, [], [7])).audio.length, 0);
  assert.equal(parseFrame(new ArrayBuffer(3)), null);
  assert.equal(parseFrame(new Uint8Array(12).fill(9).buffer), null);
});

test("idle frames are spaced one frame apart from when they arrive", () => {
  const q = new FrameQueue();
  // A burst of five arrives at t=10.
  const times = ["a", "b", "c", "d", "e"].map((x) => q.push(x, null, 10));
  for (let i = 1; i < 5; i++) assert.ok(Math.abs(times[i] - times[i - 1] - FRAME_S) < 1e-9);
  assert.equal(q.take(9.99), null);
  assert.equal(q.take(10).image, "a");
  assert.equal(q.take(10.09).image, "c"); // b was skipped, it is late
});

test("a talking frame is shown when its sound starts", () => {
  const q = new FrameQueue();
  q.push("talk1", 5.2, 5.0);
  q.push("talk2", 5.24, 5.0);
  assert.equal(q.take(5.1), null);
  assert.equal(q.take(5.2).image, "talk1");
  assert.equal(q.take(5.25).image, "talk2");
});

test("talking takes over from idle frames queued for later", () => {
  const q = new FrameQueue();
  for (const x of ["i1", "i2", "i3", "i4"]) q.push(x, null, 1.0); // 1.00 .. 1.12
  q.push("talk", 1.05, 1.0);
  assert.deepEqual(q.items.map((f) => f.image), ["i1", "i2", "talk"]);
  // Idle after the turn carries on after the last talking frame.
  assert.ok(q.push("i5", null, 1.0) > 1.05);
});

test("barge-in forgets the talking frames not shown yet", () => {
  const q = new FrameQueue();
  for (let i = 0; i < 50; i++) q.push(`t${i}`, 2 + i * FRAME_S, 2);
  assert.equal(q.take(2.05).image, "t1");
  q.dropTalk(2.05);
  assert.equal(q.items.length, 0);
  // The next idle frame shows right away, not after the dropped speech.
  assert.ok(q.push("idle", null, 2.06) <= 2.06 + FRAME_S);
});

test("Pending tracks the speech the service still owes", () => {
  const p = new Pending();
  p.add(new Uint8Array([1, 2, 3, 4]));
  p.add(new Uint8Array([5, 6]));
  p.returned(3);
  assert.equal(p.bytes, 3);
  assert.deepEqual(p.chunks.map((c) => [...c]), [[4], [5, 6]]);
  p.returned(100); // the service pads the last frame with silence
  assert.equal(p.bytes, 0);
  p.add(new Uint8Array([9]));
  assert.deepEqual(p.takeAll().map((c) => [...c]), [[9]]);
  assert.equal(p.bytes, 0);
});
