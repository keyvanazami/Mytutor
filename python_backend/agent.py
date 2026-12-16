"""GeminiLive: the server's one Gemini client.

Opens the tutor's Gemini Live session (``tutor_session``: voice, VAD,
session resumption, the tutor's prompt and tools) and makes plain
one-off calls (``generate``, used by the parent progress report). The
page reader and the animation code share its ``client``.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from google import genai
from google.genai import types

from .live_resume import open_resumable
from .retry import retry_async
from .tutor_mode import build_tutor_system_instruction, build_tutor_tool_declarations

log = logging.getLogger(__name__)

# gemini-4-live (released 2026-12-02) replaces gemini-3.8-live (GA
# 2026-09-15, no shutdown date announced). The app's config works on both
# unchanged: no thinking_config (so 4 Live runs in its fast mode, which
# still takes blocking tool calls), no affective dialog, 16 kHz PCM in and
# 24 kHz PCM out. The Debug panel's Voice model menu can pick the previous
# model per session (?liveModel=previous on /ws).
DEFAULT_LIVE_MODEL = os.environ.get("GEMINI_LIVE_MODEL", "gemini-4-live")
PREVIOUS_LIVE_MODEL = os.environ.get("GEMINI_LIVE_PREVIOUS_MODEL", "gemini-3.8-live")


def pick_live_model(requested: str | None) -> str:
    """The live model a session asks for: "previous" picks
    PREVIOUS_LIVE_MODEL, anything else the default. Only these two can be
    picked, so a page can't point the server's key at any model it likes."""
    return PREVIOUS_LIVE_MODEL if requested == "previous" and PREVIOUS_LIVE_MODEL else DEFAULT_LIVE_MODEL

# Sliding-window compression for the tutor's live session. Without it a Gemini Live
# session stops at ~15 min of audio (2 min once a lookAtPaper frame goes
# in), and every model turn is billed against the whole accumulated
# context. When the context passes the trigger, the oldest turns are
# dropped down to the target; the system instruction is kept.
LIVE_COMPRESSION_TRIGGER_TOKENS = 25_600
LIVE_COMPRESSION_TARGET_TOKENS = 12_800


# How closely Gemini Live looks at images (the paper photos). The SDK
# default is a coarse look; "high" spends more tokens per photo for finer
# detail. GEMINI_LIVE_MEDIA_RESOLUTION=low|medium|high|default. If a live
# model refuses the setting, the tutor reconnects without it.
_MEDIA_RESOLUTIONS = {
    "low": types.MediaResolution.MEDIA_RESOLUTION_LOW,
    "medium": types.MediaResolution.MEDIA_RESOLUTION_MEDIUM,
    "high": types.MediaResolution.MEDIA_RESOLUTION_HIGH,
}


def live_media_resolution() -> types.MediaResolution | None:
    raw = os.environ.get("GEMINI_LIVE_MEDIA_RESOLUTION", "high").strip().lower()
    return _MEDIA_RESOLUTIONS.get(raw)


# Gemini's voice activity detection. The default
# start sensitivity treats a lot of room noise (TV, siblings, a chair
# scrape) as the student talking, which also cuts the tutor off mid
# sentence. Low start sensitivity plus a short run of speech before a turn
# counts filters that out; end sensitivity stays at the default so the
# tutor doesn't wait longer to answer. The browser's silence gate does the
# first pass (frontend/silence-gate.js).
# GEMINI_VAD_START_SENSITIVITY=low|high|default, GEMINI_VAD_PREFIX_MS.
_START_SENSITIVITIES = {
    "low": types.StartSensitivity.START_SENSITIVITY_LOW,
    "high": types.StartSensitivity.START_SENSITIVITY_HIGH,
}
LIVE_VAD_PREFIX_MS = 200


def live_activity_detection() -> types.AutomaticActivityDetection:
    raw = os.environ.get("GEMINI_VAD_START_SENSITIVITY", "low").strip().lower()
    try:
        prefix = int(os.environ.get("GEMINI_VAD_PREFIX_MS", LIVE_VAD_PREFIX_MS))
    except ValueError:
        prefix = LIVE_VAD_PREFIX_MS
    return types.AutomaticActivityDetection(
        start_of_speech_sensitivity=_START_SENSITIVITIES.get(raw),
        prefix_padding_ms=prefix if prefix > 0 else None,
    )


def live_speech_config(voice: str | None) -> types.SpeechConfig | None:
    """Prebuilt voice for a live session; None keeps the model default."""
    if not voice:
        return None
    return types.SpeechConfig(
        voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
        )
    )


def live_context_compression() -> types.ContextWindowCompressionConfig:
    return types.ContextWindowCompressionConfig(
        trigger_tokens=LIVE_COMPRESSION_TRIGGER_TOKENS,
        sliding_window=types.SlidingWindow(target_tokens=LIVE_COMPRESSION_TARGET_TOKENS),
    )


class GeminiLive:
    """One per process. ``client`` is shared; each /ws gets its own live
    session."""

    def __init__(self, api_key: str, *, live_model: str = DEFAULT_LIVE_MODEL) -> None:
        self.api_key = api_key
        # google-genai 3.x defaults to API version v1, which has no Live
        # websocket: every live.connect gets "HTTP 404". v1beta has both
        # Live and the plain calls, so pin it.
        self.client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(api_version="v1beta")
        )
        self.live_model = live_model

    async def generate(self, model: str, prompt: str) -> str:
        """Plain-text Gemini call (the parent progress report). Transient
        failures (429 / 5xx / timeouts) are retried with backoff."""
        response = await retry_async(
            lambda: self.client.aio.models.generate_content(model=model, contents=prompt)
        )
        return response.text or ""

    # ---------- Live session ----------

    @asynccontextmanager
    async def tutor_session(
        self,
        *,
        animations: bool = False,
        voice: str | None = None,
        learner_note: str = "",
        model: str | None = None,
    ) -> AsyncIterator[Any]:
        """Gemini Live session for the blackboard homework tutor.

        The tutor's tools are lookAtPaper + the blackboard (see tutor_mode).
        Session resumption is on, and the yielded session reconnects by
        itself when Gemini drops the connection (about every 10 minutes),
        so a sitting isn't cut short. See live_resume.

        ``voice`` is a Gemini prebuilt voice name (voices.py, the board's
        Voice menu); None keeps the model's default voice. ``learner_note``
        is the learner section of the prompt (mastery.tutor_note).
        ``model`` overrides ``live_model`` for this session (pick_live_model).
        """

        live_model = model or self.live_model
        media = live_media_resolution()

        def connect(handle: str | None):
            config = types.LiveConnectConfig(
                media_resolution=media,
                response_modalities=["AUDIO"],
                speech_config=live_speech_config(voice),
                realtime_input_config=types.RealtimeInputConfig(
                    automatic_activity_detection=live_activity_detection(),
                ),
                output_audio_transcription=types.AudioTranscriptionConfig(),
                input_audio_transcription=types.AudioTranscriptionConfig(),
                context_window_compression=live_context_compression(),
                session_resumption=types.SessionResumptionConfig(handle=handle),
                tools=build_tutor_tool_declarations(animations=animations),
                system_instruction=types.Content(
                    parts=[types.Part(text=build_tutor_system_instruction(animations=animations, learner_note=learner_note))]
                ),
            )
            return self.client.aio.live.connect(model=live_model, config=config)

        # A voice or image setting this live model doesn't take: retry
        # without the voice first (the default one still works), then
        # without the image resolution.
        while True:
            try:
                session = await open_resumable(connect)
                break
            except Exception as exc:
                log.warning("live connect failed: %s: %s", type(exc).__name__, exc)
                if voice is not None:
                    log.warning("live model refused voice=%s; retrying with the default voice", voice)
                    voice = None
                elif media is not None:
                    log.warning("live model refused media_resolution=%s; retrying without it", media.value)
                    media = None
                else:
                    raise
        try:
            yield session
        finally:
            await session.aclose()
