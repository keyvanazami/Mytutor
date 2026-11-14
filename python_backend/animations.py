"""Short Manim animations of a math idea, for a student who is really stuck.

The tutor calls ``explainWithAnimation`` (tutor_mode) with the idea to
explain. That call is answered at once ("drawing, keep talking") and the
work happens here in the background:

  1. A Gemini text model writes one Manim scene for the idea, with its
     own example numbers (never the student's problem or its answer).
  2. The code is checked (``check_scene_code``) and rendered by the
     ``manim`` command in a locked-down subprocess with a timeout. If the
     render fails, the error goes back to the model once for a fix.
  3. The MP4 is cached under ANIMATION_DIR by concept, so asking for the
     same idea again is instant, and server.py tells the board to play it.

Generated code is untrusted (the concept text can carry what the student
said), so before it runs it must pass an AST check: imports only from
manim/numpy/math, no file, process or network access, no dunder tricks.
It then runs with a scrubbed environment (no API keys), a temp working
directory, CPU/file-size limits and a wall-clock timeout. That is a
filter, not a real sandbox; see README "Math animations".

After a fresh render a critic model watches the video
(animation_critic.py); if it finds a major issue the scene is revised
and rendered once more. Library and saved clips are not re-reviewed.

Before any of that, the studio looks in the prebuilt library
(animation_library.py: hand-written scenes for AP Precalculus and AP
Calculus AB/BC, rendered ahead of time) and plays a matching video at
once instead of writing a new one. With library videos but no manim,
only library animations are offered.

Every animation it does draw is kept (animation_store.py): the video,
its scene code and a JSON record of what it was made for (concept,
problem, course/unit, model, render time...). Later requests, also in
later sessions, look through those saved clips after the library and
play a match instead of rendering again.

Knobs (env): ANIMATIONS=0 turns it off, GEMINI_ANIMATION_MODEL picks the
code model, ANIMATION_QUALITY l|m|h, ANIMATION_RENDER_TIMEOUT (seconds),
ANIMATION_DIR, MANIM_CMD (e.g. "/path/to/venv/bin/manim"),
ANIMATIONS_PER_SESSION.
"""
from __future__ import annotations

import ast
import asyncio
import hashlib
import logging
import os
import re
import shlex
import shutil
import signal
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable

from google.genai import types

from .settings import env_flag, env_num
from .animation_library import ChooseFn, LibraryMatcher, MatchContext, gemini_library_chooser, load_matcher, rendered_count
from .animation_finder import AnimationFinder
from .animation_store import REUSE_ENABLED, AnimationStore
from .animation_critic import (
    CRITIC_ENABLED,
    CRITIC_LIVE,
    DEFAULT_CRITIC_MODEL,
    Critique,
    CriticFn,
    critic_label,
    gemini_critic,
    review,
    revise_prompt,
)

log = logging.getLogger(__name__)


ANIMATIONS_ENABLED = env_flag("ANIMATIONS")
DEFAULT_ANIMATION_MODEL = os.environ.get("GEMINI_ANIMATION_MODEL", "gemini-flash-latest")
ANIMATION_QUALITY = os.environ.get("ANIMATION_QUALITY", "m").strip().lower()
if ANIMATION_QUALITY not in ("l", "m", "h"):
    ANIMATION_QUALITY = "m"
RENDER_TIMEOUT = env_num("ANIMATION_RENDER_TIMEOUT", 120)
ANIMATIONS_PER_SESSION = int(env_num("ANIMATIONS_PER_SESSION", 4))
ANIMATION_DIR = Path(
    os.environ.get("ANIMATION_DIR")
    or Path(__file__).resolve().parent.parent / "data" / "animations"
)
# Bump when the scene prompt changes so old cached videos are not reused.
GENERATOR_VERSION = "1"
SCENE_CLASS = "MathScene"
BOARD_COLOR = "#24412f"  # --board in frontend/board.css
MAX_CODE_CHARS = 15000
MAX_ATTEMPTS = 2
WRITE_TIMEOUT = 90  # seconds for the model to write one scene

