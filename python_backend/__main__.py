"""Entry point so `python -m python_backend` starts the FastAPI server.

Reads PORT (default 3000) and GEMINI_API_KEY from the project's `.env`
via python-dotenv. The CLI dispatcher (`start.mjs`) sets these via the
parent process env, but loading dotenv here makes `python -m
python_backend` work standalone too.
"""
from __future__ import annotations

import os

from dotenv import load_dotenv
import uvicorn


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
        reload=False,
    )


if __name__ == "__main__":
    main()
