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

import httpx
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket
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
from .session_capture import SessionCapture, is_valid_session_id, list_captures
from .feedback_store import feedback_file, list_feedback, save_feedback
from .avatar_proxy import avatar_status, relay_avatar
from . import families as fam_mod
from .families import Families, Family, NotAllowed, home_family
from . import google_signin
from fastapi.responses import RedirectResponse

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
# Signed-in families on a hosted server (families.py, docs/gcp.md); unused
# at home, where every request gets the one household above.
families = Families()
# Live tutor sessions open right now (MAX_LIVE_SESSIONS).
_live_sessions = 0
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
        # (Hosted: each family gets its own on first sign-in, families.py.)
        if not fam_mod.hosted():
            learner_store.ensure_default(progress_store.student_name())
    except Exception:  # noqa: BLE001
        log.exception("could not set up the learners folder")
    if fam_mod.hosted():
        log.info("[server] hosted: families from %s, data in %s", fam_mod.FAMILIES_FILE or "(FAMILIES_FILE unset: nobody can sign in)", fam_mod.FAMILIES_DIR)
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


# ---------- Which family a request is for (families.py) ----------

def family_for(conn: Request | WebSocket) -> Family:
    """The home household, or on a hosted server the signed-in family."""
    if not fam_mod.hosted():
        return home_family(progress_store, learner_store)
    return families.for_headers(conn.headers, conn.cookies)


def request_family(request: Request) -> Family:
    try:
        return family_for(request)
    except NotAllowed:
        raise HTTPException(status_code=403, detail="This account is not invited to MyTutor.")


def same_origin(conn: Request | WebSocket) -> bool:
    """Hosted: a socket must come from our own page, so another site the
    family has open can't start sessions in their name."""
    origin = conn.headers.get("origin")
    if not origin:
        return True
    from urllib.parse import urlparse

    return urlparse(origin).netloc == conn.headers.get("host", "")


# ---------- "Sign in with Google" (google_signin.py) ----------

# Pages that need a signed-in, invited family; the rest of the static
# files (scripts, styles, icons) hold nothing private.
_GUARDED_PAGES = {"/", "/index.html", "/parent.html"}


@app.middleware("http")
async def signin_gate(request: Request, call_next):
    if google_signin.enabled() and request.url.path in _GUARDED_PAGES:
        try:
            families.for_headers(request.headers, request.cookies)
        except NotAllowed:
            return RedirectResponse("/signin.html", status_code=302)
    return await call_next(request)


@app.get("/api/auth/config")
async def auth_config(request: Request) -> dict:
    email = fam_mod.signed_in_email(request.headers, request.cookies) if google_signin.enabled() else ""
    return {"clientId": google_signin.GOOGLE_CLIENT_ID, "email": email}


@app.post("/api/auth/google")
async def auth_google(request: Request) -> JSONResponse:
    if not google_signin.enabled():
        raise HTTPException(status_code=404, detail="Sign-in is off on this server.")
    body = await request.json()
    try:
        email = await google_signin.verify_id_token(str(body.get("credential") or ""))
    except google_signin.BadToken as err:
        log.warning("[signin] rejected token: %s", err)
        raise HTTPException(status_code=401, detail="Google sign-in didn't work. Try again.")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Couldn't reach Google. Try again.")
    try:
        fam = families.for_email(email)
    except NotAllowed:
        log.info("[signin] %s is not invited", email)
        raise HTTPException(status_code=403, detail=f"{email} is not invited to MyTutor.")
    log.info("[signin] %s signed in (family %s)", email, fam.id)
    response = JSONResponse({"ok": True, "email": email, "family": fam.name})
    secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        google_signin.COOKIE, google_signin.make_cookie(email),
        max_age=int(google_signin.SESSION_DAYS * 86400), httponly=True, secure=secure, samesite="lax",
    )
    return response


@app.post("/api/auth/signout")
async def auth_signout() -> JSONResponse:
    response = JSONResponse({"ok": True})
    response.delete_cookie(google_signin.COOKIE)
    return response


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
async def practice_catalog(learner: str = "", fam: Family = Depends(request_family)) -> dict:
    """Course and unit picker boards for the top bar's Courses menu
    (with ?learner=, each unit tile carries its mastery state)."""
    known = fam.learners.get(learner) if learner else None
    if known is None:
        return catalog_boards()
    return catalog_boards(mastery=mastery.compute(fam.learners.history(known["id"])))


# ---------- Learners (learners.py) ----------

def _public_learner(p: dict) -> dict:
    return {k: p.get(k) for k in ("id", "name", "avatar", "voices", "recent_courses", "default")}


