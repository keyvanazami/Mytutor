"""ResumableLiveSession: reconnects a dropped Gemini Live connection."""
import asyncio
import unittest
from contextlib import asynccontextmanager

from google.genai import types

from python_backend import live_resume
from python_backend.live_resume import RESET_NOTE, ResumableLiveSession

live_resume.RECONNECT_BACKOFF_SEC = (0, 0, 0)


def turn(text):
    return types.LiveServerMessage(
        server_content=types.LiveServerContent(
            output_transcription=types.Transcription(text=text), turn_complete=True
        )
    )


def handle(h):
    return types.LiveServerMessage(
        session_resumption_update=types.LiveServerSessionResumptionUpdate(
            new_handle=h, resumable=True
        )
    )


GO_AWAY = types.LiveServerMessage(go_away=types.LiveServerGoAway(time_left="5s"))


class FakeSession:
    """Each receive() call plays the next scripted batch (a 'turn')."""

    def __init__(self, batches, *, then_idle=False):
        self.batches = list(batches)
        self.sent = []
        self.then_idle = then_idle  # out of script: wait like an open connection

    async def receive(self):
        if not self.batches:
            if self.then_idle:
                await asyncio.Event().wait()
            return
        batch = self.batches.pop(0)
        if isinstance(batch, Exception):
            raise batch
        for msg in batch:
            yield msg

    async def send_client_content(self, **kw):
        self.sent.append(("client_content", kw))

    async def send_realtime_input(self, **kw):
        self.sent.append(("realtime", kw))

    async def send_tool_response(self, **kw):
        self.sent.append(("tool_response", kw))


class FakeServer:
    """connect(handle) hands out scripted sessions and records the handles."""

    def __init__(self, *sessions, fail=0):
        self.sessions = list(sessions)
        self.handles = []
        self.fail = fail
        self.closed = 0

    def connect(self, h):
        server = self

        @asynccontextmanager
        async def cm():
            server.handles.append(h)
            if server.fail:
                server.fail -= 1
                raise ConnectionError("refused")
            if not server.sessions:
                raise ConnectionError("no more sessions")
            try:
                yield server.sessions.pop(0)
            finally:
                server.closed += 1

        return cm()


async def collect(session):
    return [m async for m in session.receive()]


def texts(msgs):
    return [m.server_content.output_transcription.text for m in msgs]


