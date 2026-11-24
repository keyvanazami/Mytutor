"""Every environment setting the back end reads, in one table.

Set them in .env (python-dotenv loads it at start-up) or the shell. Each
module still reads its own settings at import time, through the helpers
below, so tests can keep patching module-level names such as
``tutor_session.REPLY_WAIT``. tests/python/test_settings.py fails when a
module reads a variable that is missing from SETTINGS, so this table
stays complete.

    python -m python_backend.settings     # print the effective values
"""
from __future__ import annotations

import os
from typing import NamedTuple


def env_str(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def env_flag(name: str, default: bool = True) -> bool:
    """On unless set to 0 / off / false / no (or the other way round
    when ``default`` is False and the variable is unset)."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in ("0", "off", "false", "no")


def env_num(name: str, default: float) -> float:
    """A number; a value that doesn't parse falls back to ``default``."""
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


class Setting(NamedTuple):
    name: str
    default: str
    meaning: str
    module: str
    secret: bool = False


SETTINGS: tuple[Setting, ...] = (
    # Server
    Setting("PORT", "3000", "HTTP(S) port", "__main__, server"),
    Setting("SSL_CERTFILE", "", "HTTPS certificate (scripts/make-cert.sh); both SSL_* set = HTTPS", "__main__"),
    Setting("SSL_KEYFILE", "", "HTTPS private key", "__main__"),
    Setting("LOG_LEVEL", "INFO", "Python log level", "__main__"),
    Setting("GEMINI_API_KEY", "", "Gemini key; needed for Gemini Live, the page reader and animations", "server", True),
    Setting("OPENAI_API_KEY", "", "OpenAI key; only for the OpenAI Realtime voice model", "server", True),
    # Gemini Live (the talking tutor)
    Setting("GEMINI_LIVE_MODEL", "gemini-3.8-live", "Live model the tutor talks through", "agent"),
    Setting("GEMINI_LIVE_MEDIA_RESOLUTION", "high", "How closely Live looks at photos: low, medium, high, default", "agent"),
    Setting("GEMINI_VAD_START_SENSITIVITY", "low", "How easily noise counts as the student starting to talk: low, high, default", "agent"),
    Setting("GEMINI_VAD_PREFIX_MS", "200", "Speech needed before a turn starts, ms (0 = SDK default)", "agent"),
    Setting("GEMINI_LIVE_VOICE", "", "Default Gemini voice when the board picks none", "voices"),
    Setting("GEMINI_RETRY_ATTEMPTS", "4", "Tries for one-off Gemini calls on 429/5xx", "retry"),
    # OpenAI Realtime
    Setting("OPENAI_REALTIME_MODEL", "gpt-realtime", "OpenAI Realtime model", "openai_realtime"),
    Setting("OPENAI_REALTIME_URL", "wss://api.openai.com/v1/realtime", "OpenAI Realtime endpoint", "openai_realtime"),
    Setting("OPENAI_REALTIME_VOICE", "marin", "Default OpenAI voice", "openai_realtime, voices"),
    Setting("OPENAI_TRANSCRIBE_MODEL", "gpt-4o-mini-transcribe", "Transcribes the student's speech on OpenAI", "openai_realtime"),
    Setting("OPENAI_VAD_THRESHOLD", "0.6", "OpenAI server VAD threshold (higher ignores more noise)", "openai_realtime"),
    Setting("OPENAI_NOISE_REDUCTION", "near_field", "OpenAI input noise reduction: near_field, far_field, off", "openai_realtime"),
    # Page reader
    Setting("PAPER_READ", "1", "Read each page photo with a full vision model (0 = off)", "paper_reader"),
    Setting("GEMINI_PAPER_MODEL", "gemini-flash-latest", "Model that reads the page", "paper_reader"),
    Setting("GEMINI_PAPER_THINKING", "minimal", "Thinking level asked of the page reader", "paper_reader"),
    Setting("PAPER_READ_TIMEOUT", "8", "Seconds before a page reading is given up", "paper_reader"),
    Setting("PAPER_READ_LATE_LIMIT", "15", "Seconds a late reading is still delivered to the tutor", "paper_reader"),
    Setting("PAPER_READ_KEEP_AFTER", "1.5", "A reading this many seconds along is finished, not cancelled, when a newer photo comes", "paper_reader"),
    # Session
    Setting("REPLY_WAIT", "5", "Seconds of tutor silence after the student stops before it is asked to answer (0 = off)", "tutor_session"),
    Setting("REPLY_WATCH_LIMIT", "20", "Seconds after the student stops that their words are still looked for", "tutor_session"),
    # Animations
    Setting("ANIMATIONS", "1", "Offer explainWithAnimation when manim or videos are available (0 = off)", "animations"),
    Setting("GEMINI_ANIMATION_MODEL", "gemini-flash-latest", "Model that writes Manim scenes", "animations"),
    Setting("ANIMATION_QUALITY", "m", "Render quality: l, m, h", "animations"),
    Setting("ANIMATION_RENDER_TIMEOUT", "120", "Seconds a Manim render may take", "animations"),
    Setting("ANIMATIONS_PER_SESSION", "4", "Animations the tutor may ask for per session", "animations"),
    Setting("ANIMATION_DIR", "data/animations", "Where generated animations are kept", "animations"),
    Setting("MANIM_CMD", "", "Manim command line, if not found on PATH", "animations"),
    Setting("AVATAR_URL", "", "Live photo avatar service, e.g. ws://127.0.0.1:8890/stream (empty = drawn characters only)", "avatar_proxy"),
    Setting("ANIMATION_CRITIC", "1", "A critic model watches each new animation; a major issue gets one revise-and-re-render (0 = off)", "animation_critic"),
    Setting("ANIMATION_CRITIC_LIVE", "0", "Also review live explainWithAnimation requests, not just prebuilds (adds wait for the student)", "animation_critic"),
    Setting("GEMINI_CRITIC_MODEL", "gemini-flash-latest", "Model that reviews rendered animations", "animation_critic"),
    Setting("ANIMATION_CRITIC_TIMEOUT", "60", "Seconds the critic may take before the clip passes unreviewed", "animation_critic"),
    Setting("ANIMATION_REUSE", "1", "Reuse saved generated animations (0 = always render)", "animation_store"),
    Setting("ANIMATION_LIBRARY", "1", "Look up the prebuilt animation library first (0 = off)", "animation_library"),
    Setting("ANIMATION_LIBRARY_DIR", "animation_library", "Where the library's index and videos are", "animation_library"),
    Setting("GEMINI_LIBRARY_MODEL", "gemini-flash-latest", "Model that picks a library animation", "animation_library"),
    Setting("ANIMATION_PREBUILD", "1", "Draw the current problem's animation ahead of time (0 = off)", "animation_prebuild"),
    Setting("ANIMATION_PREBUILDS_PER_SESSION", "3", "Prebuilt animations per session", "animation_prebuild"),
    Setting("PROBLEM_CHECKS_PER_SESSION", "30", "Times per session the page is checked for a new problem", "animation_prebuild"),
    Setting("PROBLEM_CHECK_GAP", "20", "Minimum seconds between those checks", "animation_prebuild"),
    Setting("GEMINI_PROBLEM_MODEL", "gemini-flash-latest", "Model that names the problem on the page", "animation_prebuild"),
    # Storage and reports
    Setting("GEMINI_REPORT_MODEL", "gemini-flash-latest", "Model that writes the parent progress report", "progress_report"),
    Setting("GEMINI_LESSON_MODEL", "", "Older name for GEMINI_REPORT_MODEL, still read so old .env files work", "progress_report"),
    Setting("PROGRESS_DIR", "progress-reports", "Parent reports and PIN settings", "progress_store"),
    Setting("SESSION_CAPTURE_DIR", "data/captures", "Debug session captures", "session_capture"),
    Setting("FEEDBACK_DIR", "data/feedback", "Feedback from the board's pencil button", "feedback_store"),
    Setting("LEARNERS_DIR", "data/learners", "Learner profiles and practice history", "learners"),
    # Hosted server (families.py, docs/gcp.md); all unset at home
    Setting("FAMILY_HEADER", "", "Header naming the signed-in user (GCP IAP: X-Goog-Authenticated-User-Email); set = one data folder per family", "families"),
    Setting("GOOGLE_CLIENT_ID", "", "Web OAuth client id; set = the app's own Sign in with Google page guards it (google_signin.py)", "google_signin"),
    Setting("SESSION_SECRET", "", "Signs the sign-in cookie; keep it fixed or everyone signs in again", "google_signin", True),
    Setting("SESSION_DAYS", "30", "Days a sign-in lasts", "google_signin"),
    Setting("FAMILIES_FILE", "", "JSON list of invited families and their Google addresses (needed with FAMILY_HEADER)", "families"),
    Setting("FAMILIES_DIR", "data/families", "Where each family's learners, reports, captures and feedback are kept", "families"),
    Setting("DAILY_SESSION_MINUTES", "0", "Live tutor minutes per family per day (0 = no cap; families.json can override)", "families"),
    Setting("SESSION_MAX_MINUTES", "0", "Longest single session, minutes; the tutor wraps up 2 minutes before (0 = no limit)", "families"),
    Setting("MAX_LIVE_SESSIONS", "0", "Live sessions open at once across the server (0 = no limit)", "families"),
    Setting("USAGE_TIMEZONE", "America/Los_Angeles", "Time zone whose midnight resets the daily minutes", "families"),
)


def effective() -> list[tuple[str, str, str]]:
    """(name, value now, meaning) for each setting; secrets show set/unset."""
    out = []
    for s in SETTINGS:
        raw = os.environ.get(s.name)
        if s.secret:
            value = "set" if raw else "not set"
        else:
            value = raw if raw is not None else f"{s.default} (default)"
        out.append((s.name, value, s.meaning))
    return out


if __name__ == "__main__":  # pragma: no cover
    from dotenv import load_dotenv

    load_dotenv()
    width = max(len(s.name) for s in SETTINGS)
    for name, value, meaning in effective():
        print(f"{name:<{width}}  {value:<28}  {meaning}")