def _learner_or_404(fam: Family, learner_id: str) -> dict:
    profile = fam.learners.get(learner_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="No such learner.")
    return profile


@app.get("/api/learners")
async def learners_list(fam: Family = Depends(request_family)) -> dict:
    """For the board's name chip: no PIN, only names and preferences."""
    return {"learners": [_public_learner(p) for p in fam.learners.list()], "default": fam.learners.default_id()}


@app.post("/api/learners")
async def learners_add(request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    body = await request.json()
    try:
        return _public_learner(fam.learners.create(body.get("name"), avatar=body.get("avatar")))
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@app.put("/api/learners/{learner_id}")
async def learners_update(learner_id: str, request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    _learner_or_404(fam, learner_id)
    body = await request.json()
    try:
        return _public_learner(fam.learners.update(learner_id, **{
            k: body[k] for k in ("name", "default", *PREF_FIELDS) if k in body
        }))
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@app.put("/api/learners/{learner_id}/prefs")
async def learners_prefs(learner_id: str, request: Request, fam: Family = Depends(request_family)) -> dict:
    """The board remembers a learner's avatar, voices and recent courses."""
    _learner_or_404(fam, learner_id)
    body = await request.json()
    return _public_learner(fam.learners.update(learner_id, **{k: body[k] for k in PREF_FIELDS if k in body}))


@app.delete("/api/learners/{learner_id}")
async def learners_delete(learner_id: str, request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    if not fam.learners.delete(learner_id):
        raise HTTPException(status_code=404, detail="No such learner.")
    return {"ok": True}


@app.post("/api/learners/{learner_id}/reset")
async def learners_reset(learner_id: str, request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    if not fam.learners.reset(learner_id):
        raise HTTPException(status_code=404, detail="No such learner.")
    return {"ok": True}


@app.get("/api/learners/{learner_id}/mastery")
async def learners_mastery(learner_id: str, request: Request, course: str = "", fam: Family = Depends(request_family)) -> dict:
    """Topic states for the parent page's Skills view. Without a course:
    the courses this learner has practised, with their unit roll-ups."""
    _require_parent(request, fam)
    _learner_or_404(fam, learner_id)
    events = fam.learners.history(learner_id)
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
async def learners_profile(learner_id: str, request: Request, fam: Family = Depends(request_family)) -> dict:
    """The parent page's profile view: totals and progress over time."""
    _require_parent(request, fam)
    profile = _learner_or_404(fam, learner_id)
    return {"learner": _public_learner(profile), **mastery.profile_summary(fam.learners.history(learner_id))}


@app.get("/api/learners/{learner_id}/history")
async def learners_history(learner_id: str, request: Request, limit: int = 100, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    _learner_or_404(fam, learner_id)
    events = fam.learners.history(learner_id)
    return {"events": events[-max(1, min(limit, 1000)):][::-1]}


@app.get("/api/skills/{course}")
async def skills_course(course: str, fam: Family = Depends(request_family)) -> dict:
    tree = skill_tree.load_tree()
    if not tree.course_skills(course):
        raise HTTPException(status_code=404, detail="No such course.")
    return skill_tree.tree_json(course, tree)


# ---------- Parent progress reports ----------

def _require_parent(request: Request, fam: Family) -> None:
    auth = request.headers.get("authorization") or ""
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    if not fam.progress.token_valid(token):
        raise HTTPException(status_code=401, detail="Parent PIN required.")


@app.get("/api/parent/status")
async def parent_status(fam: Family = Depends(request_family)) -> dict:
    s = fam.progress.public_settings()
    return {"pin_set": s["pin_set"], "enabled": s["enabled"]}


@app.post("/api/parent/setup")
async def parent_setup(request: Request, fam: Family = Depends(request_family)) -> dict:
    if fam.progress.public_settings()["pin_set"]:
        raise HTTPException(status_code=409, detail="A PIN is already set. Log in instead.")
    body = await request.json()
    try:
        fam.progress.set_pin(str(body.get("pin") or ""))
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    return {"token": fam.progress.issue_token()}


@app.post("/api/parent/login")
async def parent_login(request: Request, fam: Family = Depends(request_family)) -> dict:
    body = await request.json()
    if not fam.progress.check_pin(str(body.get("pin") or "")):
        await asyncio.sleep(1)  # slow down guessing
        raise HTTPException(status_code=401, detail="Wrong PIN.")
    return {"token": fam.progress.issue_token()}


@app.get("/api/parent/settings")
async def parent_get_settings(request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    return fam.progress.public_settings()


@app.put("/api/parent/settings")
async def parent_put_settings(request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    body = await request.json()
    if body.get("new_pin"):
        try:
            fam.progress.set_pin(str(body["new_pin"]))
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from err
    enabled = body.get("enabled")
    student = body.get("student")
    settings = fam.progress.update_settings(
        enabled=bool(enabled) if enabled is not None else None,
        student=str(student) if student is not None else None,
    )
    # A PIN change logs every page out; hand this one a fresh token.
    if body.get("new_pin"):
        settings["token"] = fam.progress.issue_token()
    return settings


@app.get("/api/parent/reports")
async def parent_reports(request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    return {"reports": await fam.progress.list()}


@app.get("/api/parent/reports/{report_id}")
async def parent_report(report_id: str, request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    report = await fam.progress.load(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return report


@app.delete("/api/parent/reports/{report_id}")
async def parent_delete_report(report_id: str, request: Request, fam: Family = Depends(request_family)) -> dict:
    _require_parent(request, fam)
    if not await fam.progress.delete(report_id):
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
    transcript: TutorTranscript,
    learner: dict | None = None,
    skills: list[tuple[str, str]] | None = None,
    fam: Family | None = None,
) -> None:
    fam = fam or home_family(progress_store, learner_store)
    generate = None
    if agent is not None:
        generate = lambda prompt: agent.generate(DEFAULT_REPORT_MODEL, prompt)  # noqa: E731
    try:
        report = await build_progress_report(
            transcript,
            generate,
            student=(learner or {}).get("name") or fam.progress.student_name(),
            learner=(learner or {}).get("id") or "",
            skills=skills,
        )
        path = await fam.progress.save(report)
        log.info("[server] progress report saved: %s", path)
        if learner is not None:
            for event in homework_events(report):
                fam.learners.append(learner["id"], event)
    except Exception:  # noqa: BLE001
        log.exception("progress report failed")


def _schedule_progress_report(
    transcript: TutorTranscript | None,
    learner: dict | None = None,
    relay: TutorSession | None = None,
    fam: Family | None = None,
) -> None:
    """After a tutor session: build + store its report, if reports are on
    and the student actually said something. Homework problems it finds
    in a known course unit feed the learner's mastery (half weight)."""
    if transcript is None:
        return
    transcript.finish()
    fam = fam or home_family(progress_store, learner_store)
    if not transcript.has_student_activity() or not fam.progress.reports_enabled():
        return
    task = asyncio.create_task(_save_progress_report(transcript, learner, _homework_skills(relay), fam))
    _report_tasks.add(task)
    task.add_done_callback(_report_tasks.discard)

# ---------- Debug prompt captures (session_capture) ----------

@app.get("/api/captures")
async def api_captures(fam: Family = Depends(request_family)) -> JSONResponse:
    return JSONResponse({"captures": await asyncio.to_thread(list_captures, fam.capture_dir)})


@app.get("/api/captures/{session_id}.jsonl")
async def api_capture_jsonl(session_id: str, fam: Family = Depends(request_family)) -> FileResponse:
    path = fam.capture_dir / f"{session_id}.jsonl"
    if not is_valid_session_id(session_id) or not path.is_file():
        raise HTTPException(status_code=404, detail="No such capture")
    return FileResponse(path, media_type="application/x-ndjson", filename=path.name)


@app.get("/api/captures/{session_id}.zip")
async def api_capture_zip(session_id: str, fam: Family = Depends(request_family)) -> Response:
    root = fam.capture_dir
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
async def api_feedback(request: Request, fam: Family = Depends(request_family)) -> JSONResponse:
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
            save_feedback, record, images if isinstance(images, dict) else {}, server=server_info,
            directory=fam.feedback_dir,
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    log.info("[server] feedback %s (%s): %s", doc["id"], doc.get("pane"), (doc.get("note") or "")[:80])
    return JSONResponse({"id": doc["id"], "images": doc["images"]})


@app.get("/api/feedback")
async def api_feedback_list(fam: Family = Depends(request_family)) -> JSONResponse:
    return JSONResponse({"feedback": await asyncio.to_thread(list_feedback, fam.feedback_dir)})


@app.get("/api/feedback/{feedback_id}/{name}")
async def api_feedback_file(feedback_id: str, name: str, fam: Family = Depends(request_family)) -> FileResponse:
    path = feedback_file(feedback_id, name, fam.feedback_dir)
    if path is None:
        raise HTTPException(status_code=404, detail="No such feedback")
    return FileResponse(path)


# ---------- /ws — Live API relay ----------

@app.get("/api/animations/{key}.mp4")
async def api_animation(key: str, fam: Family = Depends(request_family)) -> FileResponse:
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


DAILY_LIMIT_TEXT = "That's all the tutor time for today. See you tomorrow!"
BUSY_TEXT = "The tutor is busy with other students right now. Try again in a few minutes."
SESSION_LIMIT_TEXT = "Time for a break! Tap Start to keep going."
WRAP_UP_SEC = 120
WRAP_UP_NOTE = (
    "(About two minutes are left in this session. Finish the step you are on, "
    "then tell the student it's time for a short break. Don't start anything new.)"
)


def session_limit(fam: Family) -> float | None:
    """Seconds this session may run: the smaller of SESSION_MAX_MINUTES and
    what is left of the family's daily minutes. None = no limit."""
    limits = []
    if fam_mod.SESSION_MAX_MINUTES > 0:
        limits.append(fam_mod.SESSION_MAX_MINUTES * 60)
    left = fam.minutes_left()
    if left is not None:
        limits.append(left * 60)
    return min(limits) if limits else None


async def end_for_today(client_ws: WebSocket, text: str, reason: str = "limit") -> None:
    """Tell the board why it is closing (it shows ``message``), then close."""
    try:
        await client_ws.send_text(json.dumps({"type": "live_close", "reason": reason, "message": text}))
        await client_ws.close(code=1000)
    except Exception:  # noqa: BLE001
        pass


async def run_with_limit(
    relay: TutorSession, session: Any, capture: SessionCapture | None, client_ws: WebSocket, limit: float | None
) -> None:
    """relay.run, cut off after ``limit`` seconds: two minutes before, the
    tutor is asked to wrap up; at the end the board says why it stopped."""
    if limit is None:
        await relay.run(session, capture)
        return
    run = asyncio.create_task(relay.run(session, capture))

    async def clock() -> None:
        if limit > WRAP_UP_SEC * 2:
            await asyncio.sleep(limit - WRAP_UP_SEC)
            try:
                await relay.note(WRAP_UP_NOTE, "time_limit")
            except Exception:  # noqa: BLE001
                log.exception("wrap-up note failed")
            await asyncio.sleep(WRAP_UP_SEC)
        else:
            await asyncio.sleep(limit)

    timer = asyncio.create_task(clock())
    done, _ = await asyncio.wait({run, timer}, return_when=asyncio.FIRST_COMPLETED)
    if run in done:
        timer.cancel()
        run.result()
        return
    # Tell the board first: cancelling the relay sends a plain live_close.
    await end_for_today(client_ws, session_limit_reason(limit), reason="time_limit")
    run.cancel()
    try:
        await run
    except (asyncio.CancelledError, Exception):  # noqa: BLE001
        pass


def session_limit_reason(limit: float) -> str:
    max_sec = fam_mod.SESSION_MAX_MINUTES * 60
    return SESSION_LIMIT_TEXT if max_sec > 0 and limit >= max_sec else DAILY_LIMIT_TEXT


@app.websocket("/ws")
async def ws_endpoint(client_ws: WebSocket) -> None:
    """The live homework tutor: picks the provider and voice, opens the
    model session (and the Debug capture), then hands everything that
    happens while it is open to tutor_session.TutorSession."""
    global _live_sessions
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

    # Which family (hosted server) and how long this session may last.
    try:
        fam = family_for(client_ws)
    except NotAllowed:
        await fail("This account is not invited to MyTutor.")
        return
    if fam_mod.hosted() and not same_origin(client_ws):
        await fail("Sessions can only start from the MyTutor page.")
        return
    limit = session_limit(fam)
    if limit is not None and limit <= 0:
        await end_for_today(client_ws, DAILY_LIMIT_TEXT)
        return
    if fam_mod.MAX_LIVE_SESSIONS and _live_sessions >= fam_mod.MAX_LIVE_SESSIONS:
        await end_for_today(client_ws, BUSY_TEXT)
        return

    # Who is learning (?learner= from the board's name chip, else the
    # default learner): practice skips what they did before, and the
    # prompt gets a short note on what they have practised.
    learner = fam.learners.resolve(params.get("learner"))
    history = LearnerHistory(fam.learners, learner["id"], session_id=secrets.token_hex(6)) if learner else None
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

    _live_sessions += 1
    loop = asyncio.get_running_loop()
    started: float | None = None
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
                        directory=fam.capture_dir,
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

            started = loop.time()
            await run_with_limit(relay, session, capture, client_ws, limit)
    except Exception as err:  # noqa: BLE001
        name = "OpenAI Realtime" if provider == "openai" else "Gemini Live"
        await fail(f"Failed to open {name} session: {err}")
    finally:
        _live_sessions -= 1
        # Schedule the report before any await: a disconnect can cancel
        # this handler at the next await, which would skip the report.
        _schedule_progress_report(transcript, learner, relay, fam)
        if started is not None:
            await asyncio.to_thread(fam.add_usage, loop.time() - started)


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
