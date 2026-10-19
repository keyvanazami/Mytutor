"""Per-build run log for the lesson pipeline.

Records what happened during one ``build_lesson`` call: stage timings,
retries, critic scores and revisions. The record is returned on the
lesson (``run_log`` field) and, when ``LESSON_RUN_LOG_DIR`` is set,
written as ``<dir>/<run_id>.json`` so quality can be compared across
builds without re-running them.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator, Callable


# The run log of the build in progress. Set by ``build_lesson``; asyncio
# tasks copy the context, so parallel visual/quiz calls inherit it and
# the agent's retry hook can log without threading a parameter through.
current_run_log: ContextVar["RunLog | None"] = ContextVar("current_run_log", default=None)


class RunLog:
    def __init__(
        self,
        topic: str,
        *,
        run_id: str | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.run_id = run_id or uuid.uuid4().hex[:12]
        self.topic = topic
        self.started_at = datetime.now(timezone.utc).isoformat()
        self._clock = clock
        self._t0 = clock()
        self.events: list[dict[str, Any]] = []
        self.status = "running"
        self.error: str | None = None

    def _elapsed(self) -> float:
        return round(self._clock() - self._t0, 3)

    def event(self, kind: str, **data: Any) -> dict[str, Any]:
        entry = {"t": self._elapsed(), "kind": kind, **data}
        self.events.append(entry)
        return entry

    def retry_hook(self, stage: str) -> Callable[[int, BaseException, float], None]:
        """An ``on_retry`` callback for ``retry_async`` that logs here."""

        def hook(attempt: int, err: BaseException, delay: float) -> None:
            self.event("retry", stage=stage, attempt=attempt, error=str(err)[:300], delay=round(delay, 3))

        return hook

    @asynccontextmanager
    async def stage(self, name: str) -> AsyncIterator[None]:
        """Time a pipeline stage; records ``stage_error`` if it raises."""
        start = self._clock()
        try:
            yield
        except BaseException as err:
            self.event("stage_error", stage=name, error=str(err)[:300],
                       duration=round(self._clock() - start, 3))
            raise
        self.event("stage", stage=name, duration=round(self._clock() - start, 3))

    def finish(self, *, error: BaseException | None = None) -> None:
        self.status = "error" if error is not None else "ok"
        self.error = str(error)[:500] if error is not None else None
        self.event("finish", status=self.status)

    def retries(self) -> int:
        return sum(1 for e in self.events if e["kind"] == "retry")

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "topic": self.topic,
            "started_at": self.started_at,
            "status": self.status,
            "error": self.error,
            "duration": self._elapsed(),
            "retries": self.retries(),
            "events": list(self.events),
        }

    async def write(self, directory: str | os.PathLike[str] | None = None) -> Path | None:
        """Write the log as JSON. No-op unless a directory is configured."""
        directory = directory or os.environ.get("LESSON_RUN_LOG_DIR")
        if not directory:
            return None
        path = Path(directory) / f"{self.run_id}.json"
        payload = json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

        def _write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(payload, encoding="utf-8")

        await asyncio.to_thread(_write)
        return path
