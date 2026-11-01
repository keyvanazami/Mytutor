"""OpenAI Realtime adapter — lets Go live and Debate run on GPT Realtime.

The browser speaks one wire protocol (Gemini Live's), so instead of
teaching the frontend a second one this module exposes the subset of the
``google.genai`` live-session surface that ``server.py`` uses:

  * ``send_client_content(turns=..., turn_complete=...)``
  * ``send_realtime_input(audio=... | text=...)``
  * ``send_tool_response(function_responses=[...])``
  * ``receive()`` — yields Gemini-shaped dicts (``serverContent`` /
    ``toolCall``) translated from OpenAI Realtime server events.

Audio: the browser sends 16 kHz PCM16 (what Gemini wants); OpenAI's
Realtime API takes 24 kHz, so input is upsampled here. Output is 24 kHz
PCM16 on both providers, so it passes straight through.

Only the auto-VAD modes (live + debate) are supported. The half-duplex
reader relies on Gemini's manual activity signals and stays Gemini-only.
"""
from __future__ import annotations

import array
import asyncio
import base64
import json
import logging
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Iterable

from websockets.asyncio.client import connect

log = logging.getLogger(__name__)

DEFAULT_OPENAI_REALTIME_MODEL = os.environ.get("OPENAI_REALTIME_MODEL", "gpt-realtime")
DEFAULT_OPENAI_REALTIME_VOICE = os.environ.get("OPENAI_REALTIME_VOICE", "marin")
OPENAI_REALTIME_URL = os.environ.get(
    "OPENAI_REALTIME_URL", "wss://api.openai.com/v1/realtime"
)
OPENAI_TRANSCRIBE_MODEL = os.environ.get("OPENAI_TRANSCRIBE_MODEL", "gpt-4o-mini-transcribe")

INPUT_RATE = 16000
OPENAI_RATE = 24000

# Turn detection. server_vad's default 0.5 threshold lets room noise start
# a turn (and interrupt the tutor); 0.6 needs clearer speech. The
# near_field noise reduction cleans the mic audio before the VAD and the
# model hear it (laptop/iPad mic close to the student). OPENAI_VAD_THRESHOLD
# tunes it; OPENAI_NOISE_REDUCTION=near_field|far_field|off.
try:
    OPENAI_VAD_THRESHOLD = float(os.environ.get("OPENAI_VAD_THRESHOLD", "0.6"))
except ValueError:
    OPENAI_VAD_THRESHOLD = 0.6
OPENAI_NOISE_REDUCTION = os.environ.get("OPENAI_NOISE_REDUCTION", "near_field").strip().lower()


def openai_audio_input_config() -> dict:
    cfg: dict = {
        "format": {"type": "audio/pcm", "rate": OPENAI_RATE},
        "turn_detection": {
            "type": "server_vad",
            "threshold": OPENAI_VAD_THRESHOLD,
            "prefix_padding_ms": 300,
            "silence_duration_ms": 500,
        },
        "transcription": {"model": OPENAI_TRANSCRIBE_MODEL},
    }
    if OPENAI_NOISE_REDUCTION in ("near_field", "far_field"):
        cfg["noise_reduction"] = {"type": OPENAI_NOISE_REDUCTION}
    return cfg


# ---------- Pure helpers (unit-testable without a network) ----------

