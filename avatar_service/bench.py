"""Measures a running avatar service the way the board uses it.

    python -m avatar_service.bench speech.wav [--url ws://127.0.0.1:8890/stream]
                                   [--face demo] [--out /tmp/bench] [--burst]

Lets the face idle for 2 s, then sends the wav (as the voice model does:
in 40 ms chunks, twice as fast as real time, or all at once with --burst),
interrupts a second run half way, and reports:

  first frame   how long after the first speech chunk its first frame came
                back; this is the delay the avatar adds to the voice
  render rate   talking frames per second while speech was queued (needs
                to stay above 25)
  barge-in      how long after an interrupt the last stale frame arrived

Writes the frames it got to <out>/frames/ so the result can be looked at.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import time
import wave

import numpy as np
import websockets

from .protocol import IN_FRAME_BYTES, IN_RATE, unpack_frame


def load_pcm24k(path: str) -> bytes:
    with wave.open(path, "rb") as w:
        rate, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    assert width == 2, "need a 16-bit wav"
    x = np.frombuffer(raw, dtype="<i2").astype(np.float32)
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if rate != IN_RATE:
        n = int(len(x) * IN_RATE / rate)
        x = np.interp(np.arange(n) * rate / IN_RATE, np.arange(len(x)), x)
    return x.astype("<i2").tobytes()


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("--url", default="ws://127.0.0.1:8890/stream")
    ap.add_argument("--face", default=None)
    ap.add_argument("--out", default="/tmp/avatar-bench")
    ap.add_argument("--burst", action="store_true")
    ap.add_argument("--seconds", type=float, default=8.0, help="how much of the wav to use")
    args = ap.parse_args()
    pcm = load_pcm24k(args.wav)[: int(args.seconds * IN_RATE) * 2]
    os.makedirs(os.path.join(args.out, "frames"), exist_ok=True)

    frames: list[tuple[float, dict]] = []
    t_connect = time.monotonic()
    async with websockets.connect(args.url, max_size=None) as ws:
        await ws.send(json.dumps({"type": "hello", "face": args.face}))

        async def reader() -> None:
            async for msg in ws:
                if isinstance(msg, bytes):
                    frames.append((time.monotonic(), unpack_frame(msg)))
                else:
                    print("service:", msg)

        rd = asyncio.create_task(reader())

        async def say(data: bytes) -> float:
            t0 = time.monotonic()
            step = IN_FRAME_BYTES
            for i in range(0, len(data), step):
                await ws.send(json.dumps({"type": "audio", "data": base64.b64encode(data[i : i + step]).decode()}))
                if not args.burst:
                    await asyncio.sleep(0.02)  # 2x real time
            return t0

        while not frames:
            await asyncio.sleep(0.01)
        print(f"first idle frame {frames[0][0] - t_connect:.2f} s after connecting")
        await asyncio.sleep(2.0)
        n_idle = len(frames)
        print(f"idle: {n_idle / (frames[-1][0] - frames[0][0]):.1f} frames/s")

        # Run 1: a whole turn.
        t0 = await say(pcm)
        await ws.send(json.dumps({"type": "end"}))
        want = len(pcm) // IN_FRAME_BYTES
        while sum(1 for _, f in frames if f["audio"]) < want and time.monotonic() - t0 < 60:
            await asyncio.sleep(0.02)
        talk = [(t, f) for t, f in frames if f["audio"]]
        first, last = talk[0][0], talk[-1][0]
        print(f"first frame: {first - t0:.3f} s after the first speech chunk")
        print(f"render rate: {len(talk) / (last - first):.1f} talking frames/s ({len(talk)} frames of {want})")
        print("arrival of every 10th talking frame, s after first chunk (due = first + i/25):")
        print("  " + " ".join(f"{t - t0:.2f}" for t, _ in talk[::10]))
        got = b"".join(f["audio"] for _, f in talk)
        print("audio came back intact:", got[: len(pcm)] == pcm[: len(got)])
        # How late each frame is against playing the speech as it arrived:
        # frame i is due at first + i/25; it must have arrived by then.
        late = max(t - (first + i * 0.04) for i, (t, _) in enumerate(talk))
        print(f"worst frame: {late * 1000:.0f} ms after it was due (negative = never late)")

        # Run 2: barge-in after 1.5 s.
        await asyncio.sleep(1.0)
        mark = len(frames)
        t0 = await say(pcm[: 3 * IN_RATE * 2])
        await asyncio.sleep(max(0.0, 1.5 - (time.monotonic() - t0)))
        t_int = time.monotonic()
        await ws.send(json.dumps({"type": "interrupt", "gen": 1}))
        await asyncio.sleep(2.0)
        after = [(t, f) for t, f in frames[mark:] if t > t_int]
        stale = [t for t, f in after if f["audio"]]
        idle_after = [t for t, f in after if not f["audio"]]
        print(f"barge-in: {len(stale)} talking frames after the interrupt"
              + (f", last {1000 * (stale[-1] - t_int):.0f} ms later" if stale else "")
              + (f"; idle resumed after {1000 * (idle_after[0] - t_int):.0f} ms" if idle_after else "; idle did not resume"))
        rd.cancel()

    for i, (_, f) in enumerate(frames):
        with open(os.path.join(args.out, "frames", f"{i:05d}{'t' if f['audio'] else 'i'}.jpg"), "wb") as fh:
            fh.write(f["jpeg"])
    sizes = [len(f["jpeg"]) for _, f in frames]
    print(f"{len(frames)} frames in {args.out}/frames, {sum(sizes) / len(sizes) / 1024:.0f} kB each")


if __name__ == "__main__":
    asyncio.run(main())
