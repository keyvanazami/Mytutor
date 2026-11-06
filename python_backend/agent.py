"""LessonAgent — the single home for all Gemini model interactions.

Everything that talks to the Gemini API lives in this class:
  * plain-text generation (used for lesson synthesis + JS-visual prompts)
  * tool-calling (used by the visual router to decide image vs diagram)
  * Wikimedia image search wrapper (the tool's implementation)
  * the full lesson pipeline (research → synthesize → route_visual ×N)
  * Live session opener for the WS audio relay

The HTTP / WebSocket layer in ``server.py`` is intentionally thin — it
just routes requests to agent methods and forwards messages. This makes
the JS-vs-Python comparison apples-to-apples: the agent here corresponds
exactly to the inline calls in ``backend/server.js``.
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
from .live_tools import (
    build_debate_system_instruction,
    build_debate_tool_declarations,
    build_live_system_instruction,
    build_live_tool_declarations,
)
from .tutor_mode import build_tutor_system_instruction, build_tutor_tool_declarations

log = logging.getLogger(__name__)

# gemini-2.5-flash-preview-native-audio-dialog was shut down on
# 2025-10-20. gemini-3.8-live is the GA live model (2026-09-15); if it
# misbehaves, GEMINI_LIVE_MODEL=gemini-2.5-flash-native-audio-preview-12-2025
# works until that preview shuts down (2026-11-17).
DEFAULT_LIVE_MODEL = os.environ.get("GEMINI_LIVE_MODEL", "gemini-3.8-live")

# Sliding-window compression for Go live / Debate. Without it a Gemini Live
# session stops at ~15 min of audio (2 min once a lookAtPaper frame goes
# in), and every model turn is billed against the whole accumulated
# context. When the context passes the trigger, the oldest turns are
# dropped down to the target; the system instruction (lesson text) is kept.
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


# Gemini's voice activity detection for the auto-VAD modes. The default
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


class LessonAgent:
    """Centralized Gemini orchestration.

    One agent per process. The ``client`` is reusable across requests; only
    the Live session is per-WebSocket.
    """

    def __init__(self, api_key: str, *, live_model: str = DEFAULT_LIVE_MODEL) -> None:
        self.api_key = api_key
        self.client = genai.Client(api_key=api_key)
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
    async def live_session(self) -> AsyncIterator[Any]:
        """Open a Gemini Live session with the same config as the JS path.

        Manual VAD (the state machine controls activity start/end), audio
        response modality, and output audio transcription side-stream so the
        frontend can compute resume slices.
        """
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            realtime_input_config=types.RealtimeInputConfig(
                automatic_activity_detection=types.AutomaticActivityDetection(
                    disabled=True
                ),
            ),
            output_audio_transcription=types.AudioTranscriptionConfig(),
        )
        async with self.client.aio.live.connect(
            model=self.live_model, config=config
        ) as session:
            yield session

    @asynccontextmanager
    async def live_session_full(
        self,
        *,
        topic: str | None,
        paragraphs: list,
        source_ids: list[str] | None,
        level: str | None,
        start_index: int = 0,
        quiz: list[dict] | None = None,
    ) -> AsyncIterator[Any]:
        """Open a Live session for *full conversational* mode.

        Differences vs ``live_session``:
          * Automatic VAD enabled (model decides the turn structure).
          * Function tools declared (nextParagraph, prevParagraph,
            gotoParagraph, searchSources).
          * System instruction injects the lesson paragraphs + the
            learner's currently-viewed index.
          * Input transcription on (UI shows what the user said too).
        """
        instruction = build_live_system_instruction(
            topic=topic,
            paragraphs=paragraphs,
            source_ids=source_ids,
            level=level,
            start_index=start_index,
            quiz=quiz,
        )
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            realtime_input_config=types.RealtimeInputConfig(
                automatic_activity_detection=live_activity_detection(),
            ),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            input_audio_transcription=types.AudioTranscriptionConfig(),
            context_window_compression=live_context_compression(),
            tools=build_live_tool_declarations(),
            system_instruction=types.Content(parts=[types.Part(text=instruction)]),
        )
        async with self.client.aio.live.connect(
            model=self.live_model, config=config
        ) as session:
            yield session

    @asynccontextmanager
    async def tutor_session(self, *, animations: bool = False, voice: str | None = None) -> AsyncIterator[Any]:
        """Gemini Live session for the blackboard homework tutor.

        Same live config as ``live_session_full`` but with no lesson: the
        tutor's tools are lookAtPaper + the blackboard (see tutor_mode).
        Session resumption is on, and the yielded session reconnects by
        itself when Gemini drops the connection (about every 10 minutes),
        so a sitting isn't cut short. See live_resume.

        ``voice`` is a Gemini prebuilt voice name (voices.py, the board's
        Voice menu); None keeps the model's default voice.
        """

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
                    parts=[types.Part(text=build_tutor_system_instruction(animations=animations))]
                ),
            )
            return self.client.aio.live.connect(model=self.live_model, config=config)

        # A voice or image setting this live model doesn't take: retry
        # without the voice first (the default one still works), then
        # without the image resolution.
        while True:
            try:
                session = await open_resumable(connect)
                break
            except Exception:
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

    @asynccontextmanager
    async def debate_session(
        self,
        *,
        topic: str | None,
        paragraphs: list,
        source_ids: list[str] | None,
        level: str | None,
    ) -> AsyncIterator[Any]:
        """Open a Gemini Live session configured for interactive debate.

        Auto-VAD on, audio modality, both transcriptions on. Tools: the
        codegen-backed presentInteractiveQuestion + searchSources. Slide
        navigation tools are intentionally omitted (slides are hidden).
        """
        instruction = build_debate_system_instruction(
            topic=topic,
            paragraphs=paragraphs,
            source_ids=source_ids,
            level=level,
        )
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            realtime_input_config=types.RealtimeInputConfig(
                automatic_activity_detection=live_activity_detection(),
            ),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            input_audio_transcription=types.AudioTranscriptionConfig(),
            context_window_compression=live_context_compression(),
            tools=build_debate_tool_declarations(),
            system_instruction=types.Content(parts=[types.Part(text=instruction)]),
        )
        async with self.client.aio.live.connect(
            model=self.live_model, config=config
        ) as session:
            yield session
