"""FastAPI app for the MyTutor homework tutor.

Routes:
  GET  /healthz                                 — health probe
  GET  /api/practice/catalog                    — practice course/unit pickers
  WS   /ws                                      — the live tutor session
                                                  (?provider=openai → GPT Realtime,
                                                   &capture=1 → session_capture)
  GET  /api/captures                            — captured debug sessions
  GET  /api/captures/:id.jsonl | :id.zip        — one capture (zip adds photos)
  GET  /api/animations/:key.mp4                 — tutor's Manim animations (animations.py)
  /api/parent/*                                 — PIN-protected progress reports
                                                  (parent.html)
  /api/learners, /api/learners/:id/*            — learner profiles, mastery, history
                                                  (learners.py; changes need the PIN)
  GET  /api/skills/:course                      — the skill tree (skill_tree.py)
  GET  /api/avatar                              — is there a live avatar machine, and its faces
  WS   /avatar                                  — relay to it (avatar_proxy.py)
  GET  /                                        — static frontend

The live session itself is handled in tutor_session.py; Gemini calls go
through ``agent.GeminiLive``.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import secrets
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .agent import DEFAULT_LIVE_MODEL, GeminiLive
from .animation_prebuild import PREBUILD_ENABLED
from .animations import (
    AnimationStudio,
    animations_off_reason,
    build_studio,
    is_valid_key,
)
from .paper_reader import (
    DEFAULT_PAPER_MODEL,
    PAPER_READ_ENABLED,
    PageReader,
    gemini_reader,
)
from . import mastery, skill_tree
from .curriculum import covered_units
from .learners import PREF_FIELDS, LearnerHistory, LearnerStore
from .progress_report import DEFAULT_REPORT_MODEL, build_progress_report, homework_events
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
from .avatar_proxy import avatar_status, relay_avatar

log = logging.getLogger("python_backend.server")


load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    log.warning(
        "[server] GEMINI_API_KEY is not set. Gemini sessions will fail."
    )

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

# Single shared agent instance per process.
agent: GeminiLive | None = None
# Parent progress reports (opt-in from /parent.html). See progress_store.py.
progress_store = ProgressStore()
# Learner profiles and practice history (learners.py, docs/LEARNERS.md).
learner_store = LearnerStore()
# Report builds run after the tutor WS closes; hold refs so they aren't GC'd.
_report_tasks: set[asyncio.Task] = set()
# Manim animations for the tutor (None when manim isn't installed).
studio: AnimationStudio | None = None


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    global agent, studio
    try:
        # First start after learners were added: one learner named after
        # the parent page's student, so nothing changes for one child.
        learner_store.ensure_default(progress_store.student_name())
    except Exception:  # noqa: BLE001
        log.exception("could not set up the learners folder")
    if API_KEY:
        agent = GeminiLive(API_KEY)
    studio = build_studio(getattr(agent, "client", None))
    log.info("[server] http://localhost:%s", os.environ.get("PORT", "3000"))
    log.info("[server] tutor tools: %s", tools_summary(tutor_tool_status()))
    log.info("[server] live model: %s", DEFAULT_LIVE_MODEL)
    log.info(
        "[server] openai realtime model: %s%s",
        DEFAULT_OPENAI_REALTIME_MODEL,
        "" if OPENAI_API_KEY else " (OPENAI_API_KEY not set)",
    )
    yield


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
async def practice_catalog(learner: str = "") -> dict:
    """Course and unit picker boards for the top bar's Courses menu
    (with ?learner=, each unit tile carries its mastery state)."""
    known = learner_store.get(learner) if learner else None
    if known is None:
        return catalog_boards()
    return catalog_boards(mastery=mastery.compute(learner_store.history(known["id"])))


# ---------- Learners (learners.py) ----------

def _public_learner(p: dict) -> dict:
    return {k: p.get(k) for k in ("id", "name", "avatar", "voices", "recent_courses", "default")}


def _learner_or_404(learner_id: str) -> dict:
    profile = learner_store.get(learner_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="No such learner.")
    return profile


@app.get("/api/learners")
async def learners_list() -> dict:
    """For the board's name chip: no PIN, only names and preferences."""
    return {"learners": [_public_learner(p) for p in learner_store.list()], "default": learner_store.default_id()}


