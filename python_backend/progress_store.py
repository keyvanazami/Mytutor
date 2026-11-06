"""Disk storage for parent progress reports and the parent-page settings.

Layout (under ``PROGRESS_DIR``, default ``./progress-reports``)::

    settings.json          {"enabled", "student", "pin": {"salt", "hash"}}
    reports/<id>.json      one report per tutor session (progress_report.py)

Reports are opt-in: nothing is written until a parent sets a PIN and
turns reports on from the parent page. The PIN is stored as a salted
PBKDF2 hash; a login hands out a short-lived bearer token kept in memory.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Any

VALID_ID = re.compile(r"^[0-9a-f]{12}$")
PIN_RE = re.compile(r"^\d{4,8}$")
TOKEN_TTL_SEC = 12 * 3600
PBKDF2_ROUNDS = 200_000

DEFAULT_SETTINGS = {"enabled": False, "student": "", "pin": None}


def _hash_pin(pin: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS).hex()


def summarize(report: dict[str, Any]) -> dict[str, Any]:
    """List-view fields: everything but the transcript and problem detail."""
    analysis = report.get("analysis") or {}
    return {
        "id": report.get("id"),
        "student": report.get("student") or "",
        "learner": report.get("learner") or "",
        "started_at": report.get("started_at"),
        "ended_at": report.get("ended_at"),
        "stats": report.get("stats") or {},
        "subject": analysis.get("subject") or "",
        "topics": analysis.get("topics") or [],
        "summary": analysis.get("summary") or "",
        "independence": analysis.get("independence"),
        "hint_totals": analysis.get("hint_totals") or {},
        "problems": len(analysis.get("problems") or []),
        "solved": sum(1 for p in analysis.get("problems") or [] if p.get("outcome") != "not_finished"),
        "analysis_error": report.get("analysis_error"),
    }


class ProgressStore:
    def __init__(self, root_dir: str | os.PathLike[str] | None = None) -> None:
        self.root = Path(root_dir or os.environ.get("PROGRESS_DIR") or "progress-reports")
        self._tokens: dict[str, float] = {}

    # ---------- settings + PIN ----------

    def _settings_path(self) -> Path:
        return self.root / "settings.json"

    def _read_settings(self) -> dict[str, Any]:
        try:
            data = json.loads(self._settings_path().read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return dict(DEFAULT_SETTINGS)
        return {**DEFAULT_SETTINGS, **data}

    def _write_settings(self, data: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self._settings_path().with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self._settings_path())

    def public_settings(self) -> dict[str, Any]:
        s = self._read_settings()
        return {"enabled": bool(s["enabled"]), "student": s["student"], "pin_set": bool(s["pin"])}

    def reports_enabled(self) -> bool:
        s = self._read_settings()
        return bool(s["enabled"] and s["pin"])

    def student_name(self) -> str:
        return self._read_settings()["student"]

    def set_pin(self, pin: str) -> None:
        if not PIN_RE.match(pin or ""):
            raise ValueError("PIN must be 4 to 8 digits.")
        s = self._read_settings()
        salt = secrets.token_hex(16)
        s["pin"] = {"salt": salt, "hash": _hash_pin(pin, salt)}
        self._write_settings(s)
        self._tokens.clear()

    def check_pin(self, pin: str) -> bool:
        stored = self._read_settings()["pin"]
        if not stored or not isinstance(pin, str):
            return False
        return hmac.compare_digest(_hash_pin(pin, stored["salt"]), stored["hash"])

    def update_settings(self, *, enabled: bool | None = None, student: str | None = None) -> dict[str, Any]:
        s = self._read_settings()
        if enabled is not None:
            s["enabled"] = bool(enabled)
        if student is not None:
            s["student"] = student.strip()[:60]
        self._write_settings(s)
        return self.public_settings()

    # ---------- tokens ----------

    def issue_token(self) -> str:
        now = time.time()
        self._tokens = {t: exp for t, exp in self._tokens.items() if exp > now}
        token = secrets.token_urlsafe(24)
        self._tokens[token] = now + TOKEN_TTL_SEC
        return token

    def token_valid(self, token: str | None) -> bool:
        exp = self._tokens.get(token or "")
        return exp is not None and exp > time.time()

    # ---------- reports ----------

    def _report_path(self, report_id: str) -> Path:
        return self.root / "reports" / f"{report_id}.json"

    async def save(self, report: dict[str, Any]) -> Path:
        path = self._report_path(report["id"])
        payload = json.dumps(report, indent=2, ensure_ascii=False)

        def _write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(payload, encoding="utf-8")

        await asyncio.to_thread(_write)
        return path

    async def load(self, report_id: str) -> dict[str, Any] | None:
        if not VALID_ID.match(report_id or ""):
            return None
        path = self._report_path(report_id)

        def _read() -> dict[str, Any] | None:
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (FileNotFoundError, json.JSONDecodeError):
                return None

        return await asyncio.to_thread(_read)

    async def list(self) -> list[dict[str, Any]]:
        folder = self.root / "reports"

        def _read_all() -> list[dict[str, Any]]:
            out = []
            for path in folder.glob("*.json"):
                try:
                    out.append(summarize(json.loads(path.read_text(encoding="utf-8"))))
                except (OSError, json.JSONDecodeError):
                    continue
            return sorted(out, key=lambda r: r.get("started_at") or "", reverse=True)

        return await asyncio.to_thread(_read_all)

    async def delete(self, report_id: str) -> bool:
        if not VALID_ID.match(report_id or ""):
            return False
        path = self._report_path(report_id)
        try:
            await asyncio.to_thread(path.unlink)
        except FileNotFoundError:
            return False
        return True
