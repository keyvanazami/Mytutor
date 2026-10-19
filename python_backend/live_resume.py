"""Gemini Live session that survives connection resets.

A Gemini Live connection only lasts about ten minutes. Before it drops the
server sends ``goAway``, and throughout the session it sends
``sessionResumptionUpdate`` messages carrying a handle. Connecting again
with the latest handle continues the same conversation.

``ResumableLiveSession`` wears the same surface ``server.py`` uses on a
google-genai live session (``send_client_content``, ``send_realtime_input``,
``send_tool_response``, ``receive``), so the relay doesn't change. When the
connection ends it reconnects with the last handle, behind the browser's
back. If no handle arrived yet, it opens a fresh session and tells the model
the conversation was reset.
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import AsyncExitStack
from typing import Any, AsyncContextManager, AsyncIterator, Callable

log = logging.getLogger(__name__)

# Consecutive failed reconnects before giving up (the browser then sees
# live_close, as before).
MAX_RECONNECT_ATTEMPTS = 3
RECONNECT_BACKOFF_SEC = (0.5, 1.5, 3.0)

RESET_NOTE = (
    "(The connection was reset and you lost the earlier conversation. Tell the "
    "student in one short sentence that you lost track for a moment, then call "
    "lookAtPaper to see where they are.)"
)

# connect(handle) -> async context manager yielding a google-genai live session.
Connect = Callable[[str | None], AsyncContextManager[Any]]


def _field(msg: Any, *names: str) -> Any:
    """Read a field from a typed LiveServerMessage or a plain dict."""
    for name in names:
        if isinstance(msg, dict):
            if name in msg:
                return msg[name]
        else:
            value = getattr(msg, name, None)
            if value is not None:
                return value
    return None


class ResumableLiveSession:
    def __init__(self, connect: Connect) -> None:
        self._connect = connect
        self._stack: AsyncExitStack | None = None
        self._session: Any = None
        self._ready = asyncio.Event()
        self._closed = False
        self.handle: str | None = None
        self.reconnects = 0
        self._go_away = False
        # Reconnects since the last message from the model; caps a loop of
        # connections that open and close straight away.
        self._quiet_reconnects = 0

    # ---------- lifecycle ----------

    async def open(self) -> None:
        await self._open(self.handle)

    async def _open(self, handle: str | None) -> None:
        stack = AsyncExitStack()
        try:
            session = await stack.enter_async_context(self._connect(handle))
        except BaseException:
            await stack.aclose()
            raise
        self._stack = stack
        self._session = session
        self._go_away = False
        self._ready.set()

    async def _close_current(self) -> None:
        self._ready.clear()
        stack, self._stack, self._session = self._stack, None, None
        if stack is not None:
            try:
                await stack.aclose()
            except Exception:  # noqa: BLE001
                log.debug("closing old live connection failed", exc_info=True)

    async def aclose(self) -> None:
        self._closed = True
        await self._close_current()
        self._ready.set()  # release any sender waiting on a reconnect

    async def _reconnect(self) -> bool:
        await self._close_current()
        if self._quiet_reconnects >= MAX_RECONNECT_ATTEMPTS:
            log.warning("live session keeps closing with no traffic; giving up")
            return False
        self._quiet_reconnects += 1
        for attempt in range(MAX_RECONNECT_ATTEMPTS):
            if self._closed:
                return False
            handle = self.handle
            try:
                await self._open(handle)
            except Exception as err:  # noqa: BLE001
                log.warning("live reconnect attempt %d failed: %s", attempt + 1, err)
                # A stale handle is worth one retry without it.
                if handle is not None:
                    self.handle = None
                await asyncio.sleep(RECONNECT_BACKOFF_SEC[attempt])
                continue
            self.reconnects += 1
            log.info(
                "live session reconnected (%s, #%d)",
                "resumed" if handle else "fresh",
                self.reconnects,
            )
            if handle is None:
                try:
                    await self._session.send_client_content(
                        turns={"role": "user", "parts": [{"text": RESET_NOTE}]},
                        turn_complete=True,
                    )
                except Exception:  # noqa: BLE001
                    log.exception("could not send reset note")
            return True
        return False

    # ---------- send surface ----------

    async def _current(self) -> Any:
        await self._ready.wait()
        if self._closed or self._session is None:
            raise RuntimeError("live session is closed")
        return self._session

    async def send_client_content(self, **kwargs: Any) -> None:
        await (await self._current()).send_client_content(**kwargs)

    async def send_realtime_input(self, **kwargs: Any) -> None:
        session = await self._current()
        try:
            await session.send_realtime_input(**kwargs)
        except Exception:
            # Mic audio sent into a connection that is going away is
            # harmless to drop; the reconnect picks up the next chunk.
            if "audio" in kwargs or "audio_stream_end" in kwargs:
                log.debug("dropped audio during reconnect", exc_info=True)
                return
            raise

    async def send_tool_response(self, **kwargs: Any) -> None:
        await (await self._current()).send_tool_response(**kwargs)

    # ---------- receive ----------

    def _observe(self, msg: Any) -> bool:
        """Track resumption bookkeeping. True if the message is for the browser."""
        update = _field(msg, "session_resumption_update", "sessionResumptionUpdate")
        if update is not None:
            if _field(update, "resumable") and _field(update, "new_handle", "newHandle"):
                self.handle = _field(update, "new_handle", "newHandle")
            return False
        if _field(msg, "go_away", "goAway") is not None:
            self._go_away = True
            return False
        return True

    async def receive(self) -> AsyncIterator[Any]:
        """Same contract as the SDK: yields one model turn, then returns.

        Returning without yielding anything means the session is over. A
        dropped connection is reconnected here, so the caller only sees
        that when reconnecting fails.
        """
        while not self._closed:
            try:
                session = await self._current()
            except RuntimeError:
                return
            got_any = yielded = False
            try:
                async for msg in session.receive():
                    got_any = True
                    self._quiet_reconnects = 0
                    if self._observe(msg):
                        yielded = True
                        yield msg
            except Exception as err:  # noqa: BLE001
                log.info("live connection ended: %s", err)
                got_any = False
            if self._closed:
                return
            if self._go_away or not got_any:
                # The connection closed under us, or is about to (goAway):
                # move to a new one now, between turns.
                if not await self._reconnect():
                    return
            if yielded:
                return  # one turn done
            # Only bookkeeping messages, or we just reconnected: keep
            # listening so the caller doesn't mistake it for the end.


async def open_resumable(connect: Connect) -> ResumableLiveSession:
    session = ResumableLiveSession(connect)
    await session.open()
    return session