@app.post("/api/learners")
async def learners_add(request: Request) -> dict:
    _require_parent(request)
    body = await request.json()
    try:
        return _public_learner(learner_store.create(body.get("name"), avatar=body.get("avatar")))
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@app.put("/api/learners/{learner_id}")
async def learners_update(learner_id: str, request: Request) -> dict:
    _require_parent(request)
    _learner_or_404(learner_id)
    body = await request.json()
    try:
        return _public_learner(learner_store.update(learner_id, **{
            k: body[k] for k in ("name", "default", *PREF_FIELDS) if k in body
        }))
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@app.put("/api/learners/{learner_id}/prefs")
async def learners_prefs(learner_id: str, request: Request) -> dict:
    """The board remembers a learner's avatar, voices and recent courses."""
    _learner_or_404(learner_id)
    body = await request.json()
    return _public_learner(learner_store.update(learner_id, **{k: body[k] for k in PREF_FIELDS if k in body}))


@app.delete("/api/learners/{learner_id}")
async def learners_delete(learner_id: str, request: Request) -> dict:
    _require_parent(request)
    if not learner_store.delete(learner_id):
        raise HTTPException(status_code=404, detail="No such learner.")
    return {"ok": True}


@app.post("/api/learners/{learner_id}/reset")
async def learners_reset(learner_id: str, request: Request) -> dict:
    _require_parent(request)
    if not learner_store.reset(learner_id):
        raise HTTPException(status_code=404, detail="No such learner.")
    return {"ok": True}


@app.get("/api/learners/{learner_id}/mastery")
async def learners_mastery(learner_id: str, request: Request, course: str = "") -> dict:
    """Topic states for the parent page's Skills view. Without a course:
    the courses this learner has practised, with their unit roll-ups."""
    _require_parent(request)
    _learner_or_404(learner_id)
    events = learner_store.history(learner_id)
    m = mastery.compute(events)
    if course:
        return mastery.course_mastery(course, m)
    tree = skill_tree.load_tree()
    practised = []
    for sid, st in m.items():
        c = tree.skills[sid].course
        if st.attempts > 0 and c not in practised:
            practised.append(c)
    return {"courses": [mastery.course_mastery(c, m) for c in practised]}


@app.get("/api/learners/{learner_id}/profile")
async def learners_profile(learner_id: str, request: Request) -> dict:
    """The parent page's profile view: totals and progress over time."""
    _require_parent(request)
    profile = _learner_or_404(learner_id)
    return {"learner": _public_learner(profile), **mastery.profile_summary(learner_store.history(learner_id))}


@app.get("/api/learners/{learner_id}/history")
async def learners_history(learner_id: str, request: Request, limit: int = 100) -> dict:
    _require_parent(request)
    _learner_or_404(learner_id)
    events = learner_store.history(learner_id)
    return {"events": events[-max(1, min(limit, 1000)):][::-1]}


@app.get("/api/skills/{course}")
async def skills_course(course: str) -> dict:
    tree = skill_tree.load_tree()
    if not tree.course_skills(course):
        raise HTTPException(status_code=404, detail="No such course.")
    return skill_tree.tree_json(course, tree)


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


def _homework_skills(relay: TutorSession | None) -> list[tuple[str, str]]:
    """Topics a homework session's report may tag problems with: the
    covered topics of the course unit setCourseUnit named. None when the
    session did practice problems (they are recorded already)."""
    practice = getattr(relay, "practice", None)
    if practice is None or practice.course_level is None or practice.used or practice.current:
        return []
    level = practice.course_level
    out = []
    for unit, topics in covered_units(level)[-2:]:  # this unit and the one before
        out += [(skill_tree.skill_id(level.course.id, t.code), t.title) for t in topics]
    return out


async def _save_progress_report(
    transcript: TutorTranscript, learner: dict | None = None, skills: list[tuple[str, str]] | None = None
) -> None:
    generate = None
    if agent is not None:
        generate = lambda prompt: agent.generate(DEFAULT_REPORT_MODEL, prompt)  # noqa: E731
    try:
        report = await build_progress_report(
            transcript,
            generate,
            student=(learner or {}).get("name") or progress_store.student_name(),
            learner=(learner or {}).get("id") or "",
            skills=skills,
        )
        path = await progress_store.save(report)
        log.info("[server] progress report saved: %s", path)
        if learner is not None:
            for event in homework_events(report):
                learner_store.append(learner["id"], event)
    except Exception:  # noqa: BLE001
        log.exception("progress report failed")


def _schedule_progress_report(
    transcript: TutorTranscript | None, learner: dict | None = None, relay: TutorSession | None = None
) -> None:
    """After a tutor session: build + store its report, if reports are on
    and the student actually said something. Homework problems it finds
    in a known course unit feed the learner's mastery (half weight)."""
    if transcript is None:
        return
    transcript.finish()
    if not transcript.has_student_activity() or not progress_store.reports_enabled():
        return
    task = asyncio.create_task(_save_progress_report(transcript, learner, _homework_skills(relay)))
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


