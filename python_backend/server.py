"""FastAPI app — wire-compatible mirror of ``backend/server.js``.

Routes:
  GET  /healthz                                 — health probe
  GET  /paragraphs.json                         — static paragraph fixture
  GET  /api/research?q=&sources=                — Wikipedia/arXiv/OpenAlex
  GET  /api/sources                             — registry for the UI
  POST /api/lesson                              — full pipeline
  GET  /lessons/:lessonId/visuals/paragraph-:idx.js
  WS   /ws                                      — Live API relay
                                                  (?provider=openai → GPT Realtime,
                                                   &capture=1 → session_capture)
  GET  /api/captures                            — captured debug sessions
  GET  /api/captures/:id.jsonl | :id.zip        — one capture (zip adds photos)
  GET  /api/animations/:key.mp4                 — tutor's Manim animations (animations.py)
  /api/parent/*                                 — PIN-protected progress reports
                                                  (parent.html)
  GET  /                                        — static frontend

Anything that touches Gemini goes through ``LessonAgent`` so the
JS-vs-Python comparison isolates model-interaction code in one place.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import secrets
import zipfile
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.genai import types
from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from .agent import DEFAULT_LIVE_MODEL, LessonAgent
from .animation_prebuild import (
    PREBUILD_ENABLED,
    AnimationPrebuilder,
    gemini_problem_identifier,
    prepared_note,
)
from .animations import (
    ANIMATIONS_PER_SESSION,
    AnimationStudio,
    animations_off_reason,
    build_studio,
    failed_note,
    is_valid_key,
    shown_note,
    shown_text,
    started_message,
)
from .lesson import DEFAULT_LESSON_MODEL, normalize_level
from .lesson_store import create_lesson_store
from .live_tools import (
    build_debate_system_instruction,
    build_debate_tool_declarations,
    build_live_system_instruction,
    build_live_tool_declarations,
)
from .paper_reader import (
    DEFAULT_PAPER_MODEL,
    PAPER_READ_ENABLED,
    PAPER_READ_LATE_LIMIT,
    PageReader,
    answer_after_read,
    gemini_reader,
    look_still_reading,
    pending_note,
    reading_note,
    tool_page_text,
)
from .progress_report import DEFAULT_REPORT_MODEL, build_progress_report
from .progress_store import ProgressStore
from .tutor_transcript import TutorTranscript
from .voices import pick_voice, voice_catalog
from .openai_realtime import DEFAULT_OPENAI_REALTIME_MODEL, openai_realtime_session
from .tutor_mode import (
    ANIMATION_TOOL_NAME,
    BOARD_REMINDER,
    BOARD_REMINDER_TURNS,
    BOARD_SHOWN_NOTE,
    BOARD_TOOL_NAMES,
    PAPER_NUDGE_TEXT,
    focus_away_text,
    focus_back_text,
    build_tutor_system_instruction,
    build_tutor_tool_declarations,
)
from .session_capture import SessionCapture, capture_dir, is_valid_session_id, list_captures
from .research import SOURCE_IDS, SOURCE_LABELS, normalize_source_ids
from .visual_generator import DEFAULT_VISUAL_MODEL

log = logging.getLogger("python_backend.server")


def _to_standard_b64(s: str) -> str:
    """URL-safe base64 (no-pad) → standard base64 with padding.

    The Python google-genai SDK serializes ``bytes`` fields via Pydantic
    v2's ``ser_json_bytes='base64'``, which emits URL-safe base64 (`-`/`_`)
    *without* padding. The browser's ``atob()`` requires standard base64
    (`+`/`/`) *with* padding — without this conversion the audio chunks
    arrive but the frontend can't decode them, so playback is silent.
    """
    pad = "=" * (-len(s) % 4)
    raw = base64.urlsafe_b64decode(s + pad)
    return base64.b64encode(raw).decode("ascii")


def _normalize_inline_data(payload: Any) -> None:
    """Walk the payload tree in-place, fixing any inlineData.data fields."""
    if isinstance(payload, dict):
        for k, v in payload.items():
            if k in ("inlineData", "inline_data") and isinstance(v, dict):
                data = v.get("data")
                if isinstance(data, str) and data and (
                    "-" in data or "_" in data or len(data) % 4 != 0
                ):
                    try:
                        v["data"] = _to_standard_b64(data)
                    except Exception:  # noqa: BLE001
                        pass  # leave as-is; frontend will skip the chunk
            else:
                _normalize_inline_data(v)
    elif isinstance(payload, list):
        for item in payload:
            _normalize_inline_data(item)

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    log.warning(
        "[server] GEMINI_API_KEY is not set. Gemini sessions and /api/lesson will fail."
    )

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

MAX_LESSONS = 8
TOPIC_CAP = 200
# Page reading vs the live tutor (see after_paper_update): student words
# this close before a pushed photo count as asking about it, and the
# answer waits at most this long for the tutor's "let me look" to end.
ASKED_JUST_BEFORE = 3.0
READ_ANSWER_WAIT = 6.0
# More tutor words than this since the student spoke means it already
# answered, not just "let me take a close look"; no second answer.
ALREADY_ANSWERED_WORDS = 8

# In-memory lesson cache. OrderedDict gives us insertion-order + O(1) move/popitem.
lessons: "OrderedDict[str, dict]" = OrderedDict()
# Set of currently-connected WebSockets — used for broadcasting lesson_progress.
live_clients: set[WebSocket] = set()
# Single shared agent instance per process.
agent: LessonAgent | None = None
# Pluggable persistence layer (swappable via LESSON_STORE env). See
# python_backend/lesson_store.py — defaults to a disk-backed store under
# ./saved-lessons. Cache (above) is volatile; this is durable.
lesson_store = create_lesson_store()
# Parent progress reports (opt-in from /parent.html). See progress_store.py.
progress_store = ProgressStore()
# Report builds run after the tutor WS closes; hold refs so they aren't GC'd.
_report_tasks: set[asyncio.Task] = set()
# Manim animations for the tutor (None when manim isn't installed).
PREPARED_READY_MESSAGE = (
    "The prepared animation is going on the board now. Say one short line "
    "like 'Watch this' and wait for the note that it is playing."
)
studio: AnimationStudio | None = None


def _evict_if_needed() -> None:
    while len(lessons) > MAX_LESSONS:
        lessons.popitem(last=False)


def _new_lesson_id() -> str:
    return secrets.token_hex(6)  # 12 hex chars, matches JS


async def _broadcast_progress(phase: str, message: str, extra: dict[str, Any] | None = None) -> None:
    payload = json.dumps(
        {"type": "lesson_progress", "phase": phase, "message": message, **(extra or {})}
    )
    dead: list[WebSocket] = []
    for ws in live_clients:
        try:
            await ws.send_text(payload)
        except Exception:  # noqa: BLE001
            dead.append(ws)
    for ws in dead:
        live_clients.discard(ws)


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    global agent, studio
    if API_KEY:
        agent = LessonAgent(API_KEY)
    studio = build_studio(getattr(agent, "client", None))
    log.info("[server] http://localhost:%s", os.environ.get("PORT", "3000"))
    log.info("[server] tutor tools: %s", tools_summary(tutor_tool_status()))
    log.info("[server] live model: %s", DEFAULT_LIVE_MODEL)
    log.info(
        "[server] openai realtime model: %s%s",
        DEFAULT_OPENAI_REALTIME_MODEL,
        "" if OPENAI_API_KEY else " (OPENAI_API_KEY not set)",
    )
    log.info("[server] lesson model: %s", DEFAULT_LESSON_MODEL)
    log.info("[server] visual model: %s", DEFAULT_VISUAL_MODEL)
    try:
        yield
    finally:
        if agent is not None:
            await agent.aclose()


app = FastAPI(lifespan=_lifespan)


def tutor_tool_status() -> list[dict[str, Any]]:
    """Which tutor tools this server offers, for the log and the Debug
    panel: every tool the live model gets, then the ones it doesn't get
    here (with why), then the server-side page reader."""
    animations = studio is not None
    out: list[dict[str, Any]] = []
    for tool in build_tutor_tool_declarations(animations=animations):
        for fd in tool.function_declarations or []:
            note = "LaTeX" if fd.name == ANIMATION_TOOL_NAME and studio.allow_latex else ""
            out.append({"name": fd.name, "ready": True, "note": note})
    if not animations:
        reason = animations_off_reason(getattr(agent, "client", None)) or "off"
        out.append({"name": ANIMATION_TOOL_NAME, "ready": False, "note": reason})
    # Drawing the problem's animation ahead of time (animation_prebuild).
    if not animations:
        prebuild_note = "needs explainWithAnimation"
    elif not PREBUILD_ENABLED:
        prebuild_note = "turned off (ANIMATION_PREBUILD=0)"
    elif not PAPER_READ_ENABLED:
        prebuild_note = "needs the page reader"
    else:
        prebuild_note = ""
    out.append({"name": "animation prebuild", "ready": not prebuild_note, "note": prebuild_note})
    if not PAPER_READ_ENABLED:
        reader_note = "turned off (PAPER_READ=0)"
    elif agent is None:
        reader_note = "no GEMINI_API_KEY"
    else:
        reader_note = ""
    out.append({"name": "page reader", "ready": not reader_note, "note": reader_note})
    return out


def tools_summary(tools: list[dict[str, Any]]) -> str:
    return ", ".join(
        t["name"] + ("" if t["ready"] else " OFF") + (f" ({t['note']})" if t["note"] else "") for t in tools
    )


# ---------- Health + static helpers ----------

@app.get("/healthz")
async def healthz() -> dict:
    return {
        "ok": True,
        "model": DEFAULT_LIVE_MODEL,
        "hasKey": bool(API_KEY),
        "openaiModel": DEFAULT_OPENAI_REALTIME_MODEL,
        "hasOpenAIKey": bool(OPENAI_API_KEY),
        "animations": studio is not None,
        "tools": tutor_tool_status(),
        "voices": voice_catalog(),
        "backend": "python",
    }


@app.get("/paragraphs.json")
async def paragraphs_json() -> FileResponse:
    return FileResponse(PROJECT_ROOT / "paragraphs.json", media_type="application/json")


# ---------- /api/sources ----------

@app.get("/api/sources")
async def api_sources() -> dict:
    return {
        "sources": [{"id": sid, "label": SOURCE_LABELS[sid]} for sid in SOURCE_IDS],
        "default": list(SOURCE_IDS),
    }


# ---------- /api/research ----------

@app.get("/api/research")
async def api_research(
    q: str = Query(default=""),
    sources: str | None = Query(default=None),
) -> JSONResponse:
    query = (q or "")[:TOPIC_CAP].strip()
    if not query:
        return JSONResponse({"error": "missing query parameter `q`"}, status_code=400)
    requested = sources.split(",") if isinstance(sources, str) else None
    source_ids = normalize_source_ids(requested)
    if agent is None:
        # Research endpoints don't need the API key, but we want the pooled
        # HTTP client. Fall back to a one-shot agent-less call.
        from .research import gather_sources as _gather

        try:
            payload = await _gather(query, sources=source_ids)
        except Exception as err:  # noqa: BLE001
            return JSONResponse({"error": str(err)}, status_code=500)
    else:
        try:
            payload = await agent.gather_sources(query, source_ids=source_ids)
        except Exception as err:  # noqa: BLE001
            return JSONResponse({"error": str(err)}, status_code=500)
    return JSONResponse({"query": query, "sources": source_ids, **payload})


# ---------- /api/lesson ----------

@app.post("/api/lesson")
async def api_lesson(request: Request) -> JSONResponse:
    if agent is None:
        return JSONResponse(
            {"error": "Server has no GEMINI_API_KEY configured."}, status_code=503
        )
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        body = {}
    topic = str((body or {}).get("topic") or "")[:TOPIC_CAP].strip()
    if not topic:
        return JSONResponse({"error": "missing or empty `topic`"}, status_code=400)
    level = normalize_level((body or {}).get("level"))
    source_ids = normalize_source_ids((body or {}).get("sources"))

    lesson_id = _new_lesson_id()

    async def progress(phase: str, message: str, extra: dict[str, Any]) -> None:
        merged = {"lessonId": lesson_id, **extra}
        await _broadcast_progress(phase, message, merged)

    try:
        result = await agent.build_lesson(
            topic, level=level, source_ids=source_ids, on_progress=progress
        )
    except Exception as err:  # noqa: BLE001
        msg = str(err)
        log.error("[server] /api/lesson failed: %s", msg)
        await _broadcast_progress("error", f"Build failed: {msg}", {"lessonId": lesson_id})
        return JSONResponse({"error": msg}, status_code=500)

    lessons[lesson_id] = {
        "topic": result["topic"],
        "paragraphs": result["paragraphs"],
        "sources": result["sources"],
        "sourceIds": result["source_ids"],
        "level": result["level"],
        "visuals": result["visuals"],
        "visual_kinds": result["visual_kinds"],
        "quiz": result.get("quiz") or None,
    }
    _evict_if_needed()

    await _broadcast_progress("done", "Lesson ready.", {"lessonId": lesson_id})

    return JSONResponse(
        {
            "lessonId": lesson_id,
            "topic": result["topic"],
            "paragraphs": result["paragraphs"],
            "sources": result["sources"],
            "sourceIds": result["source_ids"],
            "model": result["model"],
            "level": result["level"],
            "quiz": result.get("quiz") or None,
            "critique": result.get("critique"),
            "runId": (result.get("run_log") or {}).get("run_id"),
        }
    )


# ---------- /api/saved-lessons ----------
#
# Persistence endpoints (durable). Wire-compatible with the JS backend.
# The runtime in-memory `lessons` cache stays the source of truth for
# the visual route; Save copies cache → store, Load copies store → cache.


@app.get("/api/saved-lessons")
async def list_saved_lessons() -> JSONResponse:
    try:
        items = await lesson_store.list()
    except Exception as err:  # noqa: BLE001
        return JSONResponse({"error": str(err)}, status_code=500)
    return JSONResponse({"items": items})


@app.post("/api/saved-lessons/{lesson_id}")
async def save_lesson(lesson_id: str) -> JSONResponse:
    lesson = lessons.get(lesson_id)
    if not lesson:
        return JSONResponse(
            {"error": "lesson not in memory; rebuild before saving"},
            status_code=404,
        )
    try:
        manifest = await lesson_store.save(lesson_id, lesson)
    except Exception as err:  # noqa: BLE001
        return JSONResponse({"error": str(err)}, status_code=500)
    return JSONResponse(manifest)


@app.get("/api/saved-lessons/{lesson_id}")
async def load_saved_lesson(lesson_id: str) -> JSONResponse:
    try:
        lesson = await lesson_store.load(lesson_id)
    except Exception as err:  # noqa: BLE001
        return JSONResponse({"error": str(err)}, status_code=500)
    if not lesson:
        return JSONResponse({"error": "saved lesson not found"}, status_code=404)
    # Restore to cache so /lessons/:id/visuals/... keeps serving from memory.
    lessons[lesson_id] = {
        "topic": lesson["topic"],
        "paragraphs": lesson["paragraphs"],
        "sources": lesson["sources"],
        "sourceIds": lesson["sourceIds"],
        "level": lesson["level"],
        "visuals": lesson["visuals"],
        "visual_kinds": lesson["visual_kinds"],
        "quiz": lesson.get("quiz") or None,
    }
    _evict_if_needed()
    return JSONResponse(
        {
            "lessonId": lesson_id,
            "topic": lesson["topic"],
            "paragraphs": lesson["paragraphs"],
            "sources": lesson["sources"],
            "sourceIds": lesson["sourceIds"],
            "level": lesson["level"],
            "quiz": lesson.get("quiz") or None,
            "savedAt": lesson.get("savedAt"),
            "createdAt": lesson.get("createdAt"),
        }
    )


@app.delete("/api/saved-lessons/{lesson_id}")
async def delete_saved_lesson(lesson_id: str) -> JSONResponse:
    try:
        ok = await lesson_store.delete(lesson_id)
    except Exception as err:  # noqa: BLE001
        return JSONResponse({"error": str(err)}, status_code=500)
    return JSONResponse({"ok": ok})


# ---------- /lessons/:id/visuals/paragraph-:idx.js ----------

@app.get("/lessons/{lesson_id}/visuals/paragraph-{idx}.js")
async def serve_visual(lesson_id: str, idx: str) -> Response:
    lesson = lessons.get(lesson_id)
    if not lesson:
        return PlainTextResponse("// lesson not found", status_code=404)
    try:
        i = int(idx)
    except ValueError:
        return PlainTextResponse("// bad index", status_code=404)
    if i < 0:
        return PlainTextResponse("// bad index", status_code=404)
    code = lesson["visuals"].get(i)
    if not code:
        return PlainTextResponse("// visual not found", status_code=404)
    return Response(
        content=code,
        media_type="application/javascript; charset=utf-8",
        headers={"Cache-Control": "no-store"},
    )


# ---------- Parent progress reports ----------

def _require_parent(request: Request) -> None:
    auth = request.headers.get("authorization") or ""
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    if not progress_store.token_valid(token):
        raise HTTPException(status_code=401, detail="Parent PIN required.")


@app.get("/api/parent/status")
async def parent_status() -> dict:
    s = progress_store.public_settings()
    return {"pin_set": s["pin_set"], "enabled": s["enabled"]}


@app.post("/api/parent/setup")
async def parent_setup(request: Request) -> dict:
    if progress_store.public_settings()["pin_set"]:
        raise HTTPException(status_code=409, detail="A PIN is already set. Log in instead.")
    body = await request.json()
    try:
        progress_store.set_pin(str(body.get("pin") or ""))
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    return {"token": progress_store.issue_token()}


@app.post("/api/parent/login")
async def parent_login(request: Request) -> dict:
    body = await request.json()
    if not progress_store.check_pin(str(body.get("pin") or "")):
        await asyncio.sleep(1)  # slow down guessing
        raise HTTPException(status_code=401, detail="Wrong PIN.")
    return {"token": progress_store.issue_token()}


@app.get("/api/parent/settings")
async def parent_get_settings(request: Request) -> dict:
    _require_parent(request)
    return progress_store.public_settings()


@app.put("/api/parent/settings")
async def parent_put_settings(request: Request) -> dict:
    _require_parent(request)
    body = await request.json()
    if body.get("new_pin"):
        try:
            progress_store.set_pin(str(body["new_pin"]))
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from err
    enabled = body.get("enabled")
    student = body.get("student")
    settings = progress_store.update_settings(
        enabled=bool(enabled) if enabled is not None else None,
        student=str(student) if student is not None else None,
    )
    # A PIN change logs every page out; hand this one a fresh token.
    if body.get("new_pin"):
        settings["token"] = progress_store.issue_token()
    return settings


@app.get("/api/parent/reports")
async def parent_reports(request: Request) -> dict:
    _require_parent(request)
    return {"reports": await progress_store.list()}


@app.get("/api/parent/reports/{report_id}")
async def parent_report(report_id: str, request: Request) -> dict:
    _require_parent(request)
    report = await progress_store.load(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return report


@app.delete("/api/parent/reports/{report_id}")
async def parent_delete_report(report_id: str, request: Request) -> dict:
    _require_parent(request)
    if not await progress_store.delete(report_id):
        raise HTTPException(status_code=404, detail="Report not found.")
    return {"ok": True}


async def _save_progress_report(transcript: TutorTranscript) -> None:
    generate = None
    if agent is not None:
        generate = lambda prompt: agent.generate(DEFAULT_REPORT_MODEL, prompt)  # noqa: E731
    try:
        report = await build_progress_report(
            transcript, generate, student=progress_store.student_name()
        )
        path = await progress_store.save(report)
        log.info("[server] progress report saved: %s", path)
    except Exception:  # noqa: BLE001
        log.exception("progress report failed")


def _schedule_progress_report(transcript: TutorTranscript | None) -> None:
    """After a tutor session: build + store its report, if reports are on
    and the student actually said something."""
    if transcript is None:
        return
    transcript.finish()
    if not transcript.has_student_activity() or not progress_store.reports_enabled():
        return
    task = asyncio.create_task(_save_progress_report(transcript))
    _report_tasks.add(task)
    task.add_done_callback(_report_tasks.discard)

# ---------- Debug prompt captures (session_capture) ----------

@app.get("/api/captures")
async def api_captures() -> JSONResponse:
    return JSONResponse({"captures": await asyncio.to_thread(list_captures)})


@app.get("/api/captures/{session_id}.jsonl")
async def api_capture_jsonl(session_id: str) -> FileResponse:
    path = capture_dir() / f"{session_id}.jsonl"
    if not is_valid_session_id(session_id) or not path.is_file():
        raise HTTPException(status_code=404, detail="No such capture")
    return FileResponse(path, media_type="application/x-ndjson", filename=path.name)


@app.get("/api/captures/{session_id}.zip")
async def api_capture_zip(session_id: str) -> Response:
    root = capture_dir()
    path = root / f"{session_id}.jsonl"
    if not is_valid_session_id(session_id) or not path.is_file():
        raise HTTPException(status_code=404, detail="No such capture")

    def _zip() -> bytes:
        import io

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(path, path.name)
            photo_dir = root / session_id
            if photo_dir.is_dir():
                for photo in sorted(photo_dir.iterdir()):
                    zf.write(photo, f"{session_id}/{photo.name}")
        return buf.getvalue()

    return Response(
        await asyncio.to_thread(_zip),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="mytutor-capture-{session_id}.zip"'},
    )


# ---------- /ws — Live API relay ----------

@app.get("/api/animations/{key}.mp4")
async def api_animation(key: str) -> FileResponse:
    if studio is None or not is_valid_key(key):
        raise HTTPException(status_code=404, detail="not found")
    path = studio.video_path(key)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="not found")
    return FileResponse(path, media_type="video/mp4")


@app.websocket("/ws")
async def ws_endpoint(client_ws: WebSocket) -> None:
    await client_ws.accept()
    live_clients.add(client_ws)

    # ``?mode=live`` opts in to full-live conversational mode (automatic
    # VAD, function tools, system instruction with lesson context).
    # Anything else (or no param) is the half-duplex paragraph reader.
    mode = "halfduplex"
    qp = client_ws.query_params.get("mode") if hasattr(client_ws, "query_params") else None
    if qp == "live":
        mode = "live"
    elif qp == "debate":
        mode = "debate"
    elif qp == "tutor":
        # Blackboard homework tutor: no lesson, live_init optional.
        mode = "tutor"

    # ``?provider=openai`` runs live/debate on OpenAI Realtime instead of
    # Gemini Live. The half-duplex reader needs Gemini's manual VAD, so it
    # always stays on Gemini.
    provider = "gemini"
    if mode in ("live", "debate", "tutor") and client_ws.query_params.get("provider") == "openai":
        provider = "openai"

    # ``?voice=`` from the board's Voice menu; unknown names fall back to
    # the provider default (voices.py).
    voice = pick_voice(provider, client_ws.query_params.get("voice")) if mode == "tutor" else None

    missing_key = None
    if provider == "openai" and not OPENAI_API_KEY:
        missing_key = "OPENAI_API_KEY"
    elif provider == "gemini" and agent is None:
        missing_key = "GEMINI_API_KEY"
    if missing_key:
        await client_ws.send_text(
            json.dumps({"type": "error", "message": f"Server has no {missing_key} configured."})
        )
        await client_ws.close(code=1011)
        live_clients.discard(client_ws)
        return

    # explainWithAnimation is offered only when this server can render.
    anim_studio = studio if mode == "tutor" else None
    animations_on = anim_studio is not None

    # Tutor sessions keep a transcript for the parent progress report.
    transcript = TutorTranscript(provider=provider) if mode == "tutor" else None

    async def safe_send(obj: dict) -> None:
        if transcript is not None and obj.get("type") == "gemini":
            transcript.observe_server(obj.get("payload"))
        try:
            await client_ws.send_text(json.dumps(obj))
        except Exception:  # noqa: BLE001
            pass

    # In live mode we wait for a `live_init` message before opening the
    # Gemini session so we can build the system instruction from the
    # lesson the user is currently viewing.
    init_payload: dict | None = None
    if mode in ("live", "debate"):
        try:
            raw = await client_ws.receive_text()
            parsed_init = json.loads(raw)
        except Exception as err:  # noqa: BLE001
            await safe_send({"type": "error", "message": f"live_init wait failed: {err}"})
            try:
                await client_ws.close(code=1011)
            except Exception:  # noqa: BLE001
                pass
            live_clients.discard(client_ws)
            return
        if parsed_init.get("type") != "live_init":
            await safe_send(
                {
                    "type": "error",
                    "message": "live mode requires `live_init` as the first message; got "
                    + json.dumps(parsed_init.get("type")),
                }
            )
            try:
                await client_ws.close(code=1011)
            except Exception:  # noqa: BLE001
                pass
            live_clients.discard(client_ws)
            return
        lesson_id = str(parsed_init.get("lessonId") or "")
        lesson = lessons.get(lesson_id)
        if not lesson:
            await safe_send(
                {
                    "type": "error",
                    "message": f"Lesson {json.dumps(lesson_id)} is not in memory. Build or load a lesson before going live.",
                }
            )
            try:
                await client_ws.close(code=1011)
            except Exception:  # noqa: BLE001
                pass
            live_clients.discard(client_ws)
            return
        init_payload = {
            "lesson": lesson,
            "start_index": int(parsed_init.get("startIndex") or 0),
        }

    def session_prompt() -> tuple[str | None, list]:
        """System instruction + tools for this mode (None for half-duplex)."""
        if mode == "tutor":
            return (
                build_tutor_system_instruction(animations=animations_on),
                build_tutor_tool_declarations(animations=animations_on),
            )
        if init_payload is None:
            return None, []
        lesson = init_payload["lesson"]
        if mode == "live":
            return (
                build_live_system_instruction(
                    topic=lesson.get("topic"),
                    paragraphs=lesson.get("paragraphs") or [],
                    source_ids=lesson.get("sourceIds") or [],
                    level=lesson.get("level"),
                    start_index=init_payload["start_index"],
                    quiz=lesson.get("quiz") or None,
                ),
                build_live_tool_declarations(),
            )
        return (
            build_debate_system_instruction(
                topic=lesson.get("topic"),
                paragraphs=lesson.get("paragraphs") or [],
                source_ids=lesson.get("sourceIds") or [],
                level=lesson.get("level"),
            ),
            build_debate_tool_declarations(),
        )

    def open_session_ctx():
        if mode == "tutor":
            if provider == "openai":
                instructions, tools = session_prompt()
                return openai_realtime_session(
                    api_key=OPENAI_API_KEY, instructions=instructions, tools=tools,
                    voice=voice,
                )
            return agent.tutor_session(animations=animations_on, voice=voice)
        if provider == "openai" and init_payload is not None:
            instructions, tools = session_prompt()
            return openai_realtime_session(
                api_key=OPENAI_API_KEY, instructions=instructions, tools=tools
            )
        if mode == "live" and init_payload is not None:
            lesson = init_payload["lesson"]
            return agent.live_session_full(
                topic=lesson.get("topic"),
                paragraphs=lesson.get("paragraphs") or [],
                source_ids=lesson.get("sourceIds") or [],
                level=lesson.get("level"),
                start_index=init_payload["start_index"],
                quiz=lesson.get("quiz") or None,
            )
        if mode == "debate" and init_payload is not None:
            lesson = init_payload["lesson"]
            return agent.debate_session(
                topic=lesson.get("topic"),
                paragraphs=lesson.get("paragraphs") or [],
                source_ids=lesson.get("sourceIds") or [],
                level=lesson.get("level"),
            )
        return agent.live_session()

    # Debug-mode prompt capture (see session_capture). Never allowed to
    # break the session: any capture error just turns capture off.
    capture: SessionCapture | None = None
    want_capture = mode != "halfduplex" and client_ws.query_params.get("capture") == "1"

    def cap(method: str, *args: Any, **kwargs: Any) -> None:
        nonlocal capture
        if capture is None:
            return
        try:
            getattr(capture, method)(*args, **kwargs)
        except Exception:  # noqa: BLE001
            log.exception("session capture failed; turning it off")
            capture = None

    # Tutor mode: read each paper photo with a full vision model and hand
    # the live model a transcription (see paper_reader). Needs Gemini even
    # when OpenAI does the talking.
    reader: PageReader | None = None
    gemini_client = getattr(agent, "client", None)
    if mode == "tutor" and PAPER_READ_ENABLED and gemini_client is not None:
        reader = PageReader(gemini_reader(gemini_client, DEFAULT_PAPER_MODEL))
    paper_tasks: set[asyncio.Task] = set()
    nudge_waiting = False  # paper_update nudge held until the page is read
    look_seq: int | None = None  # reading for the pending lookAtPaper call
    # A lookAtPaper photo reused this pushed photo's reading: the tool
    # answer carries it, so the push's own note stands down.
    look_reused_seq: int | None = None
    # The student spoke while a page was being read: the tutor was told
    # to only say "let me look", so the reading must ask for the answer.
    asked_during_read = False
    last_heard_at = -1e9  # loop time of the student's latest words
    # Browser mic gate is open (audio_chunk .. audio_stream_end). The page
    # is now sent as the student starts talking, so its reading often
    # lands before they have finished.
    student_talking = False
    model_idle = asyncio.Event()  # no tutor turn in progress
    model_idle.set()
    # Tutor turns since the board last changed; the next page note
    # carries BOARD_REMINDER once it reaches BOARD_REMINDER_TURNS.
    turns_since_board = 0
    # Tutor words spoken since the student's latest words. A reading that
    # lands after the tutor has already answered must not ask again, or
    # the tutor repeats itself.
    tutor_words_since_heard = 0
    anim_drawing = False  # one animation in flight per session
    anim_count = 0
    # Draws the current problem's animation ahead of time (needs the
    # page reader to know the problem); created once the session opens.
    prebuilder: AnimationPrebuilder | None = None

    def spawn(coro) -> None:
        task = asyncio.create_task(coro)
        paper_tasks.add(task)
        task.add_done_callback(paper_tasks.discard)

    try:
        async with open_session_ctx() as session:
            opened: dict[str, Any] = {"type": "live_open", "mode": mode, "provider": provider}
            if voice:
                opened["voice"] = voice
            if mode == "tutor":
                # What this session's model was actually given (Debug panel).
                opened["tools"] = [fd.name for t in session_prompt()[1] for fd in t.function_declarations or []]
            await safe_send(opened)

            async def send_nudge(note: str | None = None) -> None:
                text = PAPER_NUDGE_TEXT if note is None else note + "\n\n" + PAPER_NUDGE_TEXT
                cap("injected_text", text, source="paper_nudge")
                await session.send_client_content(
                    turns={"role": "user", "parts": [{"text": text}]},
                    turn_complete=True,
                )

            def watch_turns(payload: Any) -> None:
                # Who is talking, from the live model's messages: the
                # student's words (input transcription) and the tutor's
                # turn starting and ending.
                nonlocal asked_during_read, last_heard_at, turns_since_board, tutor_words_since_heard
                tc = payload.get("toolCall") if isinstance(payload, dict) else None
                if isinstance(tc, dict) and any(
                    isinstance(fc, dict) and fc.get("name") in BOARD_TOOL_NAMES
                    for fc in tc.get("functionCalls") or []
                ):
                    turns_since_board = 0
                sc = payload.get("serverContent") if isinstance(payload, dict) else None
                if not isinstance(sc, dict):
                    return
                heard = sc.get("inputTranscription")
                if isinstance(heard, dict) and str(heard.get("text") or "").strip():
                    last_heard_at = asyncio.get_running_loop().time()
                    tutor_words_since_heard = 0
                    if reader is not None and reader.busy:
                        asked_during_read = True
                if sc.get("modelTurn") or sc.get("outputTranscription"):
                    model_idle.clear()
                said = sc.get("outputTranscription")
                if isinstance(said, dict):
                    tutor_words_since_heard += len(str(said.get("text") or "").split())
                if sc.get("turnComplete"):
                    turns_since_board += 1
                if sc.get("turnComplete") or sc.get("interrupted"):
                    model_idle.set()

            def board_reminder() -> str:
                # Appended to the page note that goes with the student's
                # next response, so it costs no extra turn.
                nonlocal turns_since_board
                if turns_since_board < BOARD_REMINDER_TURNS:
                    return ""
                turns_since_board = 0
                return "\n\n" + BOARD_REMINDER

            async def read_page(seq: int) -> tuple[str | None, bool]:
                """Wait for photo ``seq``'s reading: (text, late). A reading
                slower than PAPER_READ_TIMEOUT is still waited for, up to
                PAPER_READ_LATE_LIMIT more, so it can go in when it lands
                instead of being dropped. Reports how it went to the Debug
                panel and the capture."""
                text = await reader.result()
                late = False
                if text is None and reader.is_latest(seq) and reader.busy:
                    late = True
                    await safe_send({"type": "paper_read_status", "state": "slow"})
                    text = await reader.result(timeout=PAPER_READ_LATE_LIMIT)
                if not reader.is_latest(seq):
                    state = "replaced"
                elif text:
                    state = "late" if late else "done"
                elif reader.busy:
                    state = "timeout"
                else:
                    state = "failed"
                status = {"type": "paper_read_status", "state": state}
                if state != "replaced" and reader.last_seconds is not None and not reader.busy:
                    status["seconds"] = round(reader.last_seconds, 1)
                if state == "failed" and reader.last_error:
                    status["error"] = reader.last_error
                if state != "done":
                    await safe_send(status)
                cap("event", "paper_read", **{k: v for k, v in status.items() if k != "type"})
                return text, late

            async def answer_when_idle(text: str | None) -> None:
                # Let "let me take a look" finish before the answer.
                try:
                    await asyncio.wait_for(model_idle.wait(), READ_ANSWER_WAIT)
                except asyncio.TimeoutError:
                    pass
                follow = answer_after_read(text) + board_reminder()
                cap("injected_text", follow, source="paper_read_answer")
                await session.send_client_content(
                    turns={"role": "user", "parts": [{"text": follow}]},
                    turn_complete=True,
                )

            async def after_paper_update(seq: int) -> None:
                # Add the reading as a no-reply note; a held nudge goes in
                # the same turn so the tutor comments on what is written.
                # If the student asked meanwhile (the tutor only said "let
                # me look"), the reading comes with a request to answer.
                nonlocal nudge_waiting, asked_during_read
                try:
                    text, _late = await read_page(seq)
                    if not reader.is_latest(seq):
                        return  # a newer page replaced this one
                    if look_reused_seq == seq:
                        return  # lookAtPaper's answer carries this reading
                    if prebuilder is not None:
                        prebuilder.see_page(text)
                    nudge, nudge_waiting = nudge_waiting, False
                    asked, asked_during_read = asked_during_read, False
                    note = reading_note(text) if text else None
                    if text:
                        await safe_send({"type": "paper_read", "text": text})
                    if asked and tutor_words_since_heard > ALREADY_ANSWERED_WORDS:
                        # The tutor answered already (more than a quick
                        # "let me take a look"); asking again makes it
                        # repeat itself. The reading goes in quietly.
                        asked = False
                    if asked and student_talking and model_idle.is_set():
                        # Still mid-sentence and not answered yet: the
                        # reading is in before their turn ends, so a quiet
                        # note is enough; asking for an answer now would
                        # talk over them.
                        asked = False
                    if asked:
                        await answer_when_idle(text)
                    elif nudge:
                        await send_nudge(note)
                    elif note:
                        note += board_reminder()
                        cap("injected_text", note, source="paper_read")
                        await session.send_client_content(
                            turns={"role": "user", "parts": [{"text": note}]},
                            turn_complete=False,
                        )
                except Exception as err:  # noqa: BLE001
                    log.exception("paper reading relay failed")
                    await safe_send({"type": "error", "message": f"Paper reading: {err}"})

            async def prepared_ready(problem: Any) -> None:
                # Quietly let the tutor know it can offer the animation.
                note = prepared_note(problem.concept)
                cap("injected_text", note, source="animation_prepared")
                await session.send_client_content(
                    turns={"role": "user", "parts": [{"text": note}]},
                    turn_complete=False,
                )

            if anim_studio is not None and reader is not None and PREBUILD_ENABLED:
                prebuilder = AnimationPrebuilder(
                    anim_studio,
                    gemini_problem_identifier(gemini_client),
                    status=safe_send,
                    on_ready=prepared_ready,
                )

            async def answer_look(fr: dict, seq: int) -> None:
                # lookAtPaper: wait for the reading, then answer the call
                # with it, so the tutor reads the page in this same turn.
                # A slow reading: answer the call at once with "still
                # reading" (the tutor says it is still looking instead of
                # guessing from the photo), then hand the reading over
                # with a request to answer as soon as it lands.
                nonlocal asked_during_read
                try:
                    text = await reader.result()
                    if text is None and reader.is_latest(seq) and reader.busy:
                        slow = {**fr, "response": {**fr["response"], "page_text": look_still_reading()}}
                        await session.send_tool_response(function_responses=[slow])
                        asked_during_read = False
                        text, _late = await read_page(seq)
                        if not reader.is_latest(seq):
                            return  # a newer photo's reading takes over
                        if prebuilder is not None and text:
                            prebuilder.see_page(text)
                        if text:
                            await safe_send({"type": "paper_read", "text": text})
                        await answer_when_idle(text)
                        return
                    if text and reader.is_latest(seq):
                        if prebuilder is not None:
                            prebuilder.see_page(text)
                        cap("injected_text", tool_page_text(text), source="paper_read")
                        fr = {**fr, "response": {**fr["response"], "page_text": tool_page_text(text)}}
                        await safe_send({"type": "paper_read", "text": text})
                    elif reader.is_latest(seq):
                        cap("event", "paper_read", state="failed", error=reader.last_error)
                        await safe_send({"type": "paper_read_status", "state": "failed", "error": reader.last_error})
                    await session.send_tool_response(function_responses=[fr])
                    asked_during_read = False  # the tool answer covers it
                except Exception as err:  # noqa: BLE001
                    await safe_send({"type": "error", "message": f"Relay error: {err}"})

            async def make_animation(concept: str, job: Any, paused: bool = False) -> None:
                # Runs while the conversation goes on; the board plays the
                # video when it is ready, the tutor hears back by note.
                nonlocal anim_drawing
                try:
                    result = await job
                except Exception as err:  # noqa: BLE001
                    log.exception("animation failed")
                    result = None
                    error = str(err)
                else:
                    error = result.error
                finally:
                    if paused and prebuilder is not None:
                        prebuilder.resume()  # the prepared one carries on
                anim_drawing = False
                if result is not None and result.ok:
                    await safe_send(
                        {"type": "animation_ready", "url": result.url, "concept": concept, "cached": result.cached}
                    )
                    return  # the browser answers with animation_shown
                await safe_send({"type": "animation_status", "state": "failed", "concept": concept, "error": error})
                note = failed_note(concept)
                cap("injected_text", note, source="animation_failed")
                await session.send_client_content(
                    turns={"role": "user", "parts": [{"text": note}]},
                    turn_complete=False,
                )

            async def start_animation(call_id: Any, args: dict) -> None:
                nonlocal anim_drawing, anim_count
                concept = str(args.get("concept") or "").strip()[:300]
                plan = str(args.get("plan") or "").strip()[:800]
                avoid = str(args.get("avoid") or "").strip()[:400]
                # usePrepared: play the one drawn ahead for this problem.
                prepared = None
                if args.get("usePrepared") is True and prebuilder is not None:
                    prepared = prebuilder.prepared()
                if anim_studio is None:
                    response = {"ok": False, "error": "Animations are not available here; use showOnBoard."}
                elif prepared is not None and prepared.shown:
                    response = {
                        "ok": False,
                        "error": "The prepared animation was already shown for this problem; use showOnBoard.",
                    }
                elif not concept and prepared is None:
                    response = {"ok": False, "error": "concept is empty"}
                elif anim_drawing:
                    response = {"ok": False, "error": "An animation is already being drawn; wait for its note."}
                elif anim_count >= ANIMATIONS_PER_SESSION:
                    response = {"ok": False, "error": "No more animations this session; use showOnBoard."}
                elif prepared is not None:
                    anim_drawing = True
                    anim_count += 1
                    prepared.shown = True
                    ready = prepared.state == "ready"
                    response = {
                        "ok": True,
                        "status": "ready" if ready else "drawing",
                        "message": PREPARED_READY_MESSAGE if ready else started_message(),
                    }
                    if not ready:
                        await safe_send({"type": "animation_status", "state": "drawing", "concept": prepared.concept})
                    spawn(make_animation(prepared.concept, prebuilder.result(prepared)))
                else:
                    anim_drawing = True
                    anim_count += 1
                    response = {"ok": True, "status": "drawing", "message": started_message()}
                    await safe_send({"type": "animation_status", "state": "drawing", "concept": concept})
                    # Don't make the student wait behind a background build.
                    paused = prebuilder is not None and prebuilder.pause_for_live()
                    spawn(make_animation(concept, anim_studio.make(concept, plan, avoid), paused))
                await session.send_tool_response(
                    function_responses=[{"id": call_id, "name": ANIMATION_TOOL_NAME, "response": response}]
                )

            if want_capture:
                try:
                    instructions, tools = session_prompt()
                    capture = SessionCapture(
                        mode=mode,
                        provider=provider,
                        model=DEFAULT_OPENAI_REALTIME_MODEL if provider == "openai" else agent.live_model,
                        system_instruction=instructions,
                        tools=tools,
                    )
                    await safe_send(
                        {
                            "type": "capture_open",
                            "sessionId": capture.session_id,
                            "promptVersion": capture.prompt_version,
                        }
                    )
                except Exception as err:  # noqa: BLE001
                    log.exception("could not start session capture")
                    await safe_send({"type": "error", "message": f"Prompt capture off: {err}"})

            # Kick the model so it starts talking immediately on Go Live /
            # Debate instead of waiting for user audio. Auto-VAD won't fire
            # a response on its own — we need to commit a turn ourselves.
            kickoff_text = None
            if mode == "live":
                kickoff_text = (
                    "(The learner just opened the lesson on the title slide. "
                    "Greet them in one short sentence, then immediately call the "
                    "nextSlide tool to advance to the first content slide and begin "
                    "teaching it. Do not wait for them to speak. Do not narrate "
                    "the title slide itself.)"
                )
            elif mode == "tutor":
                kickoff_text = (
                    "(The student just sat down. Greet them in one short sentence "
                    "and ask what they are working on.)"
                )
            elif mode == "debate":
                kickoff_text = (
                    "(The learner just entered debate mode. Greet them briefly, state the "
                    "topic in one sentence, then put up the first interactive question via "
                    "presentInteractiveQuestion. Do not wait for them to speak first.)"
                )
            if kickoff_text is not None:
                cap("injected_text", kickoff_text, source="kickoff")
                try:
                    await session.send_client_content(
                        turns={"role": "user", "parts": [{"text": kickoff_text}]},
                        turn_complete=True,
                    )
                except Exception as err:  # noqa: BLE001
                    log.exception("live kick-off send_client_content failed")
                    await safe_send(
                        {"type": "error", "message": f"live kick-off failed: {err}"}
                    )


            # Background task: pump Gemini messages → client.
            #
            # NOTE: the Python SDK's session.receive() iterator is
            # one-turn-at-a-time — it explicitly breaks after
            # serverContent.turnComplete (see google/genai/live.py:456-460).
            # The JS SDK by contrast fires its onmessage callback for the
            # whole session lifetime. To mirror the JS behavior we wrap
            # receive() in an outer loop: after each turn ends we re-enter
            # receive() and wait for the next one. We exit the outer loop
            # when receive() yields no messages (the WS underneath has
            # closed) or when this task is cancelled by the WS-disconnect
            # path below.
            async def relay_from_gemini() -> None:
                try:
                    while True:
                        had_any = False
                        async for msg in session.receive():
                            had_any = True
                            # The SDK gives us a typed Pydantic object whose
                            # Python field names are snake_case but the
                            # alias names are the camelCase JSON-API names
                            # the JS frontend reads (serverContent,
                            # modelTurn, inlineData, mimeType, turnComplete,
                            # outputTranscription). by_alias=True is
                            # essential — without it audio data arrives but
                            # the frontend can't find it.
                            if isinstance(msg, dict):
                                # OpenAI adapter already yields Gemini-shaped
                                # dicts with standard base64 audio.
                                cap("server_payload", msg)
                                watch_turns(msg)
                                await safe_send({"type": "gemini", "payload": msg})
                                continue
                            try:
                                payload = msg.model_dump(  # type: ignore[attr-defined]
                                    mode="json", by_alias=True, exclude_none=True
                                )
                            except Exception:  # noqa: BLE001
                                payload = json.loads(
                                    json.dumps(msg, default=lambda o: getattr(o, "__dict__", str(o)))
                                )
                            # Re-encode any audio blobs to standard padded
                            # base64 so the browser's atob() can decode
                            # them. See _to_standard_b64 above for the why.
                            _normalize_inline_data(payload)
                            cap("server_payload", payload)
                            watch_turns(payload)
                            await safe_send({"type": "gemini", "payload": payload})
                        # An empty receive() means the underlying WS to
                        # Gemini has closed — there's no next turn coming.
                        if not had_any:
                            break
                        # Otherwise loop back: receive() will block until
                        # the next server message (which arrives after the
                        # next tts_request from the browser).
                except Exception as err:  # noqa: BLE001
                    await safe_send({"type": "error", "message": f"Live error: {err}"})
                finally:
                    await safe_send({"type": "live_close", "reason": "closed"})

            relay_task = asyncio.create_task(relay_from_gemini())

            try:
                while True:
                    raw = await client_ws.receive_text()
                    try:
                        parsed = json.loads(raw)
                    except Exception:  # noqa: BLE001
                        await safe_send({"type": "error", "message": "Invalid JSON"})
                        continue

                    msg_type = parsed.get("type")
                    cap("client_message", parsed)
                    try:
                        if msg_type == "tts_request":
                            await session.send_realtime_input(text=parsed.get("text", ""))
                        elif msg_type == "activity_start":
                            await session.send_realtime_input(activity_start={})
                        elif msg_type == "activity_end":
                            await session.send_realtime_input(activity_end={})
                        elif msg_type == "audio_chunk":
                            student_talking = True
                            data_b64 = parsed.get("data", "")
                            audio_bytes = base64.b64decode(data_b64) if data_b64 else b""
                            await session.send_realtime_input(
                                audio={"data": audio_bytes, "mime_type": "audio/pcm;rate=16000"}
                            )
                        elif msg_type == "audio_stream_end":
                            student_talking = False
                            # Browser silence gate closed (Go live / Debate):
                            # flush Gemini's buffered audio so the turn ends
                            # without streaming more silence.
                            await session.send_realtime_input(audio_stream_end=True)
                        elif msg_type == "paper_frame":
                            # lookAtPaper photo from the overhead camera. Sent
                            # as a realtime video frame just before the
                            # matching tool_response.
                            data_b64 = parsed.get("data", "")
                            if data_b64:
                                mime = parsed.get("mimeType") or "image/jpeg"
                                await session.send_realtime_input(
                                    video=types.Blob(data=base64.b64decode(data_b64), mime_type=mime)
                                )
                                if reader is not None:
                                    if parsed.get("reuse") and reader.reusable:
                                        # Same page as the photo pushed as the
                                        # student started talking: use (or wait
                                        # for) that reading instead of starting
                                        # over, which cost the 2026-11-03
                                        # session several seconds per look.
                                        look_seq = look_reused_seq = reader.seq
                                        cap("event", "paper_read", state="reused")
                                    else:
                                        look_seq = reader.start(
                                            base64.b64decode(parsed.get("hires") or data_b64), mime
                                        )
                        elif msg_type == "paper_update":
                            # Tutor mode: the student started a response
                            # (frontend/paper-watch.js), so the browser pushed
                            # the page while they talk. With nudge (no longer
                            # sent by the board), also ask the tutor to glance at it.
                            data_b64 = parsed.get("data", "")
                            nudge = bool(parsed.get("nudge")) and mode == "tutor"
                            if data_b64:
                                image = base64.b64decode(data_b64)
                                mime = parsed.get("mimeType") or "image/jpeg"
                                add_image = getattr(session, "add_image", None)
                                if add_image is not None:
                                    await add_image(image, mime)
                                else:
                                    await session.send_realtime_input(
                                        video=types.Blob(data=image, mime_type=mime)
                                    )
                                if reader is not None:
                                    seq = reader.start(base64.b64decode(parsed.get("hires") or data_b64), mime)
                                    nudge_waiting = nudge_waiting or nudge
                                    nudge = False
                                    # Words just before the photo ("is this
                                    # right?") count as asking about it.
                                    if asyncio.get_running_loop().time() - last_heard_at < ASKED_JUST_BEFORE:
                                        asked_during_read = True
                                    # Hold judging until the reading lands.
                                    pending = pending_note()
                                    cap("injected_text", pending, source="paper_read_pending")
                                    await session.send_client_content(
                                        turns={"role": "user", "parts": [{"text": pending}]},
                                        turn_complete=False,
                                    )
                                    spawn(after_paper_update(seq))
                            elif nudge and reader is not None and reader.busy:
                                # Held nudge for a page still being read.
                                nudge_waiting = True
                                nudge = False
                            if nudge:
                                await send_nudge()
                        elif msg_type == "focus" and mode == "tutor":
                            # Student left / came back to the tutor window
                            # (frontend/focus-watch.js).
                            state = parsed.get("state")
                            try:
                                away_sec = max(0, int(parsed.get("awaySec") or 0))
                            except (TypeError, ValueError):
                                away_sec = 0
                            if state == "away":
                                text, reply = focus_away_text(away_sec), False
                            elif state == "back":
                                if transcript is not None:
                                    transcript.note_away(away_sec)
                                text, reply = focus_back_text(away_sec), bool(parsed.get("noticed"))
                            else:
                                text, reply = None, False
                            if text and (state == "away" or reply):
                                cap("injected_text", text, source=f"focus_{state}")
                                await session.send_client_content(
                                    turns={"role": "user", "parts": [{"text": text}]},
                                    turn_complete=reply,
                                )
                        elif msg_type == "animation_request" and mode == "tutor":
                            # explainWithAnimation call, passed on by the
                            # browser: answered here at once, drawn async.
                            args = parsed.get("args")
                            await start_animation(parsed.get("id"), args if isinstance(args, dict) else {})
                        elif msg_type == "animation_shown" and mode == "tutor":
                            # The board is playing it. Have the tutor talk it
                            # through now, or just note it if someone is talking.
                            concept = str(parsed.get("concept") or "").strip()[:300]
                            reply = bool(parsed.get("nudge"))
                            text = shown_text(concept) if reply else shown_note(concept)
                            cap("injected_text", text, source="animation_shown")
                            await session.send_client_content(
                                turns={"role": "user", "parts": [{"text": text}]},
                                turn_complete=reply,
                            )
                        elif msg_type == "tool_response":
                            # Live mode only. Browser executed a function call
                            # and is returning the result so the model can
                            # continue talking.
                            fr = {
                                "id": parsed.get("id"),
                                "name": parsed.get("name"),
                                "response": parsed.get("response") or {},
                            }
                            if (
                                fr["name"] in BOARD_TOOL_NAMES
                                and fr["name"] != ANIMATION_TOOL_NAME
                                and isinstance(fr["response"], dict)
                                and fr["response"].get("ok")
                            ):
                                # Without this, Gemini Live takes the tool
                                # result as its cue to start a new turn and
                                # keeps drawing and talking on its own.
                                fr["response"] = {**fr["response"], "note": BOARD_SHOWN_NOTE}
                            if reader is not None and fr["name"] == "lookAtPaper" and look_seq is not None:
                                spawn(answer_look(fr, look_seq))
                                look_seq = None
                            else:
                                await session.send_tool_response(function_responses=[fr])
                        elif msg_type == "debate_response":
                            # Debate mode: learner submitted a widget answer.
                            # Forward as a user turn so the model can react.
                            answer_payload = parsed.get("payload")
                            question_text = parsed.get("question_text") or ""
                            answer_text = (
                                "(I answered the interactive question "
                                f'"{question_text}" by submitting: '
                                f"{json.dumps(answer_payload)}. React to "
                                "my answer and continue the debate.)"
                            )
                            cap("injected_text", answer_text, source="debate_response")
                            await session.send_client_content(
                                turns={"role": "user", "parts": [{"text": answer_text}]},
                                turn_complete=True,
                            )
                        else:
                            await safe_send(
                                {"type": "error", "message": f"Unknown message type: {msg_type}"}
                            )
                    except Exception as err:  # noqa: BLE001
                        await safe_send({"type": "error", "message": f"Relay error: {err}"})
            except WebSocketDisconnect:
                pass
            finally:
                relay_task.cancel()
                for task in list(paper_tasks):
                    task.cancel()
                if reader is not None:
                    reader.close()
                if prebuilder is not None:
                    prebuilder.close()
                try:
                    await relay_task
                except (asyncio.CancelledError, Exception):
                    pass
                cap("close")
    except Exception as err:  # noqa: BLE001
        await safe_send(
            {
                "type": "error",
                "message": f"Failed to open {'OpenAI Realtime' if provider == 'openai' else 'Gemini Live'} session: {err}",
            }
        )
        try:
            await client_ws.close(code=1011)
        except Exception:  # noqa: BLE001
            pass
    finally:
        live_clients.discard(client_ws)
        _schedule_progress_report(transcript)


# ---------- Static frontend (LAST so explicit routes win) ----------

# StaticFiles with html=True serves index.html on `/`. Any path that doesn't
# match a registered route will fall through to the static mount.
class RevalidatingStaticFiles(StaticFiles):
    """Static files the browser must re-check on every load (a cheap 304
    when unchanged). Without it Chrome guesses a cache lifetime from
    Last-Modified, and after a pull it can mix an old board.js with a new
    module it imports, which fails to load and leaves Start dead."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


app.mount("/", RevalidatingStaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
