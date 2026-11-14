"""One avatar stream: decides what audio the lip-sync engine hears and
which of the frames it makes go to the client.

The engine runs as one endless 25 fps stream. While the tutor is quiet it
is fed silence in real time, so the face keeps breathing and blinking by
itself (that is the idle motion). Tutor speech is fed as soon as it comes
in, which is faster than real time, and each frame goes out with its slice
of the speech. On barge-in the speech that was not fed yet is dropped and
frames already made from the old turn are thrown away, not sent.

No I/O here: `feed` hands audio to the engine, `send` ships a packed
frame, `now` is a clock. server.py wires those up; the tests use fakes.
"""
from __future__ import annotations

from collections import deque
import os
from typing import Callable

import numpy as np

from .protocol import FPS, IN_FRAME_BYTES, MODEL_FRAME, pack_frame, pcm24k_to_model

FRAME_S = 1.0 / FPS
CHUNK_FRAMES = 5  # the engine works in 200 ms steps
IDLE_LEAD_S = 0.25  # how far ahead of the clock idle frames are made
# Don't render speech further ahead of the clock than this: what is
# rendered ahead is wasted on a barge-in and has to drain before idle
# frames come out again.
MAX_SPEECH_LEAD_S = float(os.environ.get("AVATAR_SPEECH_LEAD", "0.6"))
# After a barge-in this much silence is fed at once, to push what is left
# of the old turn out of the engine instead of waiting for it in real time.
FLUSH_S = float(os.environ.get("AVATAR_FLUSH", "1.0"))
PARTIAL_WAIT_S = 0.25  # speech stopped arriving this long ago: pad the tail


class AvatarStream:
    def __init__(
        self,
        feed: Callable[[np.ndarray], None],
        send: Callable[[bytes], None],
        now: Callable[[], float],
    ) -> None:
        self._feed = feed
        self._send = send
        self._now = now
        self.gen = 0
        self._pending = bytearray()  # speech not fed yet (PCM16 24 kHz)
        self._last_audio = 0.0
        self._turn_ended = False
        self._ledger: deque[tuple[int, bytes]] = deque()  # one per frame fed
        self._play_head = now()  # when the last frame fed will be on screen
        self._seq = 0
        self.dropped = 0

    # ---- from the client ----

    def audio(self, pcm: bytes) -> None:
        self._last_audio = self._now()
        self._pending += pcm
        self._turn_ended = False

    def end_turn(self) -> None:
        self._turn_ended = True

    def interrupt(self, gen: int | None = None) -> None:
        self.gen = (self.gen + 1) & 0xFFFF if gen is None else gen & 0xFFFF
        self._pending.clear()
        self._turn_ended = False
        self._play_head = self._now() - FLUSH_S

    # ---- the pump (call often, e.g. every 20 ms) ----

    def step(self) -> int:
        """Feeds the engine if something is due. Returns frames fed."""
        now = self._now()
        lead = self._play_head - now
        speech = self._take_speech(now) if lead < MAX_SPEECH_LEAD_S else b""
        if speech:
            n = len(speech) // IN_FRAME_BYTES
            for i in range(n):
                self._ledger.append((self.gen, bytes(speech[i * IN_FRAME_BYTES : (i + 1) * IN_FRAME_BYTES])))
            self._feed(pcm24k_to_model(speech))
        elif not self._pending and lead < IDLE_LEAD_S:
            # Normally one step; more when it has fallen behind (a flush).
            n = CHUNK_FRAMES * max(1, min(5, int((IDLE_LEAD_S - lead) / (CHUNK_FRAMES * FRAME_S))))
            for _ in range(n):
                self._ledger.append((self.gen, b""))
            self._feed(np.zeros(n * MODEL_FRAME, dtype=np.float32))
        else:
            return 0
        self._play_head = max(self._play_head, now - FLUSH_S) + n * FRAME_S
        return n

    def _take_speech(self, now: float) -> bytes:
        chunk = CHUNK_FRAMES * IN_FRAME_BYTES
        if len(self._pending) >= chunk:
            n = min(len(self._pending) // chunk, 5) * chunk
        elif self._pending and (self._turn_ended or now - self._last_audio >= PARTIAL_WAIT_S):
            # A tail shorter than one step, and no more is coming: pad it
            # with silence. (Padding while speech is still arriving would
            # put a gap in the voice.)
            self._pending += bytes(chunk - len(self._pending))
            n = chunk
        else:
            return b""
        out = bytes(self._pending[:n])
        del self._pending[:n]
        return out

    # ---- from the engine, one call per frame, in order ----

    def frame(self, jpeg: bytes) -> None:
        if not self._ledger:
            return
        gen, audio = self._ledger.popleft()
        if audio and gen != self.gen:
            self.dropped += 1  # speech from before a barge-in
            return
        self._send(pack_frame(self.gen, self._seq, audio, jpeg))
        self._seq += 1
