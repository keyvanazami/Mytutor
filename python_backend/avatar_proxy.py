"""The optional live avatar: a photo that lip-syncs to the tutor's voice,
rendered by avatar_service/ on a GPU machine.

This backend only relays. The board asks GET /api/avatar whether there is
an avatar machine and which faces it has, then opens WS /avatar, which is
piped both ways to the service (avatar_service/protocol.py has the
messages). With AVATAR_URL unset, or the machine off, the board simply
keeps its drawn characters.

  AVATAR_URL  the service's stream, e.g. ws://127.0.0.1:8890/stream
              (scripts/avatar-run.sh tunnels it to that address)
"""
from __future__ import annotations

import asyncio
import logging
import os

import httpx
import websockets
from fastapi import WebSocket, WebSocketDisconnect

log = logging.getLogger(__name__)


def avatar_url() -> str:
    return os.environ.get("AVATAR_URL", "").strip()


def http_base(ws_url: str) -> str:
    """ws://host:8890/stream -> http://host:8890"""
    scheme, _, rest = ws_url.partition("://")
    host = rest.split("/", 1)[0]
    return f"{'https' if scheme == 'wss' else 'http'}://{host}"


async def avatar_status(url: str | None = None, timeout: float = 1.5) -> dict:
    """What the board needs to offer the live avatar (never raises)."""
    url = avatar_url() if url is None else url
    if not url:
        return {"available": False, "faces": []}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            res = await client.get(f"{http_base(url)}/faces")
            res.raise_for_status()
            faces = [str(f) for f in res.json().get("faces", [])]
    except Exception as exc:  # noqa: BLE001 - off or unreachable is normal
        log.info("avatar service not reachable: %r", exc)
        return {"available": False, "faces": []}
    return {"available": bool(faces), "faces": faces}


async def relay_avatar(client_ws: WebSocket, url: str | None = None) -> None:
    """Pipes the board's /avatar socket to the avatar service and back."""
    url = avatar_url() if url is None else url
    await client_ws.accept()
    if not url:
        await client_ws.close(code=1011, reason="no avatar service")
        return
    try:
        async with websockets.connect(url, max_size=None, open_timeout=5) as upstream:

            async def up() -> None:
                while True:
                    msg = await client_ws.receive()
                    if msg["type"] == "websocket.disconnect":
                        return
                    if msg.get("text") is not None:
                        await upstream.send(msg["text"])
                    elif msg.get("bytes") is not None:
                        await upstream.send(msg["bytes"])

            async def down() -> None:
                async for msg in upstream:
                    if isinstance(msg, bytes):
                        await client_ws.send_bytes(msg)
                    else:
                        await client_ws.send_text(msg)

            tasks = [asyncio.create_task(up()), asyncio.create_task(down())]
            _, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for t in pending:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
    except WebSocketDisconnect:
        pass
    except Exception as exc:  # noqa: BLE001
        log.info("avatar relay ended: %r", exc)
    finally:
        try:
            await client_ws.close()
        except Exception:  # noqa: BLE001
            pass
