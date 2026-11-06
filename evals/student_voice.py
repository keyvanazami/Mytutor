"""The scripted student's voice: a line of text -> 16 kHz 16-bit mono PCM,
the format the board streams from the mic (``audio_chunk``).

Three ways, picked with ``--voice``:

* ``say``    macOS's built-in speech (free, offline). The default on a Mac.
* ``gemini`` Gemini text-to-speech (a fraction of a cent per line).
* ``text``   no audio: the line goes to Gemini Live as text
             (``tts_request``). Cheapest and fastest, but the server's
             "student is talking" logic (page push timing, reply watch)
             only runs for audio, so stalls are not measured the same way.

Audio is cached under data/evals/tts/ by voice + text, so reruns cost
nothing for lines already spoken.
"""
from __future__ import annotations

import array
import hashlib
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

RATE = 16000
SAY_VOICE = os.environ.get("EVAL_SAY_VOICE", "")  # e.g. "Samantha"; empty = system voice
GEMINI_TTS_MODEL = os.environ.get("EVAL_TTS_MODEL", "gemini-2.5-flash-preview-tts")
GEMINI_TTS_VOICE = os.environ.get("EVAL_TTS_VOICE", "Leda")


def default_voice() -> str:
    return "say" if shutil.which("say") else "gemini"


def _cache_path(cache_dir: Path, kind: str, voice: str, text: str) -> Path:
    key = hashlib.sha256(f"{kind}|{voice}|{text}".encode()).hexdigest()[:16]
    return cache_dir / f"{kind}-{key}.pcm"


def resample(pcm: bytes, src_rate: int, dst_rate: int = RATE) -> bytes:
    """Linear resample of 16-bit mono PCM (no numpy on the Mac's venv)."""
    if src_rate == dst_rate or not pcm:
        return pcm
    src = array.array("h")
    src.frombytes(pcm[: len(pcm) - len(pcm) % 2])
    n = int(len(src) * dst_rate / src_rate)
    out = array.array("h", bytes(2 * n))
    step = src_rate / dst_rate
    last = len(src) - 1
    for i in range(n):
        pos = i * step
        j = int(pos)
        frac = pos - j
        a = src[j]
        b = src[j + 1] if j < last else a
        out[i] = int(a + (b - a) * frac)
    return out.tobytes()


def say_pcm(text: str) -> bytes:
    """macOS `say` straight to 16 kHz little-endian 16-bit WAV."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "line.wav"
        cmd = ["say", "--file-format=WAVE", "--data-format=LEI16@16000", "-o", str(path)]
        if SAY_VOICE:
            cmd += ["-v", SAY_VOICE]
        subprocess.run(cmd + [text], check=True, capture_output=True, timeout=60)
        with wave.open(str(path)) as w:
            pcm = w.readframes(w.getnframes())
            rate, channels = w.getframerate(), w.getnchannels()
    if channels != 1:
        mono = array.array("h")
        mono.frombytes(pcm)
        pcm = array.array("h", mono[::channels]).tobytes()
    return resample(pcm, rate)


async def gemini_pcm(client: Any, text: str) -> bytes:
    from google.genai import types

    resp = await client.aio.models.generate_content(
        model=GEMINI_TTS_MODEL,
        contents=f"Say it like a high-school student talking to a tutor: {text}",
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=GEMINI_TTS_VOICE)
                )
            ),
        ),
    )
    part = resp.candidates[0].content.parts[0]
    mime = part.inline_data.mime_type or ""
    rate = 24000
    if "rate=" in mime:
        rate = int(mime.split("rate=")[1].split(";")[0])
    return resample(part.inline_data.data, rate)


class StudentVoice:
    def __init__(self, kind: str, cache_dir: Path, client: Any = None) -> None:
        if kind not in ("say", "gemini", "text"):
            raise ValueError(f"unknown voice {kind!r}: say, gemini or text")
        if kind == "say" and not shutil.which("say"):
            raise RuntimeError("--voice say needs macOS's `say`; use --voice gemini or text")
        if kind == "gemini" and client is None:
            raise RuntimeError("--voice gemini needs GEMINI_API_KEY")
        self.kind = kind
        self.client = client
        self.cache_dir = cache_dir
        self.tts_calls = 0  # Gemini TTS lines actually generated (cost)

    @property
    def speaks(self) -> bool:
        return self.kind != "text"

    async def pcm(self, text: str) -> bytes:
        voice = SAY_VOICE if self.kind == "say" else GEMINI_TTS_VOICE
        path = _cache_path(self.cache_dir, self.kind, voice, text)
        if path.exists():
            return path.read_bytes()
        if self.kind == "say":
            pcm = say_pcm(text)
        else:
            pcm = await gemini_pcm(self.client, text)
            self.tts_calls += 1
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_bytes(pcm)
        return pcm
