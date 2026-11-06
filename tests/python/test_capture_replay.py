"""Replays a real tutor session through the /ws relay and checks what
the live model was sent, step by step.

The fixture is a trimmed copy of the Debug capture from 2026-11-03
(data/captures/20261103T020941Z-2b0cbb.jsonl, the "stale page" session):
the student's words, the photos the board pushed, the tutor's words, tool
calls and interruptions, turn by turn. The live model and the page reader
are fakes: the model "says" what the tutor said that night and each
reading is "page <photo id>", so the trace shows exactly which photo's
reading reached the tutor and how (quiet note, request to answer, tool
answer). The trace is compared with a saved one, so a change to how the
session reacts to talking, photos and readings shows up here.

Run with REPLAY_UPDATE=1 to rewrite the saved traces after an intended
behaviour change (and read the diff).
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import queue
import re
import tempfile
import threading
import time
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

from python_backend.paper_reader import pending_note
from python_backend.learners import LearnerStore
from python_backend.progress_store import ProgressStore
from python_backend.tutor_mode import SERVER_TOOL_NAMES, BOARD_REMINDER, VISUAL_HELP_REMINDER

FIXTURES = Path(__file__).parent / "fixtures"
CAPTURE = FIXTURES / "capture-20261103T020941Z.jsonl"
UPDATE = os.environ.get("REPLAY_UPDATE") == "1"


def load_turns() -> list[dict]:
    rows = [json.loads(line) for line in CAPTURE.read_text().splitlines() if line.strip()]
    return [r for r in rows if "turn" in r]


def page_of(text: str) -> str:
    m = re.search(r"<page>\n(.*?)\n</page>", text, re.S)
    return m.group(1) if m else "?"


def label_text(text: str) -> str:
    """What kind of note the live model got, and for which photo."""
    if text == pending_note():
        out = "pending"
    elif text.startswith("(The student just sat down"):
        out = "kickoff"
    elif "answer them now" in text:
        out = "answer " + page_of(text) if "<page>" in text else "answer no-reading"
    elif "<page>" in text:
        out = "reading " + page_of(text)
    else:
        out = "other " + text[:40]
    if BOARD_REMINDER in text:
        out += " +board-reminder"
    if VISUAL_HELP_REMINDER in text:
        out += " +visual-reminder"
    return out


def label_tool(fr: dict) -> str:
    resp = fr.get("response") or {}
    out = f"tool {fr.get('name')} ok={resp.get('ok')}"
    page_text = resp.get("page_text")
    if page_text:
        if "taking longer" in page_text:
            out += " still-looking"
        else:
            out += " reading " + page_text.strip().splitlines()[-1]
    if resp.get("note"):
        out += " +note"
    if resp.get("error"):
        out += " error"
    return out


class CaptureReplayTest(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        from fastapi.testclient import TestClient
        from python_backend import server

        self.server = server
        self.tmp = tempfile.TemporaryDirectory()
        orig = (server.progress_store, server.agent, server.studio)
        self.addCleanup(self._restore, orig)
        server.progress_store = ProgressStore(self.tmp.name)
        server.learner_store = LearnerStore(self.tmp.name + "/learners")
        server.studio = None
        self.client = TestClient(server.app)

        self.trace: list[str] = []
        self.lock = threading.Lock()
        self.pending_reads: list[threading.Event] = []
        self.incoming: queue.Queue = queue.Queue()
        incoming, test = self.incoming, self

        def note(entry: str) -> None:
            with test.lock:
                test.trace.append(entry)

        async def generate_content(*, model, contents, config):
            photo = contents[0].inline_data.data.decode()
            note("read " + photo)
            gate = threading.Event()
            with test.lock:
                test.pending_reads.append(gate)
            while not gate.is_set():
                await asyncio.sleep(0.005)
            return SimpleNamespace(text="page " + photo)

        class FakeSession:
            async def send_client_content(self, *, turns, turn_complete=True):
                text = turns["parts"][0]["text"]
                note(f"text {label_text(text)} complete={turn_complete}")

            async def send_realtime_input(self, **kw):
                if "video" in kw:
                    note("frame " + kw["video"].data.decode())

            async def add_image(self, data, mime):
                note("image " + data.decode())

            async def send_tool_response(self, *, function_responses):
                for fr in function_responses:
                    note(label_tool(fr))

            async def receive(self):
                while True:
                    try:
                        yield incoming.get_nowait()
                    except queue.Empty:
                        await asyncio.sleep(0.003)

        class FakeAgent:
            client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
            live_model = "fake-live"

            @asynccontextmanager
            async def tutor_session(self, **_kw):
                yield FakeSession()

        server.agent = FakeAgent()

    def _restore(self, orig):
        self.server.progress_store, self.server.agent, self.server.studio = orig
        self.tmp.cleanup()

    # ---- driving the session ----

    def settle(self, quiet: float = 0.02) -> None:
        """Wait until the server has stopped reacting."""
        last, since = None, time.monotonic()
        deadline = since + 10
        while time.monotonic() < deadline:
            with self.lock:
                snap = (len(self.trace), len(self.pending_reads))
            if not self.incoming.empty() or snap != last:
                last, since = snap, time.monotonic()
            elif time.monotonic() - since >= quiet:
                return
            time.sleep(0.003)
        self.fail("server never settled")

    def model(self, *payloads: dict) -> None:
        for p in payloads:
            self.incoming.put(p)
        self.settle()

    def release_reads(self) -> None:
        if self.slow and self.pending_reads:
            time.sleep(0.08)  # every reading misses the timeout, as that night
            self.settle()
        with self.lock:
            gates, self.pending_reads = self.pending_reads, []
        for g in gates:
            g.set()
        if gates:
            self.trace.append(f"-- {len(gates)} reading(s) land")
            self.settle()

    def replay(self, *, slow: bool) -> list[str]:
        self.slow = slow
        audio = base64.b64encode(b"\0\0").decode()
        last_pushed = None  # (sha, file) of the photo pushed last
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            send = lambda obj: ws.send_text(json.dumps(obj))  # noqa: E731
            self.settle()
            for turn in load_turns():
                self.trace.append(f"== turn {turn['turn']}")
                user, tutor = turn["user"], turn["tutor"]
                calls = tutor["tool_calls"]
                spoke = bool(user["text"].strip())
                # The student starts talking; the board pushes the page.
                if spoke:
                    send({"type": "audio_chunk", "data": audio})
                for photo in user["photos"]:
                    if photo["source"] == "paper_watch":
                        data = base64.b64encode(photo["file"].encode()).decode()
                        send({"type": "paper_update", "data": data, "nudge": False})
                        last_pushed = (photo["sha256"], photo["file"])
                self.settle()
                if spoke:
                    self.model({"serverContent": {"inputTranscription": {"text": user["text"]}}})
                    send({"type": "audio_stream_end"})
                    self.settle()
                first_audio = turn["t_first_audio_ms"]
                early = [c for c in calls if first_audio is None or (c.get("t_ms") or 0) <= first_audio]
                late = [c for c in calls if c not in early]
                self.tutor_calls(send, early, last_pushed)
                self.release_reads()
                if tutor["text"].strip():
                    self.model({"serverContent": {"outputTranscription": {"text": tutor["text"]}}})
                self.tutor_calls(send, late, last_pushed)
                self.release_reads()
                end = {"interrupted": True} if turn["interrupted"] else {"turnComplete": True}
                self.model({"serverContent": end})
            self.release_reads()
            self.settle(0.05)
        return self.trace

    def tutor_calls(self, send, calls: list[dict], last_pushed: tuple[str, str] | None) -> None:
        for call in calls:
            self.model({"toolCall": {"functionCalls": [{"id": call["id"], "name": call["name"], "args": call["args"]}]}})
            if call["name"] == "lookAtPaper":
                # The board marks the photo "reuse" when the page has not
                # changed since the last push (same photo here).
                photo = call.get("photo") or "none"
                reuse = last_pushed is not None and photo == last_pushed[0]
                name = last_pushed[1] if reuse else f"look-{photo}"
                data = base64.b64encode(name.encode()).decode()
                send({"type": "paper_frame", "data": data, "mimeType": "image/jpeg", "reuse": reuse})
                send({"type": "tool_response", "id": call["id"], "name": "lookAtPaper",
                      "response": {"ok": True}})
            elif call["name"] in SERVER_TOOL_NAMES:
                pass  # answered by the server itself from the toolCall
            else:
                send({"type": "tool_response", "id": call["id"], "name": call["name"],
                      "response": {"ok": True}})
            self.settle()

    def check(self, name: str, trace: list[str]) -> None:
        path = FIXTURES / f"replay-{name}.txt"
        if UPDATE or not path.exists():
            path.write_text("\n".join(trace) + "\n")
        expected = path.read_text().splitlines()
        self.assertEqual(trace, expected, f"replay differs from {path.name}; REPLAY_UPDATE=1 to accept")

    def assert_sane(self, trace: list[str]) -> None:
        # Every lookAtPaper is answered exactly once.
        looks = sum(1 for t in load_turns() for c in t["tutor"]["tool_calls"] if c["name"] == "lookAtPaper")
        self.assertEqual(sum(1 for e in trace if e.startswith("tool lookAtPaper")), looks)
        # No reading of an older photo reaches the tutor after a newer
        # photo of the page went to it (the stale-page bug).
        newest = None
        for e in trace:
            if e.startswith(("image ", "frame ")):
                newest = e.split(" ", 1)[1]
            m = re.match(r"(?:text (?:reading|answer)|tool lookAtPaper ok=True reading) page (\S+)", e)
            if m:
                self.assertEqual(m.group(1), newest, f"stale reading: {e}")

    def test_replay_fast_readings(self):
        trace = self.replay(slow=False)
        self.assert_sane(trace)
        self.check("fast", trace)

    def test_replay_slow_readings(self):
        # That night every reading took longer than the reader's timeout.
        from python_backend import tutor_session
        from python_backend.paper_reader import PageReader as RealReader

        orig = (self.server.PageReader, tutor_session.PAPER_READ_LATE_LIMIT)
        self.server.PageReader = lambda gen: RealReader(gen, timeout=0.05)
        tutor_session.PAPER_READ_LATE_LIMIT = 5
        self.addCleanup(lambda: (setattr(self.server, "PageReader", orig[0]),
                                 setattr(tutor_session, "PAPER_READ_LATE_LIMIT", orig[1])))
        trace = self.replay(slow=True)
        self.assert_sane(trace)
        self.check("slow", trace)


if __name__ == "__main__":
    unittest.main()
