"""Wire format and audio helpers for the avatar service.

Client -> service, JSON text:
  {"type": "hello", "face": "<id>"}   pick the face (a file in faces/)
  {"type": "audio", "data": "<b64>"}  tutor speech, PCM16 mono 24 kHz
  {"type": "end"}                     the tutor's turn is over (flush the tail)
  {"type": "interrupt", "gen": n}     barge-in: drop everything not shown yet

Service -> client:
  JSON text {"type": "ready", "face", "fps", "width", "height"} / {"type": "error", "message"}
  binary frames, one per 40 ms of video:
    u8  kind (1)
    u16 gen        the interrupt generation the frame belongs to
    u32 seq
    u16 audio_len  bytes of PCM16 24 kHz that go with this frame (0 = idle)
    audio, then the JPEG

A frame carries the slice of speech it was lip-synced to, so the client
plays sound and picture from one message and they cannot drift.
"""
from __future__ import annotations

import struct

import numpy as np

FPS = 25
IN_RATE = 24000  # what Gemini Live / OpenAI Realtime send
MODEL_RATE = 16000  # what the lip-sync model hears
IN_FRAME_BYTES = IN_RATE // FPS * 2  # 1920 bytes of PCM16 per video frame
MODEL_FRAME = MODEL_RATE // FPS  # 640 samples per video frame

KIND_FRAME = 1
_HEAD = struct.Struct("<BHIH")


def pack_frame(gen: int, seq: int, audio: bytes, jpeg: bytes) -> bytes:
    return _HEAD.pack(KIND_FRAME, gen & 0xFFFF, seq & 0xFFFFFFFF, len(audio)) + audio + jpeg


def unpack_frame(msg: bytes) -> dict:
    kind, gen, seq, n = _HEAD.unpack_from(msg)
    if kind != KIND_FRAME:
        raise ValueError(f"unknown kind {kind}")
    a = _HEAD.size
    return {"gen": gen, "seq": seq, "audio": msg[a : a + n], "jpeg": msg[a + n :]}


def pcm24k_to_model(pcm: bytes) -> np.ndarray:
    """PCM16 24 kHz bytes (whole video frames) -> float32 16 kHz.

    3 samples in, 2 out, by linear interpolation; frame boundaries line up
    (960 in -> 640 out), so chunks can be converted one at a time.
    """
    x = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    if len(x) % 3:
        raise ValueError("need a multiple of 3 samples")
    x = x.reshape(-1, 3)
    out = np.empty((len(x), 2), dtype=np.float32)
    out[:, 0] = x[:, 0]
    out[:, 1] = 0.5 * (x[:, 1] + x[:, 2])
    return out.reshape(-1)