_KEY_RE = re.compile(r"^[0-9a-f]{16}$")


def is_valid_key(key: str) -> bool:
    return bool(_KEY_RE.match(key or ""))


# ---------- Finding manim ----------


def manim_command() -> list[str] | None:
    """How to run manim here, or None if it is not installed."""
    custom = os.environ.get("MANIM_CMD", "").strip()
    if custom:
        return shlex.split(custom)
    exe = shutil.which("manim")
    if exe:
        return [exe]
    try:
        import importlib.util

        if importlib.util.find_spec("manim") is not None:
            return [sys.executable, "-m", "manim"]
    except Exception:  # noqa: BLE001
        pass
    return None


def latex_available() -> bool:
    """MathTex needs a LaTeX install; without one scenes use Text only."""
    return shutil.which("latex") is not None and shutil.which("dvisvgm") is not None


# ---------- Checking generated code ----------

ALLOWED_IMPORTS = {"manim", "numpy", "math"}
FORBIDDEN_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars",
    "getattr", "setattr", "delattr", "input", "breakpoint", "exit", "quit", "help",
    "memoryview", "type", "object", "super", "classmethod", "staticmethod",
    "os", "sys", "subprocess", "shutil", "pathlib", "Path", "socket", "builtins",
    "importlib", "config", "tempconfig",
    # Manim mobjects that read files from disk.
    "ImageMobject", "SVGMobject", "Code", "Sound",
}
FORBIDDEN_ATTRS = {
    # numpy file I/O and friends.
    "save", "savetxt", "savez", "savez_compressed", "load", "loadtxt", "genfromtxt",
    "fromfile", "tofile", "memmap", "DataSource", "ctypeslib", "lib", "testing",
    "f2py", "distutils", "show_config", "add_sound", "renderer", "file_writer",
    "system", "popen",
}
LATEX_NAMES = {
    "MathTex", "Tex", "SingleStringMathTex", "Title", "BulletedList", "DecimalNumber",
    "Integer", "Variable", "Matrix", "IntegerMatrix", "DecimalMatrix", "MobjectMatrix",
    "BraceLabel", "BraceText", "MathTable", "DecimalTable", "IntegerTable",
}


