"""Entry point so `python -m python_backend` starts the FastAPI server.

Reads PORT (default 3000) and GEMINI_API_KEY from the project's `.env`
via python-dotenv. The CLI dispatcher (`start.mjs`) sets these via the
parent process env, but loading dotenv here makes `python -m
python_backend` work standalone too.
"""
from __future__ import annotations

import copy
import os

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


def main() -> None:
    # Load .env from the project root (one level up from this file).
    load_dotenv()
    port = int(os.environ.get("PORT", "3000"))
    # Reload off — we want a deterministic baseline for the JS-vs-Python
    # performance comparison.
    uvicorn.run(
        "python_backend.server:app",
        host="0.0.0.0",
        port=port,
        log_level="info",
        log_config=_build_log_config(),
        reload=False,
    )


if __name__ == "__main__":
    main()