def resample_pcm16(data: bytes, src_rate: int = INPUT_RATE, dst_rate: int = OPENAI_RATE) -> bytes:
    """Linear-interpolation resample of little-endian mono PCM16."""
    if src_rate == dst_rate or not data:
        return data
    src = array.array("h")
    src.frombytes(data[: len(data) - (len(data) % 2)])
    n_src = len(src)
    if n_src == 0:
        return b""
    n_dst = max(1, (n_src * dst_rate) // src_rate)
    step = src_rate / dst_rate
    out = array.array("h", bytes(2 * n_dst))
    last = n_src - 1
    for i in range(n_dst):
        pos = i * step
        j = int(pos)
        if j >= last:
            out[i] = src[last]
            continue
        frac = pos - j
        out[i] = int(src[j] + (src[j + 1] - src[j]) * frac)
    return out.tobytes()


def _lower_schema(schema: Any) -> Any:
    """Gemini schemas use upper-case type names; JSON Schema wants lower."""
    if isinstance(schema, dict):
        out = {}
        for k, v in schema.items():
            if k == "type" and isinstance(v, str):
                out[k] = v.lower()
            else:
                out[k] = _lower_schema(v)
        return out
    if isinstance(schema, list):
        return [_lower_schema(v) for v in schema]
    return schema


def gemini_tools_to_openai(tools: Iterable[Any]) -> list[dict]:
    """Convert ``types.Tool`` function declarations to Realtime tool dicts."""
    out: list[dict] = []
    for tool in tools or []:
        for fd in getattr(tool, "function_declarations", None) or []:
            params: dict = {"type": "object", "properties": {}}
            if fd.parameters is not None:
                params = _lower_schema(
                    fd.parameters.model_dump(mode="json", exclude_none=True)
                )
                params.setdefault("properties", {})
            out.append(
                {
                    "type": "function",
                    "name": fd.name,
                    "description": fd.description or "",
                    "parameters": params,
                }
            )
    return out


def _turns_text(turns: Any) -> str:
    """Flatten a Gemini ``turns`` value (dict or list of dicts) to text."""
    items = turns if isinstance(turns, list) else [turns]
    chunks: list[str] = []
    for t in items:
        if not isinstance(t, dict):
            continue
        for p in t.get("parts") or []:
            if isinstance(p, dict) and p.get("text"):
                chunks.append(p["text"])
    return "\n".join(chunks)


def translate_event(event: dict) -> list[dict]:
    """Map one OpenAI Realtime server event to zero or more Gemini payloads.

    Handles both the GA event names (``response.output_audio.delta``) and
    the older beta names (``response.audio.delta``).
    """
    t = event.get("type", "")
    if t in ("response.output_audio.delta", "response.audio.delta"):
        delta = event.get("delta")
        if not delta:
            return []
        return [
            {
                "serverContent": {
                    "modelTurn": {
                        "parts": [
                            {"inlineData": {"mimeType": "audio/pcm;rate=24000", "data": delta}}
                        ]
                    }
                }
            }
        ]
    if t in ("response.output_audio_transcript.delta", "response.audio_transcript.delta"):
        delta = event.get("delta")
        return [{"serverContent": {"outputTranscription": {"text": delta}}}] if delta else []
    if t == "conversation.item.input_audio_transcription.completed":
        text = (event.get("transcript") or "").strip()
        return [{"serverContent": {"inputTranscription": {"text": text}}}] if text else []
    if t == "input_audio_buffer.speech_started":
        return [{"serverContent": {"interrupted": True}}]
    if t == "response.function_call_arguments.done":
        try:
            args = json.loads(event.get("arguments") or "{}")
        except json.JSONDecodeError:
            args = {}
        return [
            {
                "toolCall": {
                    "functionCalls": [
                        {
                            "id": event.get("call_id"),
                            "name": event.get("name"),
                            "args": args if isinstance(args, dict) else {},
                        }
                    ]
                }
            }
        ]
    if t == "response.done":
        return [{"serverContent": {"turnComplete": True}}]
    return []


# ---------- Session ----------

class OpenAIRealtimeSession:
    """One OpenAI Realtime WebSocket, wearing a Gemini live-session API."""

    def __init__(self, ws: Any) -> None:
        self._ws = ws
        self._closed = False
        # Response bookkeeping: OpenAI rejects response.create while a
        # response is still in flight, and a turn with several tool calls
        # should get one follow-up response after all outputs are in.
        self._response_active = False
        self._pending_calls: set[str] = set()
        self._want_response = False
        self._lock = asyncio.Lock()
        # lookAtPaper photo (data URL) waiting for its tool_response. The
        # browser sends paper_frame first, then the function output.
        self._pending_image: str | None = None

    async def _send(self, event: dict) -> None:
        await self._ws.send(json.dumps(event))

    async def _request_response(self) -> None:
        async with self._lock:
            if self._response_active or self._pending_calls:
                self._want_response = True
                return
            self._want_response = False
            self._response_active = True
            await self._send({"type": "response.create"})

    # --- Gemini-compatible send surface ---

    async def send_client_content(self, *, turns: Any, turn_complete: bool = True) -> None:
        text = _turns_text(turns)
        if text:
            await self._send(
                {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_text", "text": text}],
                    },
                }
            )
        if turn_complete:
            await self._request_response()

    async def send_realtime_input(
        self,
        *,
        audio: dict | None = None,
        text: str | None = None,
        activity_start: Any = None,
        activity_end: Any = None,
        audio_stream_end: Any = None,
        video: Any = None,
    ) -> None:
        if video is not None:
            data = video.get("data") if isinstance(video, dict) else getattr(video, "data", None)
            mime = (
                video.get("mime_type") if isinstance(video, dict) else getattr(video, "mime_type", None)
            ) or "image/jpeg"
            if data:
                b64 = base64.b64encode(data).decode("ascii")
                self._pending_image = f"data:{mime};base64,{b64}"
        elif audio is not None:
            pcm = resample_pcm16(audio.get("data") or b"")
            if pcm:
                await self._send(
                    {
                        "type": "input_audio_buffer.append",
                        "audio": base64.b64encode(pcm).decode("ascii"),
                    }
                )
        elif text:
            await self.send_client_content(
                turns={"role": "user", "parts": [{"text": text}]}, turn_complete=True
            )
        # activity_start / activity_end / audio_stream_end: server VAD owns
        # turn-taking here, and it already heard the gate's trailing silence.

    async def add_image(self, data: bytes, mime_type: str = "image/jpeg") -> None:
        """Add a photo to the conversation without asking for a response
        (tutor mode's paper_update, sent when the pen stops)."""
        b64 = base64.b64encode(data).decode("ascii")
        await self._send(
            {
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_image", "image_url": f"data:{mime_type};base64,{b64}"}],
                },
            }
        )

    async def send_tool_response(self, *, function_responses: list[dict]) -> None:
        for fr in function_responses or []:
            call_id = fr.get("id")
            await self._send(
                {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "function_call_output",
                        "call_id": call_id,
                        "output": json.dumps(fr.get("response") or {}),
                    },
                }
            )
            self._pending_calls.discard(call_id)
        if self._pending_image:
            # Same order as openaiPaperResponseEvents() in paper-capture.js:
            # function output, then the photo as a user image, then respond.
            await self._send(
                {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_image", "image_url": self._pending_image}],
                    },
                }
            )
            self._pending_image = None
        await self._request_response()

    # --- Receive ---

    async def receive(self) -> AsyncIterator[dict]:
        """Yield Gemini-shaped payloads until the upstream socket closes."""
        async for raw in self._ws:
            try:
                event = json.loads(raw)
            except (TypeError, json.JSONDecodeError):
                continue
            t = event.get("type", "")
            if t == "error":
                err = event.get("error") or {}
                # Benign race: we asked for a response while one was active.
                if err.get("code") == "conversation_already_has_active_response":
                    continue
                raise RuntimeError(err.get("message") or json.dumps(err))
            if t == "response.created":
                self._response_active = True
            elif t == "response.function_call_arguments.done" and event.get("call_id"):
                self._pending_calls.add(event["call_id"])
            elif t == "response.done":
                self._response_active = False
            for payload in translate_event(event):
                yield payload
            if t == "response.done" and self._want_response:
                await self._request_response()


@asynccontextmanager
async def openai_realtime_session(
    *,
    api_key: str,
    instructions: str,
    tools: list[Any],
    model: str = DEFAULT_OPENAI_REALTIME_MODEL,
    voice: str = DEFAULT_OPENAI_REALTIME_VOICE,
    url: str = OPENAI_REALTIME_URL,
) -> AsyncIterator[OpenAIRealtimeSession]:
    """Open an auto-VAD OpenAI Realtime session configured like live/debate."""
    async with connect(
        f"{url}?model={model}",
        additional_headers={"Authorization": f"Bearer {api_key}"},
        max_size=None,
    ) as ws:
        await ws.send(
            json.dumps(
                {
                    "type": "session.update",
                    "session": {
                        "type": "realtime",
                        "model": model,
                        "instructions": instructions,
                        "output_modalities": ["audio"],
                        "audio": {
                            "input": openai_audio_input_config(),
                            "output": {
                                "format": {"type": "audio/pcm", "rate": OPENAI_RATE},
                                "voice": voice,
                            },
                        },
                        "tools": gemini_tools_to_openai(tools),
                        "tool_choice": "auto",
                    },
                }
            )
        )
        yield OpenAIRealtimeSession(ws)
