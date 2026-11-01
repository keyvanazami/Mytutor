"""Tutor voices the student can pick on the board page (Voice menu).

Gemini Live and OpenAI Realtime each have their own prebuilt voices. The
board fetches these lists from /healthz, shows the ones for the active
voice model, and sends the pick as ``?voice=`` when a session starts.
Anything not in the list is ignored, so the provider default is used.
"""
from __future__ import annotations

import os

# Gemini Live prebuilt voices, with Google's own one-word character notes.
# Native-audio live models accept the full set.
GEMINI_VOICES: list[dict[str, str]] = [
    {"id": "Puck", "note": "upbeat"},
    {"id": "Aoede", "note": "breezy"},
    {"id": "Kore", "note": "firm"},
    {"id": "Leda", "note": "youthful"},
    {"id": "Zephyr", "note": "bright"},
    {"id": "Charon", "note": "informative"},
    {"id": "Fenrir", "note": "excitable"},
    {"id": "Orus", "note": "firm"},
    {"id": "Achird", "note": "friendly"},
    {"id": "Sulafat", "note": "warm"},
    {"id": "Vindemiatrix", "note": "gentle"},
    {"id": "Callirrhoe", "note": "easy-going"},
    {"id": "Umbriel", "note": "easy-going"},
    {"id": "Autonoe", "note": "bright"},
    {"id": "Laomedeia", "note": "upbeat"},
    {"id": "Sadachbia", "note": "lively"},
    {"id": "Achernar", "note": "soft"},
    {"id": "Despina", "note": "smooth"},
    {"id": "Algieba", "note": "smooth"},
    {"id": "Erinome", "note": "clear"},
    {"id": "Iapetus", "note": "clear"},
    {"id": "Schedar", "note": "even"},
    {"id": "Zubenelgenubi", "note": "casual"},
    {"id": "Sadaltager", "note": "knowledgeable"},
    {"id": "Rasalgethi", "note": "informative"},
    {"id": "Gacrux", "note": "mature"},
    {"id": "Pulcherrima", "note": "forward"},
    {"id": "Alnilam", "note": "firm"},
    {"id": "Enceladus", "note": "breathy"},
    {"id": "Algenib", "note": "gravelly"},
]

# OpenAI Realtime voices (gpt-realtime). marin and cedar are the newest
# and most natural; the rest are the older set.
OPENAI_VOICES: list[dict[str, str]] = [
    {"id": "marin", "note": "natural, warm"},
    {"id": "cedar", "note": "natural, calm"},
    {"id": "coral", "note": "bright"},
    {"id": "sage", "note": "gentle"},
    {"id": "shimmer", "note": "soft"},
    {"id": "alloy", "note": "neutral"},
    {"id": "ash", "note": "clear"},
    {"id": "ballad", "note": "expressive"},
    {"id": "echo", "note": "resonant"},
    {"id": "verse", "note": "versatile"},
]

# What a session uses when the student hasn't picked one. Gemini: None
# leaves the live model's own default. GEMINI_LIVE_VOICE / OPENAI_REALTIME_VOICE
# change the default for everyone.
DEFAULT_GEMINI_VOICE = os.environ.get("GEMINI_LIVE_VOICE", "").strip() or None
DEFAULT_OPENAI_VOICE = os.environ.get("OPENAI_REALTIME_VOICE", "marin").strip() or "marin"

_BY_PROVIDER = {"gemini": GEMINI_VOICES, "openai": OPENAI_VOICES}


def voice_catalog() -> dict:
    """For /healthz: the pickable voices and the default per provider."""
    return {
        "gemini": {"default": DEFAULT_GEMINI_VOICE, "voices": GEMINI_VOICES},
        "openai": {"default": DEFAULT_OPENAI_VOICE, "voices": OPENAI_VOICES},
    }


def pick_voice(provider: str, requested: str | None) -> str | None:
    """The voice to open ``provider`` with: the requested one if it is a
    known voice for that provider (any case), else the default."""
    default = DEFAULT_OPENAI_VOICE if provider == "openai" else DEFAULT_GEMINI_VOICE
    want = (requested or "").strip().lower()
    if not want:
        return default
    for v in _BY_PROVIDER.get(provider, []):
        if v["id"].lower() == want:
            return v["id"]
    return default