def check_scene_code(code: str, *, allow_latex: bool) -> list[str]:
    """Problems that stop ``code`` from being rendered (empty = OK)."""
    if len(code) > MAX_CODE_CHARS:
        return ["code is too long"]
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        return [f"syntax error line {err.lineno}: {err.msg}"]
    problems: list[str] = []
    found_scene = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_IMPORTS:
                    problems.append(f"import {alias.name} is not allowed")
        elif isinstance(node, ast.ImportFrom):
            if node.level or (node.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                problems.append(f"from {node.module} import is not allowed")
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_NAMES or node.id.startswith("__"):
                problems.append(f"{node.id} is not allowed")
            elif not allow_latex and node.id in LATEX_NAMES:
                problems.append(f"{node.id} needs LaTeX, which is not installed; use Text")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr in FORBIDDEN_ATTRS:
                problems.append(f".{node.attr} is not allowed")
        elif isinstance(node, (ast.Global, ast.Nonlocal, ast.AsyncFunctionDef, ast.Await)):
            problems.append(f"{type(node).__name__} is not allowed")
        elif isinstance(node, ast.keyword) and not allow_latex:
            if node.arg in ("include_numbers", "add_coordinates") and not (
                isinstance(node.value, ast.Constant) and node.value.value is False
            ):
                problems.append(f"{node.arg} needs LaTeX, which is not installed; label with Text")
        elif isinstance(node, ast.ClassDef) and node.name == SCENE_CLASS:
            found_scene = True
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in ("add_coordinates", "get_axis_labels", "get_graph_label") and not allow_latex:
                problems.append(f".{node.func.attr} needs LaTeX, which is not installed; label with Text")
    if not found_scene:
        problems.append(f"no class {SCENE_CLASS}")
    # Same problem reported once is enough for the fix-up prompt.
    return list(dict.fromkeys(problems))


def extract_code(text: str) -> str:
    """The python block from a model reply (or the reply itself)."""
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", text or "", re.S)
    return (m.group(1) if m else text or "").strip()


# ---------- Writing the scene ----------


def scene_prompt(concept: str, plan: str, avoid: str, *, allow_latex: bool, seconds: int = 30) -> str:
    math_rule = (
        "LaTeX is installed: use MathTex for formulas (raw strings, e.g. "
        "MathTex(r\"\\frac{a}{b}\")), Text for words."
        if allow_latex
        else "LaTeX is NOT installed: never use MathTex, Tex, DecimalNumber, "
        "Integer, Matrix, Title, BulletedList, BraceLabel, include_numbers=True, "
        "add_coordinates or get_axis_labels. Write every label and formula with "
        "Text (use unicode like ×, ÷, −, ², √, π, ≤) and put numbers on axes by "
        "placing Text objects yourself."
    )
    return (
        "Write one Manim Community Edition (v0.18 or newer) scene that teaches a "
        "school student a math idea visually. It will play silently on a "
        "chalkboard while a tutor talks, so the picture must carry the idea.\n\n"
        f"Idea to explain: {concept}\n"
        f"What the animation should show: {plan or '(your choice; the simplest picture that makes the idea click)'}\n"
        f"Never use or show these (the student's own problem and its answer): {avoid or '(none given)'}\n\n"
        "Rules:\n"
        "- Teach the general idea with your own simple example numbers. Never "
        "work the student's problem, never show its answer, and never use the "
        "numbers or expressions listed above. If it helps, end on a short "
        "question that sends them back to their own problem (e.g. 'Now try "
        "it on your step'), not on a solution to it.\n"
        f"- Exactly one class named {SCENE_CLASS}(Scene) (or MovingCameraScene) "
        "with a construct method. Start with "
        f"self.camera.background_color = \"{BOARD_COLOR}\".\n"
        "- Chalk colors that read on dark green: WHITE, YELLOW, BLUE_B, "
        "GREEN_B, ORANGE, PINK. Big type (font_size 36 or more) for a tablet "
        "seen from a desk. Keep everything inside the frame; use .scale_to_fit_width "
        "or arrange/next_to so nothing overlaps or runs off screen.\n"
        f"- About {seconds} seconds in total: 3 to 6 short steps, each built "
        "with Create/Write/Transform/FadeIn and followed by self.wait(1.5) or "
        "more so it can be read. Few words on screen at a time; remove or fade "
        "old parts before adding new ones.\n"
        f"- {math_rule}\n"
        "- Only these imports: from manim import *, import numpy as np, import "
        "math. No files, images, SVGs, sounds, network, os/sys, the config "
        "object, getattr/eval/exec, or names starting with an underscore.\n"
        "Reply with only the code in one ```python block."
    )


def fix_prompt(original_prompt: str, code: str, error: str) -> str:
    return (
        original_prompt
        + "\n\nYour previous code failed. Fix it and reply with the whole "
        "corrected scene in one ```python block.\n"
        "Previous code:\n```python\n" + code + "\n```\n"
        "Error:\n" + error[-2500:]
    )


GenerateFn = Callable[[str], Awaitable[str]]


def gemini_scene_writer(client: Any, model: str = DEFAULT_ANIMATION_MODEL) -> GenerateFn:
    """generate(prompt) -> reply text, using ``client.aio``."""
    config = types.GenerateContentConfig(temperature=0.4)

    async def generate(prompt: str) -> str:
        response = await client.aio.models.generate_content(model=model, contents=[prompt], config=config)
        return (response.text or "").strip()

    return generate


# ---------- Rendering ----------


class RenderError(Exception):
    pass


def _child_env(home: str) -> dict[str, str]:
    """Just enough environment for manim + LaTeX; no API keys."""
    keep = ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "WINDIR", "PATHEXT", "COMSPEC")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    env.update(HOME=home, TMPDIR=home, TEMP=home, TMP=home, PYTHONDONTWRITEBYTECODE="1")
    if os.name == "nt":
        # Windows programs find the home folder and their own settings
        # through these (manim needs a home; MiKTeX will not start without
        # its real per-user and shared folders). Folder paths, no secrets.
        for k in ("USERPROFILE", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "ALLUSERSPROFILE", "SYSTEMDRIVE"):
            env[k] = os.environ.get(k, home)
    return env


