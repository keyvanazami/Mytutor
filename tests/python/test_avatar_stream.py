"""The avatar service's stream logic (avatar_service/stream.py): idle
pacing, speech fed with its audio attached, barge-in, the wire format.
Needs numpy, which the tutor backend itself does not."""
from __future__ import annotations

import unittest

try:
    import numpy as np
except Exception:  # noqa: BLE001
    np = None

if np is not None:
    from avatar_service.protocol import IN_FRAME_BYTES, MODEL_FRAME, pack_frame, pcm24k_to_model, unpack_frame
    from avatar_service.stream import CHUNK_FRAMES, AvatarStream


class Rig:
    """An AvatarStream with a fake clock and an engine that makes one
    frame per 640 samples, only when `render()` is called."""

    def __init__(self):
        self.t = 100.0
        self.fed = 0  # frames fed
        self.rendered = 0
        self.sent = []
        self.stream = AvatarStream(feed=self._feed, send=lambda m: self.sent.append(unpack_frame(m)), now=lambda: self.t)

    def _feed(self, audio):
        assert len(audio) % MODEL_FRAME == 0
        self.fed += len(audio) // MODEL_FRAME

    def render(self, n=None):
        n = self.fed - self.rendered if n is None else n
        for _ in range(n):
            self.stream.frame(b"jpg%d" % self.rendered)
            self.rendered += 1

    def run(self, seconds, tick=0.02):
        for _ in range(round(seconds / tick)):
            self.stream.step()
            self.t += tick


def speech(frames, value=1000):
    return (np.full(frames * IN_FRAME_BYTES // 2, value, dtype="<i2")).tobytes()


@unittest.skipIf(np is None, "numpy not installed")
class AvatarStreamTest(unittest.TestCase):
    def test_idle_is_fed_in_real_time(self):
        r = Rig()
        r.run(2.0)
        # 25 fps, plus the quarter second it keeps ahead.
        self.assertTrue(50 <= r.fed <= 60, r.fed)
        r.render()
        self.assertTrue(all(f["audio"] == b"" for f in r.sent))
        self.assertEqual([f["seq"] for f in r.sent], list(range(len(r.sent))))

    def test_speech_goes_out_with_its_audio_in_order(self):
        r = Rig()
        r.run(0.1)
        idle = r.fed
        pcm = bytes(range(256)) * (10 * IN_FRAME_BYTES // 256)
        r.stream.audio(pcm)
        r.run(0.1)
        r.render()
        talk = [f for f in r.sent if f["audio"]]
        self.assertEqual(len(talk), 10)
        self.assertEqual(b"".join(f["audio"] for f in talk), pcm)
        self.assertTrue(all(not f["audio"] for f in r.sent[:idle]))

    def test_speech_is_not_held_to_real_time(self):
        r = Rig()
        r.stream.audio(speech(15))  # 0.6 s of speech arrives at once
        r.run(0.1)
        self.assertGreaterEqual(r.fed, 15)

    def test_but_not_rendered_too_far_ahead(self):
        r = Rig()
        r.stream.audio(speech(250))  # 10 s
        r.run(0.5)
        self.assertLess(r.fed, 60)
        r.run(10)
        r.render()
        self.assertEqual(sum(1 for f in r.sent if f["audio"]), 250)

    def test_short_tail_waits_then_is_padded(self):
        r = Rig()
        r.run(0.3)
        r.render()
        r.sent.clear()
        r.stream.audio(speech(2))
        r.stream.step()
        self.assertEqual(r.fed, r.rendered)  # waiting for more
        r.run(0.4)
        r.render()
        talk = [f for f in r.sent if f["audio"]]
        self.assertEqual(len(talk), CHUNK_FRAMES)
        self.assertEqual(talk[0]["audio"], speech(1))
        self.assertEqual(talk[-1]["audio"], bytes(IN_FRAME_BYTES))

    def test_speech_trickling_in_is_never_padded(self):
        r = Rig()
        pcm = bytes(range(256)) * (30 * IN_FRAME_BYTES // 256)
        for i in range(30):  # one frame of speech every 40 ms: real time
            r.stream.audio(pcm[i * IN_FRAME_BYTES : (i + 1) * IN_FRAME_BYTES])
            r.run(0.04)
        r.render()
        self.assertEqual(b"".join(f["audio"] for f in r.sent if f["audio"]), pcm)

    def test_end_of_turn_flushes_the_tail_at_once(self):
        r = Rig()
        r.run(0.3)
        before = r.fed
        r.stream.audio(speech(2))
        r.stream.end_turn()
        r.stream.step()
        self.assertEqual(r.fed, before + CHUNK_FRAMES)

    def test_barge_in_drops_speech_not_shown_yet(self):
        r = Rig()
        r.stream.audio(speech(100))
        r.run(0.1)
        fed = r.fed
        r.render(10)  # 10 frames already went out
        r.stream.interrupt(7)
        r.render()  # the rest of the old turn comes out of the engine
        self.assertEqual(sum(1 for f in r.sent if f["audio"]), 10)
        self.assertEqual(r.stream.dropped, fed - 10)
        # Nothing more of the old speech is fed; idle carries on right away.
        r.sent.clear()
        r.run(0.5)
        r.render()
        self.assertTrue(r.sent)
        self.assertTrue(all(not f["audio"] and f["gen"] == 7 for f in r.sent))

    def test_new_speech_after_barge_in(self):
        r = Rig()
        r.stream.audio(speech(50))
        r.run(0.1)
        r.stream.interrupt()
        r.render()
        r.sent.clear()
        r.stream.audio(speech(5, value=7))
        r.run(0.2)
        r.render()
        talk = [f for f in r.sent if f["audio"]]
        self.assertEqual(len(talk), 5)
        self.assertEqual(talk[0]["audio"], speech(1, value=7))


@unittest.skipIf(np is None, "numpy not installed")
class ProtocolTest(unittest.TestCase):
    def test_frame_round_trip(self):
        f = unpack_frame(pack_frame(3, 9, b"aa" * 960, b"\xff\xd8jpeg"))
        self.assertEqual(f, {"gen": 3, "seq": 9, "audio": b"aa" * 960, "jpeg": b"\xff\xd8jpeg"})

    def test_resample_keeps_frames_aligned(self):
        out = pcm24k_to_model(speech(5, value=16384))
        self.assertEqual(len(out), 5 * MODEL_FRAME)
        self.assertTrue(np.allclose(out, 0.5))


if __name__ == "__main__":
    unittest.main()
