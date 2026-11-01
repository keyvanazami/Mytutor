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

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Awaitable, Callable

import httpx
from google import genai
from google.genai import types

from .critic import DEFAULT_CRITIC_ROUNDS, improve_lesson
from .image_search import search_wikimedia_images
from .lesson import (
    DEFAULT_LESSON_MODEL,
    normalize_level,
    synthesize_lesson,
    synthesize_quiz,
)
from .live_resume import open_resumable
from .live_tools import (
    build_debate_system_instruction,
    build_debate_tool_declarations,
    build_live_system_instruction,
    build_live_tool_declarations,
)
from .research import (
    DEFAULT_SOURCES,
    SOURCE_LABELS,
    gather_sources,
    normalize_source_ids,
)
from .retry import retry_async
from .run_log import RunLog, current_run_log
from .tutor_mode import build_tutor_system_instruction, build_tutor_tool_declarations
from .visual_generator import DEFAULT_VISUAL_MODEL
from .visual_router import route_visual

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


ProgressCb = Callable[[str, str, dict[str, Any]], None] | Callable[[str, str, dict[str, Any]], Awaitable[None]]


class LessonAgent:
    """Centralized Gemini orchestration.

    One agent per process. The ``client`` is reusable across requests; only
    the Live session is per-WebSocket.
    """

    def __init__(
        self,
        api_key: str,
        *,
        lesson_model: str = DEFAULT_LESSON_MODEL,
        visual_model: str = DEFAULT_VISUAL_MODEL,
        live_model: str = DEFAULT_LIVE_MODEL,
        critic_rounds: int = DEFAULT_CRITIC_ROUNDS,
    ) -> None:
        self.api_key = api_key
        self.client = genai.Client(api_key=api_key)
        self.lesson_model = lesson_model
        self.visual_model = visual_model
        self.live_model = live_model
        self.critic_rounds = critic_rounds
        # Reusable HTTP client for Wikimedia + research providers — pooling
        # connections is one of the wins we want to expose in the perf
        # comparison.
        self._http: httpx.AsyncClient | None = None

    # ---------- HTTP client lifecycle ----------

    async def _ensure_http(self) -> httpx.AsyncClient:
        if self._http is None:
            # User-Agent is REQUIRED by Wikimedia (Wikipedia API + Commons) —
            # they 403 default httpx requests as of late 2025
            # (https://phabricator.wikimedia.org/T400119). Setting an
            # identifying UA on the shared client also satisfies arXiv and
            # OpenAlex's polite-pool guidance.
            ua = os.environ.get(
                "WIKIMEDIA_USER_AGENT",
                "live-test-lesson-builder/0.1 (+https://github.com/anthropic/claude-code-live-test)",
            )
            self._http = httpx.AsyncClient(
                headers={"User-Agent": ua, "Accept": "application/json"},
                timeout=10.0,
            )
        return self._http

    async def aclose(self) -> None:
        if self._http is not None:
            await self._http.aclose()
            self._http = None

    # ---------- Model interactions (the "agent" surface) ----------

    @staticmethod
    def _on_retry(stage: str):
        run_log = current_run_log.get()
        return run_log.retry_hook(stage) if run_log is not None else None

    async def generate(self, model: str, prompt: str) -> str:
        """Plain-text Gemini call. Returns response.text.

        Transient failures (429 / 5xx / timeouts) are retried with backoff.
        """
        response = await retry_async(
            lambda: self.client.aio.models.generate_content(model=model, contents=prompt),
            on_retry=self._on_retry("generate"),
        )
        return response.text or ""

    async def generate_with_tool(
        self, model: str, prompt: str, tool_decl: dict
    ) -> dict:
        """Function-calling Gemini call. Returns a normalized dict.

        The dict has shape ``{"text": str, "function_calls": [{"name", "args"}]}``
        so the visual_router doesn't depend on SDK types.
        """
        fn_decl = types.FunctionDeclaration(
            name=tool_decl["name"],
            description=tool_decl["description"],
            parameters=tool_decl["parameters"],
        )
        config = types.GenerateContentConfig(
            tools=[types.Tool(function_declarations=[fn_decl])]
        )
        response = await retry_async(
            lambda: self.client.aio.models.generate_content(
                model=model, contents=prompt, config=config
            ),
            on_retry=self._on_retry("generate_with_tool"),
        )
        return {
            "text": response.text or "",
            "function_calls": [
                {"name": fc.name, "args": dict(fc.args or {})}
                for fc in (response.function_calls or [])
            ],
        }

    async def search_images(self, query: str, num: int = 3) -> list[dict]:
        """Wikimedia Commons image search using the agent's pooled HTTP client."""
        client = await self._ensure_http()
        return await search_wikimedia_images(query, num, client=client)

    async def gather_sources(
        self, query: str, *, source_ids: list[str]
    ) -> dict[str, list[dict]]:
        """Research aggregation using the pooled HTTP client."""
        client = await self._ensure_http()
        return await gather_sources(query, sources=source_ids, client=client)

    # ---------- High-level pipeline ----------

    async def build_lesson(
        self,
        topic: str,
        *,
        level: str = "enthusiast",
        source_ids: list[str] | None = None,
        on_progress: ProgressCb | None = None,
    ) -> dict:
        """Full lesson pipeline. Mirrors POST /api/lesson in the JS server.

        Returns the lesson record (with extra ``visuals`` and ``visual_kinds``
        fields keyed by paragraph index — the server caches and serves these
        as JS modules), plus ``critique`` and a ``run_log`` summary.
        """
        run_log = RunLog(topic)
        token = current_run_log.set(run_log)
        try:
            result = await self._build_lesson(
                topic, level=level, source_ids=source_ids, on_progress=on_progress, run_log=run_log
            )
        except BaseException as err:
            run_log.finish(error=err)
            raise
        else:
            run_log.finish()
            result["run_log"] = run_log.to_dict()
            return result
        finally:
            current_run_log.reset(token)
            try:
                await run_log.write()
            except OSError as err:
                log.warning("[agent] could not write run log %s: %s", run_log.run_id, err)

    async def _build_lesson(
        self,
        topic: str,
        *,
        level: str,
        source_ids: list[str] | None,
        on_progress: ProgressCb | None,
        run_log: RunLog,
    ) -> dict:
        norm_level = normalize_level(level)
        ids = normalize_source_ids(source_ids if source_ids is not None else list(DEFAULT_SOURCES))

        async def emit(phase: str, message: str, **extra: Any) -> None:
            if on_progress is None:
                return
            result = on_progress(phase, message, extra)
            if hasattr(result, "__await__"):
                await result  # type: ignore[func-returns-value]

        labels = " + ".join(SOURCE_LABELS.get(i, i) for i in ids)
        await emit("research", f'Searching {labels} for "{topic}"…', level=norm_level, sources=ids)

        async with run_log.stage("research"):
            sources = await self.gather_sources(topic, source_ids=ids)
        counts = ", ".join(f"{len(sources.get(i, []))} {SOURCE_LABELS.get(i, i)}" for i in ids)
        await emit("research_done", f"Found {counts or 'no'} source(s).", sources=ids)

        await emit("synthesize", f"Synthesizing 5 paragraphs at {norm_level} level…", level=norm_level)
        async with run_log.stage("synthesize"):
            lesson = await synthesize_lesson(
                self.generate, topic, sources, model=self.lesson_model, level=norm_level
            )
        await emit("synthesize_done", "Paragraphs ready.")

        critique: dict | None = None
        if self.critic_rounds > 0:
            await emit("critique", "Reviewing the lesson for accuracy and clarity…")
            async with run_log.stage("critique"):
                improved = await improve_lesson(
                    self.generate,
                    lesson["topic"],
                    lesson["paragraphs"],
                    sources,
                    model=self.lesson_model,
                    level=norm_level,
                    max_rounds=self.critic_rounds,
                    run_log=run_log,
                )
            lesson["paragraphs"] = improved["paragraphs"]
            critique = improved["critique"]
            if critique is None:
                msg = "Review unavailable; using the first draft."
            elif improved["revised"]:
                msg = f"Revised after review (score {critique['score']}/10)."
            else:
                msg = f"Review passed (score {critique['score']}/10)."
            await emit(
                "critique_done",
                msg,
                score=critique["score"] if critique else None,
                rounds=improved["rounds"],
                revised=improved["revised"],
            )

        await emit(
            "visuals",
            f"Generating {len(lesson['paragraphs'])} visuals + quiz (Wikimedia Commons + interactive JS)…",
        )

        # Quiz runs in parallel with the visuals. If it fails the lesson
        # is still usable without one.
        quiz_task = asyncio.create_task(
            synthesize_quiz(
                self.generate,
                lesson["topic"],
                lesson["paragraphs"],
                model=self.lesson_model,
                level=norm_level,
            )
        )

        # Per-paragraph visual generation runs in parallel — same as JS.
        async def one(idx: int, p: Any) -> tuple[int, dict]:
            text = p if isinstance(p, str) else p.get("text", "")
            result = await route_visual(
                generate=self.generate,
                generate_with_tool=self.generate_with_tool,
                image_search=self.search_images,
                paragraph_text=text,
                model=self.visual_model,
            )
            return idx, result

        async with run_log.stage("visuals"):
            visual_pairs = await asyncio.gather(
                *(one(i, p) for i, p in enumerate(lesson["paragraphs"]))
            )
        # Emit per-paragraph "done" events in completion order (already done; we
        # just emit after the gather to keep the wire format identical to JS).
        completed = 0
        for idx, result in sorted(visual_pairs, key=lambda x: x[0]):
            completed += 1
            if result["kind"] == "image":
                msg = (
                    f"Visual {completed} of {len(lesson['paragraphs'])}: "
                    f'Wikimedia photo "{result.get("meta", {}).get("query", "")}".'
                )
            else:
                msg = (
                    f"Visual {completed} of {len(lesson['paragraphs'])}: interactive diagram."
                )
            await emit(
                "visual_done",
                msg,
                index=idx,
                completed=completed,
                total=len(lesson["paragraphs"]),
                kind=result["kind"],
            )

        visuals: dict[int, str] = {idx: r["code"] for idx, r in visual_pairs}
        visual_kinds: dict[int, str] = {idx: r["kind"] for idx, r in visual_pairs}

        # Quiz was launched in parallel — await it now (already done by
        # the time visuals finish in practice, but await is needed to
        # collect the result).
        quiz = await quiz_task
        await emit(
            "quiz_done" if quiz else "quiz_skipped",
            f"Quiz ready ({len(quiz)} questions)." if quiz else "Quiz synthesis failed; lesson still usable.",
        )

        return {
            "topic": lesson["topic"],
            "paragraphs": lesson["paragraphs"],
            "sources": lesson["sources"],
            "source_ids": ids,
            "level": lesson["level"],
            "model": lesson["model"],
            "visuals": visuals,
            "visual_kinds": visual_kinds,
            "quiz": quiz,
            "critique": critique,
        }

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