def _limit_child() -> None:  # pragma: no cover - runs in the child
    try:
        import resource

        cpu = int(RENDER_TIMEOUT) + 5
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
        size = 300 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_FSIZE, (size, size))
    except Exception:  # noqa: BLE001
        pass


RenderFn = Callable[[str, Path], Awaitable[None]]


def manim_renderer(cmd: list[str], *, quality: str = ANIMATION_QUALITY, timeout: float = RENDER_TIMEOUT) -> RenderFn:
    """render(code, out_mp4): run manim on ``code``; RenderError on failure."""

    async def render(code: str, out: Path) -> None:
        with tempfile.TemporaryDirectory(prefix="mytutor-anim-") as tmp:
            (Path(tmp) / "scene.py").write_text(code, encoding="utf-8")
            args = [
                *cmd, "render", f"-q{quality}", "--format", "mp4", "--disable_caching",
                "--progress_bar", "none", "-v", "WARNING", "--media_dir", "media",
                "-o", "scene", "scene.py", SCENE_CLASS,
            ]
            posix = os.name == "posix"
            proc = await asyncio.create_subprocess_exec(
                *args,
                cwd=tmp,
                env=_child_env(tmp),
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                start_new_session=posix,
                preexec_fn=_limit_child if posix else None,
            )
            try:
                output, _ = await asyncio.wait_for(proc.communicate(), timeout)
            except asyncio.TimeoutError:
                _kill(proc)
                await proc.wait()
                raise RenderError(f"render took longer than {int(timeout)} s") from None
            except asyncio.CancelledError:
                # A background build replaced by a new problem: stop manim.
                _kill(proc)
                await proc.wait()
                raise
            text = output.decode("utf-8", "replace")
            videos = [p for p in (Path(tmp) / "media").rglob("*.mp4") if "partial_movie_files" not in p.parts]
            if proc.returncode != 0 or not videos:
                raise RenderError(_error_tail(text) or f"manim exited with {proc.returncode}")
            out.parent.mkdir(parents=True, exist_ok=True)
            part = out.with_suffix(".part")
            shutil.copyfile(videos[0], part)
            part.replace(out)

    return render


def _kill(proc: asyncio.subprocess.Process) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (ProcessLookupError, PermissionError):
        pass


def _error_tail(text: str, lines: int = 25) -> str:
    """The useful end of a manim traceback (rich boxes stripped)."""
    kept = [ln.strip(" │╭╮╰╯─") for ln in text.splitlines()]
    kept = [ln for ln in kept if ln.strip()]
    return "\n".join(kept[-lines:])


# ---------- Jobs ----------


def cache_key(concept: str, plan: str, avoid: str, *, allow_latex: bool) -> str:
    norm = lambda s: " ".join((s or "").lower().split())  # noqa: E731
    raw = "\x1f".join([GENERATOR_VERSION, "tex" if allow_latex else "text", norm(concept), norm(plan), norm(avoid)])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


