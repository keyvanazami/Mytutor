"""FastAPI app — wire-compatible mirror of ``backend/server.js``.

Routes:
  GET  /healthz                                 — health probe
  GET  /api/practice/catalog                    — practice course/unit pickers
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
from fastapi import FastAPI, HTTPException, Query, Request, WebSocket
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from .agent import DEFAULT_LIVE_MODEL, LessonAgent
from .animation_prebuild import PREBUILD_ENABLED
from .animations import (
    AnimationStudio,
    animations_off_reason,
    build_studio,
    is_valid_key,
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
    PageReader,
    gemini_reader,
)
from .progress_report import DEFAULT_REPORT_MODEL, build_progress_report
from .progress_store import ProgressStore
from .tutor_transcript import TutorTranscript
from .voices import pick_voice, voice_catalog
from .openai_realtime import DEFAULT_OPENAI_REALTIME_MODEL, openai_realtime_session
from .practice import catalog_boards
from .tutor_mode import (
    ANIMATION_TOOL_NAME,
    build_tutor_system_instruction,
    build_tutor_tool_declarations,
)
from .tutor_session import TutorSession
from .session_capture import SessionCapture, capture_dir, is_valid_session_id, list_captures
from .feedback_store import feedback_file, list_feedback, save_feedback
from .research import SOURCE_IDS, SOURCE_LABELS, normalize_source_ids
from .visual_generator import DEFAULT_VISUAL_MODEL

log = logging.getLogger("python_backend.server")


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


@app.get("/api/practice/catalog")
async def practice_catalog() -> dict:
    """Course and unit picker boards for the top bar's Courses menu."""
    return catalog_boards()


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


# ---------- Feedback from the board's pencil button (feedback_store) ----------

@app.post("/api/feedback")
async def api_feedback(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="Expected JSON")
    record = body.get("record") if isinstance(body, dict) else None
    images = body.get("images") if isinstance(body, dict) else None
    if not isinstance(record, dict):
        raise HTTPException(status_code=400, detail="Missing record")
    server_info = {
        "liveModel": agent.live_model if agent is not None else DEFAULT_LIVE_MODEL,
        "openaiModel": DEFAULT_OPENAI_REALTIME_MODEL,
        "paperModel": DEFAULT_PAPER_MODEL,
        "paperReadEnabled": PAPER_READ_ENABLED,
    }
    try:
        doc = await asyncio.to_thread(
            save_feedback, record, images if isinstance(images, dict) else {}, server=server_info
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    log.info("[server] feedback %s (%s): %s", doc["id"], doc.get("pane"), (doc.get("note") or "")[:80])
    return JSONResponse({"id": doc["id"], "images": doc["images"]})


@app.get("/api/feedback")
async def api_feedback_list() -> JSONResponse:
    return JSONResponse({"feedback": await asyncio.to_thread(list_feedback)})


@app.get("/api/feedback/{feedback_id}/{name}")
async def api_feedback_file(feedback_id: str, name: str) -> FileResponse:
    path = feedback_file(feedback_id, name)
    if path is None:
        raise HTTPException(status_code=404, detail="No such feedback")
    return FileResponse(path)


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

    # Tutor mode: read each paper photo with a full vision model and hand
    # the live model a transcription (see paper_reader). Needs Gemini even
    # when OpenAI does the talking.
    reader: PageReader | None = None
    gemini_client = getattr(agent, "client", None)
    if mode == "tutor" and PAPER_READ_ENABLED and gemini_client is not None:
        reader = PageReader(gemini_reader(gemini_client, DEFAULT_PAPER_MODEL))
    # Everything while the session is open (who is talking, page readings,
    # animations, relaying both ways) lives in tutor_session.
    relay = TutorSession(
        mode=mode,
        client_ws=client_ws,
        send=safe_send,
        reader=reader,
        studio=anim_studio,
        gemini_client=gemini_client,
        transcript=transcript,
    )
    want_capture = mode != "halfduplex" and client_ws.query_params.get("capture") == "1"

    try:
        async with open_session_ctx() as session:
            opened: dict[str, Any] = {"type": "live_open", "mode": mode, "provider": provider}
            if voice:
                opened["voice"] = voice
            if mode == "tutor":
                # What this session's model was actually given (Debug panel).
                opened["tools"] = [fd.name for t in session_prompt()[1] for fd in t.function_declarations or []]
            await safe_send(opened)

            # Debug-mode prompt capture (see session_capture). Never allowed
            # to break the session: any capture error just turns capture off.
            capture: SessionCapture | None = None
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

            await relay.run(session, capture)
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
