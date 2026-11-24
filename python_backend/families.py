"""One data folder per signed-in family, for a hosted server (docs/gcp.md).

Sign-in comes either from a proxy header (``FAMILY_HEADER``, e.g. IAP) or
from the app's own "Sign in with Google" (``GOOGLE_CLIENT_ID``,
google_signin.py). At home both are unset and nothing here changes anything: the
server has one household, kept in PROGRESS_DIR, LEARNERS_DIR,
SESSION_CAPTURE_DIR and FEEDBACK_DIR as before.

On GCP, Identity-Aware Proxy signs people in with Google and hands the
server their address in ``X-Goog-Authenticated-User-Email``
(``accounts.google.com:ann@example.com``). With ``FAMILY_HEADER`` set to
that header name, the server serves only the addresses listed in
``FAMILIES_FILE`` and keeps each family's learners, parent reports, Debug
captures and feedback under ``FAMILIES_DIR/<family id>/``::

    {"families": [
      {"id": "azami", "name": "Azami", "emails": ["ann@example.com", "bob@example.com"],
       "daily_minutes": 90}
    ]}

Two addresses in one family share its learners. ``daily_minutes`` is
optional (DAILY_SESSION_MINUTES otherwise). The file is re-read when it
changes, so adding a family needs no restart. An address not in the file
gets 403, and so does every request when the file is missing: a broken
setup shuts the app rather than opening it.

Usage: each family's live minutes per day are kept in ``usage.json`` in its
folder, counted in USAGE_TIMEZONE days.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping
from zoneinfo import ZoneInfo

from . import google_signin
from .feedback_store import feedback_dir
from .learners import LearnerStore
from .progress_store import ProgressStore
from .session_capture import capture_dir
from .settings import env_num, env_str

log = logging.getLogger(__name__)

FAMILY_HEADER = env_str("FAMILY_HEADER", "")
FAMILIES_FILE = env_str("FAMILIES_FILE", "")
FAMILIES_DIR = env_str("FAMILIES_DIR", "data/families")
DAILY_SESSION_MINUTES = env_num("DAILY_SESSION_MINUTES", 0)
SESSION_MAX_MINUTES = env_num("SESSION_MAX_MINUTES", 0)
MAX_LIVE_SESSIONS = int(env_num("MAX_LIVE_SESSIONS", 0))
USAGE_TIMEZONE = env_str("USAGE_TIMEZONE", "America/Los_Angeles")

VALID_FAMILY_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
# IAP prefixes the address with the identity provider.
_PREFIX = re.compile(r"^[a-z0-9.\-]+:")


class NotAllowed(Exception):
    """The request has no signed-in address, or one no family lists."""


@dataclass
class Family:
    id: str
    name: str
    progress: ProgressStore
    learners: LearnerStore
    capture_dir: Path
    feedback_dir: Path
    root: Path | None = None  # None = the home household's usual folders
    daily_minutes: float = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    # ---- live minutes per day ----

    def _usage_path(self) -> Path | None:
        return self.root / "usage.json" if self.root is not None else None

    def _read_usage(self) -> dict[str, float]:
        path = self._usage_path()
        if path is None:
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {k: float(v) for k, v in data.items() if isinstance(v, (int, float))}

    def minutes_used(self, day: str | None = None) -> float:
        return self._read_usage().get(day or today(), 0.0) / 60

    def minutes_left(self) -> float | None:
        """None = no daily cap."""
        if self.daily_minutes <= 0:
            return None
        return max(0.0, self.daily_minutes - self.minutes_used())

    def add_usage(self, seconds: float, day: str | None = None) -> None:
        path = self._usage_path()
        if path is None or seconds <= 0:
            return
        with self._lock:
            usage = self._read_usage()
            key = day or today()
            usage[key] = usage.get(key, 0.0) + seconds
            # Keep about two months.
            for old in sorted(usage)[:-62]:
                usage.pop(old, None)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(usage, indent=2), encoding="utf-8")
            tmp.replace(path)


def today() -> str:
    try:
        tz = ZoneInfo(USAGE_TIMEZONE)
    except Exception:  # noqa: BLE001 - unknown zone name: count in UTC
        tz = None
    return datetime.now(tz).strftime("%Y-%m-%d")


def hosted() -> bool:
    return bool(FAMILY_HEADER) or google_signin.enabled()


def signed_in_email(headers: Mapping[str, str], cookies: Mapping[str, str] | None = None) -> str:
    """From the proxy's header (FAMILY_HEADER), or else the app's own
    sign-in cookie (google_signin.py)."""
    if FAMILY_HEADER:
        raw = (headers.get(FAMILY_HEADER) or headers.get(FAMILY_HEADER.lower()) or "").strip()
        return _PREFIX.sub("", raw, count=1).strip().lower()
    return google_signin.email_from_cookie((cookies or {}).get(google_signin.COOKIE))


class Families:
    """The family a request belongs to. ``home`` builds the one household
    used when FAMILY_HEADER is unset (server.py passes its own stores so
    tests can swap them)."""

    def __init__(self, families_file: str = "", families_dir: str = "") -> None:
        self.file = Path(families_file or FAMILIES_FILE) if (families_file or FAMILIES_FILE) else None
        self.dir = Path(families_dir or FAMILIES_DIR)
        self._mtime: float | None = None
        self._by_email: dict[str, dict[str, Any]] = {}
        self._cache: dict[str, Family] = {}
        self._lock = threading.Lock()
        self._checked = 0.0

    def _load(self) -> None:
        """Re-read FAMILIES_FILE when it changed (checked at most every 5 s,
        since on a mounted bucket each stat is a network call)."""
        now = time.monotonic()
        if self._mtime is not None and now - self._checked < 5:
            return
        self._checked = now
        if self.file is None:
            self._by_email, self._mtime = {}, 0.0
            return
        try:
            mtime = self.file.stat().st_mtime
        except OSError:
            if self._by_email:
                log.warning("[families] %s is gone: nobody can sign in", self.file)
            self._by_email, self._mtime = {}, 0.0
            return
        if mtime == self._mtime:
            return
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            log.error("[families] could not read %s: %s (keeping the last good list)", self.file, err)
            self._mtime = mtime
            return
        by_email: dict[str, dict[str, Any]] = {}
        for fam in data.get("families") or []:
            fid = str(fam.get("id") or "").strip().lower()
            if not VALID_FAMILY_ID.match(fid):
                log.error("[families] skipping family with bad id %r", fam.get("id"))
                continue
            for email in fam.get("emails") or []:
                by_email[str(email).strip().lower()] = {**fam, "id": fid}
        self._by_email, self._mtime = by_email, mtime
        log.info("[families] %d families, %d addresses", len({f["id"] for f in by_email.values()}), len(by_email))

    def for_email(self, email: str) -> Family:
        with self._lock:
            self._load()
            entry = self._by_email.get(email)
            if not email or entry is None:
                raise NotAllowed(email)
            fid = entry["id"]
            fam = self._cache.get(fid)
            if fam is None:
                root = self.dir / fid
                fam = Family(
                    id=fid,
                    name=str(entry.get("name") or fid),
                    progress=ProgressStore(root / "progress-reports"),
                    learners=LearnerStore(root / "learners"),
                    capture_dir=root / "captures",
                    feedback_dir=root / "feedback",
                    root=root,
                )
                self._cache[fid] = fam
                try:
                    fam.learners.ensure_default(fam.progress.student_name())
                except Exception:  # noqa: BLE001
                    log.exception("[families] could not set up learners for %s", fid)
            # The file may change the cap or the name without a restart.
            fam.name = str(entry.get("name") or fid)
            try:
                fam.daily_minutes = float(entry.get("daily_minutes", DAILY_SESSION_MINUTES))
            except (TypeError, ValueError):
                fam.daily_minutes = DAILY_SESSION_MINUTES
            return fam

    def for_headers(self, headers: Mapping[str, str], cookies: Mapping[str, str] | None = None) -> Family:
        return self.for_email(signed_in_email(headers, cookies))


def home_family(progress: ProgressStore, learners: LearnerStore) -> Family:
    return Family(
        id="home",
        name="home",
        progress=progress,
        learners=learners,
        capture_dir=capture_dir(),
        feedback_dir=feedback_dir(),
        daily_minutes=DAILY_SESSION_MINUTES,
    )