@dataclass
class AnimationResult:
    ok: bool
    key: str
    error: str = ""
    cached: bool = False
    library_id: str = ""  # set when the video came from the prebuilt library
    saved: bool = False  # an earlier generated animation, played again
    why: str = ""  # how the library/saved lookup went, for the Debug panel
    critic: dict | None = None  # the critic's verdict (animation_critic.py)
    revised: bool = False  # re-rendered once after a major critic issue

    @property
    def critic_text(self) -> str:
        """One line on the critic's verdict for the Debug panel ('' if none)."""
        return critic_label(self.critic, self.revised)

    @property
    def url(self) -> str:
        return f"/api/animations/{self.key}.mp4"


class AnimationStudio:
    """Writes + renders scenes, one render at a time for the whole server
    (renders are CPU heavy), with the same concept shared between askers."""

    def __init__(
        self,
        generate: GenerateFn,
        render: RenderFn | None,
        *,
        out_dir: Path = ANIMATION_DIR,
        allow_latex: bool = False,
        attempts: int = MAX_ATTEMPTS,
        library: LibraryMatcher | None = None,
        store: AnimationStore | None = None,
        saved_choose: ChooseFn | None = None,
        model: str = "",
        quality: str = ANIMATION_QUALITY,
        critic: CriticFn | None = None,
        critic_live: bool = CRITIC_LIVE,
    ) -> None:
        self._generate = generate
        self._render = render
        self.out_dir = Path(out_dir)
        self.allow_latex = allow_latex
        self.attempts = max(1, attempts)
        self.model = model
        self.quality = quality
        # Reviews fresh renders (animation_critic.py); background jobs
        # only unless critic_live, so a waiting student isn't slowed.
        self.critic = critic
        self.critic_live = critic_live
        # Prebuilt videos (animation_library.py), checked before writing one.
        self.library = library
        # Every animation drawn here, with metadata (animation_store.py),
        # checked after the library. Matching uses the library's model pick.
        self.store = store if store is not None else AnimationStore(self.out_dir)
        # Library first, then saved clips (animation_finder.py).
        self.finder = AnimationFinder(library, self.store, self.key_for, saved_choose, reuse=lambda: REUSE_ENABLED)
        self._lock = asyncio.Lock()
        self._jobs: dict[str, asyncio.Task] = {}
        # Live tool calls waiting on each job. A background (pre)build
        # with nobody waiting may be cancelled; one a student asked for
        # may not.
        self._askers: dict[str, int] = {}
        # Problem fingerprint -> video key for prepared animations, so the
        # same homework problem in a later session (or after a restart)
        # plays at once.
        self.prepared: dict[str, str] = self.store.prepared_map()

    def video_path(self, key: str) -> Path:
        if self.library is not None:
            entry = self.library.library.by_key(key)
            if entry is not None:
                return self.library.library.video_path(entry)
        return self.out_dir / f"{key}.mp4"

    @property
    def can_render(self) -> bool:
        """False when only library videos can be shown (no manim here)."""
        return self._render is not None

    async def lookup(
        self, concept: str, plan: str = "", avoid: str = "", context: MatchContext | None = None
    ) -> str | None:
        """An existing clip's video key for this idea, or None (see
        animation_finder.py)."""
        return await self.finder.lookup(concept, plan, avoid, context)

    def why_for(self, concept: str, plan: str = "", avoid: str = "", context: MatchContext | None = None) -> str:
        """How the last lookup for this request was decided ('' if none ran)."""
        return self.finder.why_for(concept, plan, avoid, context)

    def remember_prepared(self, fp: str, key: str, problem: str = "") -> None:
        """This homework problem's prepared animation is ``key`` (kept in
        the saved clip's metadata too, so it survives a restart)."""
        self.prepared[fp] = key
        self.store.add_problem(key, problem, fp)

    def critic_text(self, key: str) -> str:
        """The saved critic verdict for a generated clip, as one Debug line
        ('' for library clips and clips that were not reviewed)."""
        clip = self.store.get(key)
        return critic_label(clip.critic, clip.revised) if clip is not None and clip.critic else ""

    def key_for(self, concept: str, plan: str = "", avoid: str = "") -> str:
        return cache_key(concept, plan, avoid, allow_latex=self.allow_latex)

    def has_video(self, key: str) -> bool:
        return self.video_path(key).is_file()

    @property
    def busy(self) -> bool:
        """A scene is being written or rendered (for any session)."""
        return self._lock.locked()

    async def make(
        self,
        concept: str,
        plan: str = "",
        avoid: str = "",
        *,
        background: bool = False,
        meta: dict | None = None,
        context: MatchContext | None = None,
    ) -> AnimationResult:
        """Draw (or fetch) the animation. ``background`` marks a prebuild
        that nobody is watching yet, which ``cancel`` may stop. ``meta``
        goes into the saved clip's record (source, problem, course, unit,
        session_id...)."""
        key = self.key_for(concept, plan, avoid)
        if self.has_video(key):
            self.store.record_use(key)
            clip = self.store.get(key)
            return AnimationResult(True, key, cached=True, saved=clip is not None,
                                   why="drawn before for this same request",
                                   critic=(clip.critic or None) if clip else None,
                                   revised=bool(clip and clip.revised))
        lib_key = await self.lookup(concept, plan, avoid, context)
        why = self.why_for(concept, plan, avoid, context)
        if lib_key:
            hit = self.finder.hit_id(concept, plan, avoid, context)
            if self.store.get(lib_key) is not None:
                self.store.record_use(lib_key)
                return AnimationResult(True, lib_key, cached=True, saved=True, why=why)
            return AnimationResult(True, lib_key, cached=True, library_id=hit, why=why)
        job = self._jobs.get(key)
        if job is None:
            reviewed = self.critic is not None and (background or self.critic_live)
            job = asyncio.create_task(self._make(key, concept, plan, avoid, dict(meta or {}), reviewed=reviewed))
            self._jobs[key] = job

            def _done(_t: asyncio.Task, key: str = key) -> None:
                self._jobs.pop(key, None)
                self._askers.pop(key, None)

            job.add_done_callback(_done)
        if not background:
            self._askers[key] = self._askers.get(key, 0) + 1
        # One asker leaving (session closed) must not cancel the job for others.
        try:
            return await asyncio.shield(job)
        finally:
            if not background and key in self._askers:
                self._askers[key] -= 1

    def cancel(self, key: str) -> bool:
        """Stop a background job nobody asked for (the problem changed).
        Returns True if it was cancelled."""
        job = self._jobs.get(key)
        if job is None or job.done() or self._askers.get(key, 0) > 0:
            return False
        job.cancel()
        return True

    async def _make(
        self, key: str, concept: str, plan: str, avoid: str, meta: dict | None = None, *, reviewed: bool = False
    ) -> AnimationResult:
        if self._render is None:
            return AnimationResult(False, key, error="not in the animation library, and manim is not installed to draw a new one")
        prompt = scene_prompt(concept, plan, avoid, allow_latex=self.allow_latex)
        ask = prompt
        error = ""
        async with self._lock:
            for attempt in range(self.attempts):
                try:
                    code = extract_code(await asyncio.wait_for(self._generate(ask), WRITE_TIMEOUT))
                except Exception as err:  # noqa: BLE001
                    log.exception("animation scene writing failed")
                    return AnimationResult(False, key, error=f"could not write the scene: {err}")
                problems = check_scene_code(code, allow_latex=self.allow_latex)
                if problems:
                    error = "Code check failed: " + "; ".join(problems)
                else:
                    started = time.monotonic()
                    try:
                        await self._render(code, self.video_path(key))
                    except RenderError as err:
                        error = str(err)
                    else:
                        seconds = time.monotonic() - started
                        await self._save(key, code, concept, plan, avoid, meta or {},
                                         attempts=attempt + 1, seconds=seconds)
                        break
                log.warning("animation attempt %d failed: %s", attempt + 1, error)
                ask = fix_prompt(prompt, code, error)
            else:
                return AnimationResult(False, key, error=error.splitlines()[-1] if error else "render failed")
        if not reviewed or self.critic is None:
            return AnimationResult(True, key)
        # Outside the lock: the critic is a model call, not a render, so
        # other sessions' renders don't wait for it.
        critique = await review(self.critic, self.video_path(key), concept, plan, avoid, code)
        revised = False
        if critique.needs_revision:
            log.info("[animations] critic found major issues for %r: %s", concept, "; ".join(critique.major))
            new_code = await self._revise(key, prompt, code, critique)
            if new_code:
                code, revised = new_code, True
        else:
            log.info("[animations] critic: %s for %r", critique.verdict, concept)
        await self._save(key, code, concept, plan, avoid, meta or {}, attempts=attempt + 1, seconds=seconds,
                         critic=critique, revised=revised)
        return AnimationResult(True, key, critic=critique.as_record(), revised=revised)

    async def _revise(self, key: str, prompt: str, code: str, critique: Critique) -> str:
        """The single revise-and-re-render pass. Returns the new code once
        its video has replaced the first one, or '' (first video kept)."""
        try:
            new_code = extract_code(await asyncio.wait_for(self._generate(revise_prompt(prompt, code, critique)),
                                                            WRITE_TIMEOUT))
        except asyncio.CancelledError:
            raise
        except Exception as err:  # noqa: BLE001
            log.warning("animation revision could not be written: %s", err)
            return ""
        problems = check_scene_code(new_code, allow_latex=self.allow_latex)
        if problems:
            log.warning("animation revision failed the code check: %s", "; ".join(problems))
            return ""
        final = self.video_path(key)
        draft = final.with_name(f"{key}.rev.mp4")
        async with self._lock:
            try:
                await self._render(new_code, draft)
            except RenderError as err:
                log.warning("animation revision did not render: %s", err)
                draft.unlink(missing_ok=True)
                return ""
            except asyncio.CancelledError:
                draft.unlink(missing_ok=True)
                raise
        try:
            draft.replace(final)
        except OSError as err:
            log.warning("could not keep the revised animation: %s", err)
            return ""
        return new_code

    async def _save(
        self, key: str, code: str, concept: str, plan: str, avoid: str, meta: dict, *, attempts: int, seconds: float,
        critic: Critique | None = None, revised: bool = False,
    ) -> None:
        """Keep the scene code and a metadata record next to the video, so
        it can be found and reused later (and debugged if it is bad)."""
        record = {
            "concept": concept,
            "plan": plan,
            "avoid": avoid,
            "model": self.model,
            "generator_version": GENERATOR_VERSION,
            "latex": self.allow_latex,
            "quality": self.quality,
            "attempts": attempts,
            "render_seconds": round(seconds, 2),
            "nearest_library": self._nearest_library(concept, plan),
            **({"critic": critic.as_record(), "revised": revised} if critic is not None else {}),
            **{k: v for k, v in meta.items() if v not in (None, "")},
        }
        try:
            await asyncio.to_thread(self.store.save, key, code, record)
        except Exception:  # noqa: BLE001
            log.exception("saving animation metadata failed")
        fp = str(meta.get("problem_fingerprint") or "")
        if fp:
            self.prepared[fp] = key

    def _nearest_library(self, concept: str, plan: str) -> str:
        """Closest hand-written library animation (word match only), as a
        rough topic label for the saved clip."""
        if self.library is None:
            return ""
        try:
            best = self.library.library.shortlist(f"{concept} {plan}", 1, rendered_only=False)
        except Exception:  # noqa: BLE001
            return ""
        return best[0][1].id if best else ""


