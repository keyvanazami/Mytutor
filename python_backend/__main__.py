"""Entry point so `python -m python_backend` starts the FastAPI server.

Reads PORT (default 3000) and GEMINI_API_KEY from the project's `.env`
via python-dotenv. The CLI dispatcher (`start.mjs`) sets these via the
parent process env, but loading dotenv here makes `python -m
python_backend` work standalone too.
"""
from __future__ import annotations

import copy
import os
import socket

from dotenv import load_dotenv
import uvicorn
from uvicorn.config import LOGGING_CONFIG


def _build_log_config() -> dict:
    """Extend uvicorn's default logging config so our own `python_backend.*`
    loggers emit through uvicorn's formatter/handler.

    Out of the box uvicorn only configures its own loggers; records from
    `logging.getLogger("python_backend.*")` would otherwise only reach
    stderr via Python's last-resort handler (WARNING+ only, no formatting).
    Routing our package logger through uvicorn's `default` handler gives us
    consistent timestamps/formatting and INFO-level visibility.
    """
    config = copy.deepcopy(LOGGING_CONFIG)
    config["loggers"]["python_backend"] = {
        "handlers": ["default"],
        "level": os.environ.get("LOG_LEVEL", "INFO").upper(),
        "propagate": False,
    }
    return config


def _lan_ip() -> str | None:
    """This machine's address on the local network, for the startup hint."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # no packet is sent
            return s.getsockname()[0]
    except OSError:
        return None


def tls_files() -> tuple[str, str] | None:
    """(cert, key) from SSL_CERTFILE / SSL_KEYFILE, or None for plain HTTP.

    An iPad or phone only gets the microphone and camera over HTTPS, so
    any device other than this computer needs these set (see the README,
    "Use it from an iPad").
    """
    cert = os.environ.get("SSL_CERTFILE", "").strip()
    key = os.environ.get("SSL_KEYFILE", "").strip()
    if not cert and not key:
        return None
    if not (cert and key):
        raise SystemExit("[server] set both SSL_CERTFILE and SSL_KEYFILE, or neither.")
    for path in (cert, key):
        if not os.path.isfile(path):
            raise SystemExit(f"[server] TLS file not found: {path} (run scripts/make-cert.sh)")
    return cert, key


def main() -> None:
    # Load .env from the project root (one level up from this file).
    load_dotenv()
    port = int(os.environ.get("PORT", "3000"))
    tls = tls_files()
    ip = _lan_ip()
    if tls:
        print(f"[server] HTTPS on. iPad/phone: https://{ip or '<this-computer-ip>'}:{port}", flush=True)
    else:
        print(
            "[server] Plain HTTP: the mic and camera only work in a browser on this "
            "computer (http://localhost). For an iPad, set SSL_CERTFILE/SSL_KEYFILE.",
            flush=True,
        )
    # Reload off — we want a deterministic baseline for the JS-vs-Python
    # performance comparison.
    uvicorn.run(
        "python_backend.server:app",
        host="0.0.0.0",
        port=port,
        log_level="info",
        log_config=_build_log_config(),
        reload=False,
        ssl_certfile=tls[0] if tls else None,
        ssl_keyfile=tls[1] if tls else None,
    )


if __name__ == "__main__":
    main()
