"""The avatar service: a photo that talks, for the tutor's voice.

Runs on the GPU machine. The board sends the tutor's speech here and gets
back video frames with the speech attached (protocol.py); stream.py
decides what the lip-sync engine hears.

  GET /healthz         {"ok": true, "engine": ...}
  GET /faces           the faces that can be picked (files in faces/)
  WS  /stream          one live avatar

Run:  python -m avatar_service            (AVATAR_ENGINE=ditto|placeholder,
      AVATAR_PORT=8890, AVATAR_HOST=127.0.0.1, AVATAR_FACES=<dir>)

Photos of people stay in faces/ on this machine; nothing is uploaded.
One viewer at a time: a new connection takes over from the old one.
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from PIL import Image

from .engines import make_engine
from .protocol import FPS
from .stream import AvatarStream

log = logging.getLogger("avatar")

ENGINE_NAME = os.environ.get("AVATAR_ENGINE", "ditto")
FACES_DIR = Path(os.environ.get("AVATAR_FACES", Path(__file__).parent / "faces")).expanduser()
JPEG_QUALITY = int(os.environ.get("AVATAR_JPEG_QUALITY", "80"))
FACE_EXT = (".jpg", ".jpeg", ".png", ".webp")

app = FastAPI()
_engine = None
_engine_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="engine")
_current: asyncio.Event | None = None  # set to kick the connection that is live


def list_faces() -> list[str]:
    if not FACES_DIR.is_dir():
        return []
    return sorted(p.stem for p in FACES_DIR.iterdir() if p.suffix.lower() in FACE_EXT)


def face_path(face: str | None) -> Path | None:
    faces = list_faces()
    if not faces:
        return None
    pick = face if face in faces else faces[0]
    return next(p for p in FACES_DIR.iterdir() if p.stem == pick and p.suffix.lower() in FACE_EXT)


def to_jpeg(rgb) -> tuple[bytes, int, int]:
    img = Image.fromarray(rgb)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=JPEG_QUALITY)
    return out.getvalue(), img.width, img.height


def get_engine():
    global _engine
    if _engine is None:
        _engine = make_engine(ENGINE_NAME)
    return _engine


@app.on_event("startup")
async def preload() -> None:
    # Loading the model takes ~10 s; do it now, not on the first Start.
    if os.environ.get("AVATAR_PRELOAD", "1") != "0":
        asyncio.get_running_loop().run_in_executor(_engine_pool, get_engine)


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True, "engine": ENGINE_NAME, "loaded": _engine is not None}


@app.get("/faces")
def faces() -> dict:
    return {"faces": list_faces()}


@app.websocket("/stream")
async def stream_ws(ws: WebSocket) -> None:
    global _current
    await ws.accept()
    loop = asyncio.get_running_loop()
    if _current is not None:
        _current.set()
    kicked = _current = asyncio.Event()

    out: asyncio.Queue[bytes | None] = asyncio.Queue()
    size: dict = {}

    def on_frame(rgb) -> None:  # engine thread
        jpeg, w, h = to_jpeg(rgb)
        size.setdefault("wh", (w, h))
        loop.call_soon_threadsafe(stream.frame, jpeg)

    stream = AvatarStream(feed=lambda a: None, send=out.put_nowait, now=time.monotonic)
    engine = None
    opened = False

    async def pump() -> None:
        while True:
            # The engine call can block (GPU, full queues): keep it off the loop.
            fed: list = []
            stream._feed = fed.append
            if stream.step():
                await loop.run_in_executor(_engine_pool, engine.feed, fed[0])
            else:
                await asyncio.sleep(0.02)

    async def sender() -> None:
        told = False
        while True:
            msg = await out.get()
            if msg is None:
                return
            if not told and "wh" in size:
                told = True
                w, h = size["wh"]
                await ws.send_text(json.dumps({"type": "ready", "fps": FPS, "width": w, "height": h}))
            await ws.send_bytes(msg)

    tasks: list[asyncio.Task] = []
    try:
        hello = json.loads(await ws.receive_text())
        path = face_path(hello.get("face"))
        if path is None:
            await ws.send_text(json.dumps({"type": "error", "message": "No faces on the avatar machine yet."}))
            return
        engine = await loop.run_in_executor(_engine_pool, get_engine)
        await loop.run_in_executor(_engine_pool, engine.open, path, on_frame)
        opened = True
        log.info("stream open, face %s", path.stem)
        tasks = [asyncio.create_task(pump()), asyncio.create_task(sender()), asyncio.create_task(kicked.wait())]

        async def receiver() -> None:
            while True:
                msg = json.loads(await ws.receive_text())
                kind = msg.get("type")
                if kind == "audio":
                    stream.audio(base64.b64decode(msg["data"]))
                elif kind == "end":
                    stream.end_turn()
                elif kind == "interrupt":
                    stream.interrupt(msg.get("gen"))

        tasks.append(asyncio.create_task(receiver()))
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            exc = t.exception()
            if exc and not isinstance(exc, WebSocketDisconnect):
                log.error("stream failed: %r", exc)
                try:
                    await ws.send_text(json.dumps({"type": "error", "message": str(exc)}))
                except Exception:  # noqa: BLE001
                    pass
    except WebSocketDisconnect:
        pass
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if opened:
            await loop.run_in_executor(_engine_pool, engine.close)
        if _current is kicked:
            _current = None
        try:
            await ws.close()
        except Exception:  # noqa: BLE001
            pass
        log.info("stream closed (%d stale frames dropped)", stream.dropped)