def animations_off_reason(client: Any) -> str | None:
    """Why explainWithAnimation is off here, or None when it can run."""
    if not ANIMATIONS_ENABLED:
        return "turned off (ANIMATIONS=0)"
    if client is None:
        return "no GEMINI_API_KEY"
    if manim_command() is None and rendered_count() == 0 and not (REUSE_ENABLED and AnimationStore(ANIMATION_DIR).all()):
        return "manim not installed; see README"
    return None


def build_studio(client: Any) -> AnimationStudio | None:
    """The server's studio, or None when animations can't run here."""
    if not ANIMATIONS_ENABLED or client is None:
        return None
    library = load_matcher(client)
    store = AnimationStore(ANIMATION_DIR)
    saved = len(store.all())
    log.info("[animations] %d saved generated animations in %s", saved, ANIMATION_DIR)
    common = dict(
        library=library, store=store, saved_choose=gemini_library_chooser(client), model=DEFAULT_ANIMATION_MODEL,
        critic=gemini_critic(client) if CRITIC_ENABLED else None,
    )
    cmd = manim_command()
    if cmd is None:
        if library is None and not (REUSE_ENABLED and saved):
            log.info("[animations] manim not found; explainWithAnimation is off (see README)")
            return None
        log.info("[animations] manim not found; only library and saved animations can play")
        return AnimationStudio(gemini_scene_writer(client), None, **common)
    latex = latex_available()
    log.info("[animations] on: %s, LaTeX %s, critic %s", " ".join(cmd), "yes" if latex else "no (Text only)",
             (DEFAULT_CRITIC_MODEL + (" (live too)" if CRITIC_LIVE else " (prebuilds)")) if CRITIC_ENABLED else "off")
    return AnimationStudio(gemini_scene_writer(client), manim_renderer(cmd), allow_latex=latex, **common)


