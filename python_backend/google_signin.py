""""Sign in with Google" inside the app, for a hosted server (docs/gcp.md).

Set GOOGLE_CLIENT_ID to a Web OAuth client's id and the app keeps people
out until they sign in on /signin.html. The page gets a Google ID token
(Google Identity Services), the server checks it with Google's tokeninfo
endpoint and that the address is in FAMILIES_FILE, then sets a signed
cookie that every later request and the tutor socket carry. families.py
turns the cookie back into an address.

SESSION_SECRET signs the cookie; keep it the same across restarts (on
GCP it is a Secret Manager secret) or everyone signs in again.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import secrets
import time

import httpx

from .settings import env_num, env_str

log = logging.getLogger(__name__)

GOOGLE_CLIENT_ID = env_str("GOOGLE_CLIENT_ID", "")
SESSION_SECRET = env_str("SESSION_SECRET", "")
SESSION_DAYS = env_num("SESSION_DAYS", 30)
COOKIE = "mytutor_session"
TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
ISSUERS = ("accounts.google.com", "https://accounts.google.com")

_secret = SESSION_SECRET.encode() or secrets.token_bytes(32)
if GOOGLE_CLIENT_ID and not SESSION_SECRET:
    log.warning("[signin] SESSION_SECRET is not set: everyone signs in again after a restart")


class BadToken(Exception):
    pass


def enabled() -> bool:
    return bool(GOOGLE_CLIENT_ID)


def _sign(payload: bytes) -> str:
    return hmac.new(_secret, payload, hashlib.sha256).hexdigest()


def make_cookie(email: str, now: float | None = None) -> str:
    expires = int((now or time.time()) + SESSION_DAYS * 86400)
    payload = f"{email.strip().lower()}|{expires}".encode()
    return base64.urlsafe_b64encode(payload).decode().rstrip("=") + "." + _sign(payload)


def email_from_cookie(value: str | None, now: float | None = None) -> str:
    """The address a valid, unexpired cookie names, else ""."""
    try:
        body, sig = (value or "").rsplit(".", 1)
        payload = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
    except (ValueError, TypeError):
        return ""
    if not hmac.compare_digest(_sign(payload), sig):
        return ""
    try:
        email, expires = payload.decode().rsplit("|", 1)
        if int(expires) < (now or time.time()):
            return ""
    except ValueError:
        return ""
    return email


async def verify_id_token(token: str, http: httpx.AsyncClient | None = None) -> str:
    """The verified address in a Google ID token meant for our client."""
    if not token:
        raise BadToken("no token")
    own = http is None
    http = http or httpx.AsyncClient(timeout=10)
    try:
        r = await http.get(TOKENINFO_URL, params={"id_token": token})
    finally:
        if own:
            await http.aclose()
    if r.status_code != 200:
        raise BadToken(f"tokeninfo {r.status_code}")
    info = r.json()
    if info.get("aud") != GOOGLE_CLIENT_ID:
        raise BadToken("token is for another app")
    if info.get("iss") not in ISSUERS:
        raise BadToken("token not from Google")
    if str(info.get("email_verified")).lower() != "true":
        raise BadToken("email not verified")
    if int(info.get("exp") or 0) < time.time():
        raise BadToken("token expired")
    email = str(info.get("email") or "").strip().lower()
    if not email:
        raise BadToken("no email")
    return email