class ResumableLiveSessionTest(unittest.IsolatedAsyncioTestCase):
    async def test_passes_turns_through_and_hides_bookkeeping(self):
        first = FakeSession([[handle("h1"), turn("hi")]])
        server = FakeServer(first)
        s = ResumableLiveSession(server.connect)
        await s.open()
        self.assertEqual(texts(await collect(s)), ["hi"])
        self.assertEqual(s.handle, "h1")
        self.assertEqual(server.handles, [None])
        await s.send_realtime_input(text="x")
        self.assertEqual(first.sent, [("realtime", {"text": "x"})])
        await s.aclose()
        self.assertEqual(server.closed, 1)

    async def test_go_away_reconnects_with_handle_between_turns(self):
        first = FakeSession([[handle("h1"), GO_AWAY, turn("one")]])
        second = FakeSession([[turn("two")]])
        server = FakeServer(first, second)
        s = ResumableLiveSession(server.connect)
        await s.open()
        self.assertEqual(texts(await collect(s)), ["one"])
        self.assertEqual(server.handles, [None, "h1"])
        await s.send_tool_response(function_responses=[])
        self.assertEqual(second.sent, [("tool_response", {"function_responses": []})])
        self.assertEqual(texts(await collect(s)), ["two"])
        self.assertEqual(s.reconnects, 1)
        self.assertEqual(second.sent[0][0], "tool_response")  # no reset note when resumed

    async def test_dropped_connection_resumes_and_keeps_listening(self):
        first = FakeSession([[handle("h1"), turn("one")], ConnectionError("1006")])
        second = FakeSession([[turn("two")]])
        server = FakeServer(first, second)
        s = ResumableLiveSession(server.connect)
        await s.open()
        self.assertEqual(texts(await collect(s)), ["one"])
        # The drop is hidden: the same receive() call yields the next turn.
        self.assertEqual(texts(await collect(s)), ["two"])
        self.assertEqual(server.handles, [None, "h1"])

    async def test_drop_before_any_handle_starts_fresh_with_reset_note(self):
        first = FakeSession([[]])
        second = FakeSession([[turn("sorry, where were we")]])
        server = FakeServer(first, second)
        s = ResumableLiveSession(server.connect)
        await s.open()
        self.assertEqual(texts(await collect(s)), ["sorry, where were we"])
        self.assertEqual(server.handles, [None, None])
        kind, kw = second.sent[0]
        self.assertEqual(kind, "client_content")
        self.assertEqual(kw["turns"]["parts"][0]["text"], RESET_NOTE)

    async def test_stale_handle_falls_back_to_fresh_session(self):
        first = FakeSession([[handle("h1"), GO_AWAY, turn("one")]])
        second = FakeSession([[turn("two")]])
        server = FakeServer(first, second)
        s = ResumableLiveSession(server.connect)
        await s.open()
        server.fail = 1  # the resume with h1 is refused
        await collect(s)
        self.assertEqual(server.handles, [None, "h1", None])
        self.assertEqual(texts(await collect(s)), ["two"])

    async def test_gives_up_after_repeated_failures(self):
        first = FakeSession([[]])
        server = FakeServer(first, fail=0)
        s = ResumableLiveSession(server.connect)
        await s.open()
        server.fail = 99
        self.assertEqual(await collect(s), [])  # the relay sees the end, as before

    async def test_sessions_that_close_straight_away_do_not_loop(self):
        server = FakeServer(*[FakeSession([[]]) for _ in range(10)])
        s = ResumableLiveSession(server.connect)
        await s.open()
        self.assertEqual(await collect(s), [])
        self.assertLessEqual(len(server.handles), 1 + live_resume.MAX_RECONNECT_ATTEMPTS)

    async def test_audio_to_a_dying_connection_is_dropped(self):
        class Broken(FakeSession):
            async def send_realtime_input(self, **kw):
                raise ConnectionError("closed")

        server = FakeServer(Broken([]))
        s = ResumableLiveSession(server.connect)
        await s.open()
        await s.send_realtime_input(audio={"data": b"", "mime_type": "audio/pcm"})
        with self.assertRaises(ConnectionError):
            await s.send_realtime_input(text="hi")

    async def test_senders_wait_for_reconnect(self):
        first = FakeSession([[handle("h1"), GO_AWAY, turn("one")]])
        second = FakeSession([])
        server = FakeServer(first, second)
        s = ResumableLiveSession(server.connect)
        await s.open()
        gate = asyncio.Event()
        plain_connect = server.connect

        @asynccontextmanager
        async def slow_connect(h):
            await gate.wait()
            async with plain_connect(h) as session:
                yield session

        s._connect = slow_connect
        receiver = asyncio.create_task(collect(s))  # hits goAway, starts reconnecting
        for _ in range(5):
            await asyncio.sleep(0)
        sender = asyncio.create_task(s.send_realtime_input(text="later"))
        for _ in range(5):
            await asyncio.sleep(0)
        self.assertFalse(sender.done())
        gate.set()
        await receiver
        await sender
        self.assertEqual(first.sent, [])
        self.assertEqual(second.sent, [("realtime", {"text": "later"})])


class RelayThroughDropTest(unittest.TestCase):
    """/ws?mode=tutor keeps going across a dropped Gemini connection."""

    def test_browser_sees_both_turns_and_no_close(self):
        from fastapi.testclient import TestClient

        from python_backend import server

        first = FakeSession([[handle("h1"), turn("one")], ConnectionError("1006")])
        second = FakeSession([[turn("two")]], then_idle=True)
        fake = FakeServer(first, second)

        class FakeAgent:
            live_model = "fake"

            @asynccontextmanager
            async def tutor_session(self, **_kw):
                s = ResumableLiveSession(fake.connect)
                await s.open()
                try:
                    yield s
                finally:
                    await s.aclose()

        saved = server.agent
        server.agent = FakeAgent()
        try:
            with TestClient(server.app).websocket_connect("/ws?mode=tutor") as ws:
                seen = []
                while len(seen) < 2:
                    msg = ws.receive_json()
                    self.assertNotEqual(msg["type"], "live_close")
                    if msg["type"] == "gemini":
                        seen.append(msg["payload"]["serverContent"]["outputTranscription"]["text"])
                self.assertEqual(seen, ["one", "two"])
        finally:
            server.agent = saved
        self.assertEqual(fake.handles, [None, "h1"])
        self.assertEqual(first.sent[0][0], "client_content")  # the kick-off


if __name__ == "__main__":
    unittest.main()
