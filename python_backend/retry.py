"""Retry with exponential backoff for transient Gemini / HTTP failures.

The lesson pipeline makes a dozen model calls per build (synthesis,
critic rounds, five visuals, quiz). A single 429 or 503 used to sink the
whole lesson; ``retry_async`` absorbs those while letting real errors
(bad request, auth, schema bugs) fail fast.

Kept SDK-free: errors are classified by duck-typed ``code`` /
``status_code`` attributes so tests can raise plain exceptions.
"""
from __future__ import annotations

import asyncio
import logging
import os
import random
from typing import Awaitable, Callable, TypeVar

import httpx

log = logging.getLogger(__name__)

T = TypeVar("T")

DEFAULT_ATTEMPTS = int(os.environ.get("GEMINI_RETRY_ATTEMPTS", "4"))
DEFAULT_BASE_DELAY = 0.5
DEFAULT_MAX_DELAY = 8.0

# 408 timeout, 429 rate limit, 5xx server side.
TRANSIENT_STATUS: frozenset[int] = frozenset({408, 429, 500, 502, 503, 504})

_TRANSIENT_MARKERS = (
    "resource_exhausted",
    "unavailable",
    "deadline_exceeded",
    "overloaded",
    "rate limit",
    "timed out",
    "timeout",
)


def _status_of(err: BaseException) -> int | None:
    for attr in ("code", "status_code"):
        val = getattr(err, attr, None)
        if isinstance(val, int):
            return val
    response = getattr(err, "response", None)
    val = getattr(response, "status_code", None)
    return val if isinstance(val, int) else None


def is_transient(err: BaseException) -> bool:
    """True when ``err`` looks like a failure worth retrying."""
    if isinstance(err, (asyncio.TimeoutError, TimeoutError, ConnectionError)):
        return True
    status = _status_of(err)
    if status is not None:
        return status in TRANSIENT_STATUS
    # httpx transport errors (ConnectError, ReadTimeout, …) carry no status.
    if isinstance(err, httpx.TransportError):
        return True
    msg = str(err).lower()
    return any(m in msg for m in _TRANSIENT_MARKERS)


def backoff_delay(
    attempt: int,
    *,
    base_delay: float = DEFAULT_BASE_DELAY,
    max_delay: float = DEFAULT_MAX_DELAY,
    jitter: float = 0.25,
    rand: Callable[[], float] = random.random,
) -> float:
    """Delay before retry number ``attempt`` (1-based), with ±jitter."""
    delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
    return max(0.0, delay * (1 + jitter * (2 * rand() - 1)))


OnRetry = Callable[[int, BaseException, float], None]


async def retry_async(
    fn: Callable[[], Awaitable[T]],
    *,
    attempts: int = DEFAULT_ATTEMPTS,
    base_delay: float = DEFAULT_BASE_DELAY,
    max_delay: float = DEFAULT_MAX_DELAY,
    retry_if: Callable[[BaseException], bool] = is_transient,
    on_retry: OnRetry | None = None,
    sleep: Callable[[float], Awaitable[None]] | None = None,
) -> T:
    """Await ``fn()``; on a retryable error back off and try again.

    Non-retryable errors and the final failure are re-raised unchanged.
    ``on_retry(attempt, err, delay)`` fires before each sleep.
    """
    if attempts < 1:
        raise ValueError("retry_async: attempts must be >= 1")
    attempt = 0
    while True:
        attempt += 1
        try:
            return await fn()
        except asyncio.CancelledError:
            raise
        except Exception as err:  # noqa: BLE001
            if attempt >= attempts or not retry_if(err):
                raise
            delay = backoff_delay(attempt, base_delay=base_delay, max_delay=max_delay)
            log.warning(
                "[retry] attempt %d/%d failed (%s); retrying in %.2fs",
                attempt, attempts, err, delay,
            )
            if on_retry is not None:
                on_retry(attempt, err, delay)
            await (sleep or asyncio.sleep)(delay)