# ---------- Notes for the live tutor ----------


def started_message() -> str:
    return (
        "Getting it now: a ready-made one shows up in a few seconds, a new one "
        "takes about half a minute to a minute to draw. Do not wait "
        "in silence and do not say it is on the board yet: keep helping with a "
        "small hint or question meanwhile. You will get a note when it appears."
    )


def shown_text(concept: str) -> str:
    return (
        f"(The animation explaining '{concept}' is now playing on the board. In "
        "one or two short sentences tell the student to watch it, point out the "
        "key moment, then ask a question that connects it to their own step. "
        "Do not give the answer.)"
    )


def shown_note(concept: str) -> str:
    return (
        f"(Note, do not reply: the animation explaining '{concept}' is now "
        "playing on the board. Mention it when there is a natural pause.)"
    )


def tutorial_text(concept: str) -> str:
    """The student tapped the Tutorial button themselves."""
    return (
        f"(The student tapped the Tutorial button and the animation explaining "
        f"'{concept}' is now playing on the board. Do not offer it again. In one "
        "or two short sentences point out the key moment, then ask a question "
        "that connects it to their own step. Do not give the answer.)"
    )


def tutorial_note(concept: str) -> str:
    return (
        f"(Note, do not reply: the student tapped the Tutorial button and the "
        f"animation explaining '{concept}' is now playing on the board. Do not "
        "offer it again. Mention it when there is a natural pause.)"
    )


def back_note(concept: str) -> str:
    """The clip ended and the student tapped "Back to the problem"."""
    about = f" explaining '{concept}'" if concept else ""
    return (
        f"(Note, do not reply: the animation{about} has finished and the "
        "student tapped Back, so the board shows their problem again, as it "
        "was before the animation. Carry on from there; connect the "
        "animation to their next step when they speak.)"
    )


def failed_note(concept: str) -> str:
    return (
        f"(Note, do not reply: the animation explaining '{concept}' could not "
        "be drawn. Do not mention it again unless asked; explain the idea with "
        "showOnBoard instead.)"
    )