@app.get("/api/avatar")
async def avatar_info() -> dict[str, Any]:
    """The optional photo avatar (avatar_proxy.py): off unless AVATAR_URL
    points at a running avatar service."""
    return await avatar_status()


@app.websocket("/avatar")
async def avatar_ws(client_ws: WebSocket) -> None:
    await relay_avatar(client_ws)


@app.websocket("/ws")
async def ws_endpoint(client_ws: WebSocket) -> None:
    """The live homework tutor: picks the provider and voice, opens the
    model session (and the Debug capture), then hands everything that
    happens while it is open to tutor_session.TutorSession."""
    await client_ws.accept()
    params = client_ws.query_params

    # ``?provider=openai`` talks through OpenAI Realtime instead of Gemini
    # Live; ``?voice=`` comes from the board's Voice menu (unknown names
    # fall back to the provider default, voices.py).
    provider = "openai" if params.get("provider") == "openai" else "gemini"
    voice = pick_voice(provider, params.get("voice"))

    async def fail(message: str) -> None:
        try:
            await client_ws.send_text(json.dumps({"type": "error", "message": message}))
            await client_ws.close(code=1011)
        except Exception:  # noqa: BLE001
            pass

    if provider == "openai" and not OPENAI_API_KEY:
        await fail("Server has no OPENAI_API_KEY configured.")
        return
    if provider == "gemini" and agent is None:
        await fail("Server has no GEMINI_API_KEY configured.")
        return

    # Who is learning (?learner= from the board's name chip, else the
    # default learner): practice skips what they did before, and the
    # prompt gets a short note on what they have practised.
    learner = learner_store.resolve(params.get("learner"))
    history = LearnerHistory(learner_store, learner["id"], session_id=secrets.token_hex(6)) if learner else None
    learner_note = ""
    if history is not None:
        try:
            learner_note = mastery.tutor_note(learner["name"], history.events, mastery.compute(history.events))
        except Exception:  # noqa: BLE001 - the session must open regardless
            log.exception("learner note failed")

    # explainWithAnimation is offered only when this server can render.
    animations_on = studio is not None
    instructions = build_tutor_system_instruction(animations=animations_on, learner_note=learner_note)
    tools = build_tutor_tool_declarations(animations=animations_on)
    # Every session keeps a transcript for the parent progress report.
    transcript = TutorTranscript(provider=provider)

    async def safe_send(obj: dict) -> None:
        if obj.get("type") == "gemini":
            transcript.observe_server(obj.get("payload"))
        try:
            await client_ws.send_text(json.dumps(obj))
        except Exception:  # noqa: BLE001
            pass

    def open_session_ctx():
        if provider == "openai":
            return openai_realtime_session(
                api_key=OPENAI_API_KEY, instructions=instructions, tools=tools, voice=voice
            )
        return agent.tutor_session(animations=animations_on, voice=voice, learner_note=learner_note)

    # Read each paper photo with a full vision model and hand the live
    # model a transcription (see paper_reader). Needs Gemini even when
    # OpenAI does the talking.
    reader: PageReader | None = None
    gemini_client = getattr(agent, "client", None)
    if PAPER_READ_ENABLED and gemini_client is not None:
        reader = PageReader(gemini_reader(gemini_client, DEFAULT_PAPER_MODEL))
    relay = TutorSession(
        client_ws=client_ws,
        send=safe_send,
        reader=reader,
        studio=studio,
        gemini_client=gemini_client,
        transcript=transcript,
        learner=history,
    )

    try:
        async with open_session_ctx() as session:
            opened: dict[str, Any] = {"type": "live_open", "mode": "tutor", "provider": provider}
            if learner:
                opened["learner"] = {"id": learner["id"], "name": learner["name"]}
            if voice:
                opened["voice"] = voice
            # What this session's model was actually given (Debug panel).
            opened["tools"] = [fd.name for t in tools for fd in t.function_declarations or []]
            await safe_send(opened)

            # Debug-mode prompt capture (see session_capture). Never allowed
            # to break the session: any capture error just turns capture off.
            capture: SessionCapture | None = None
            if params.get("capture") == "1":
                try:
                    capture = SessionCapture(
                        mode="tutor",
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
        name = "OpenAI Realtime" if provider == "openai" else "Gemini Live"
        await fail(f"Failed to open {name} session: {err}")
    finally:
        _schedule_progress_report(transcript, learner, relay)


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
