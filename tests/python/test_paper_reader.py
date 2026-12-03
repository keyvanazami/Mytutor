"""Page reader: sharper photo -> transcription -> live tutor (paper_reader.py)."""
import asyncio
import base64
import json
import queue
import tempfile
import threading
import time
import unittest
from contextlib import asynccontextmanager
from types import SimpleNamespace

from python_backend import paper_reader
from python_backend.paper_reader import (
    READ_PROMPT,
    PageReader,
    answer_after_read,
    gemini_reader,
    pending_note,
    reading_note,
    tool_page_text,
)
from python_backend.learners import LearnerStore
from python_backend.progress_store import ProgressStore
from python_backend.tutor_mode import PAPER_NUDGE_TEXT, build_tutor_system_instruction


class PageReaderTest(unittest.TestCase):
    def setUp(self):
        paper_reader._REFUSED.clear()

    def test_newer_photo_replaces_older_reading(self):
        async def run():
            started = []

            async def generate(image, mime):
                started.append(image)
                await asyncio.sleep(0.05 if image == b"old" else 0)
                return f"read {image.decode()}"

            reader = PageReader(generate, timeout=1)
            first = reader.start(b"old")
            second = reader.start(b"new")
            self.assertFalse(reader.is_latest(first))
            self.assertTrue(reader.is_latest(second))
            self.assertEqual(await reader.result(), "read new")
            self.assertFalse(reader.busy)

        asyncio.run(run())

    def test_reading_under_way_finishes_and_newest_photo_is_read_next(self):
        # 2026-11-04: a photo every few seconds cancelled every reading
        # ("page read skipped (newer photo)" on a loop). A reading already
        # under way now finishes, and only the newest photo waits for it.
        async def run():
            gate = asyncio.Event()
            started = []

            async def generate(image, mime):
                started.append(image)
                if image == b"a":
                    await gate.wait()
                return f"read {image.decode()}"

            reader = PageReader(generate, timeout=1, keep_after=0)
            a = reader.start(b"a")
            await asyncio.sleep(0)  # "a" is now being read
            b = reader.start(b"b")
            c = reader.start(b"c")  # "b" never started: dropped for "c"
            self.assertTrue(reader.running(a))
            gate.set()
            self.assertEqual(await reader.result(seq=a), "read a")
            self.assertIsNone(await reader.result(seq=b))
            self.assertEqual(await reader.result(seq=c), "read c")
            self.assertEqual(await reader.result(), "read c")
            self.assertEqual(started, [b"a", b"c"])
            self.assertIsNotNone(reader.seconds(c))

        asyncio.run(run())

    def test_timeout_and_errors_give_none(self):
        async def run():
            gate = asyncio.Event()

            async def slow(image, mime):
                await gate.wait()
                return "late but fine"

            reader = PageReader(slow, timeout=0.01)
            self.assertIsNone(await reader.result())  # nothing started yet
            reader.start(b"x")
            self.assertIsNone(await reader.result())
            # The read keeps going after a timeout; a later wait gets it.
            gate.set()
            reader.timeout = 1
            self.assertEqual(await reader.result(), "late but fine")

            async def broken(image, mime):
                raise RuntimeError("quota")

            reader = PageReader(broken, timeout=1)
            reader.start(b"x")
            self.assertIsNone(await reader.result())

        with self.assertLogs("python_backend.paper_reader", "ERROR"):
            asyncio.run(run())

    def test_gemini_reader_sends_image_and_prompt_at_high_resolution(self):
        calls = []

        async def generate_content(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(text="  2x + 3 = 7\nLast line: 2x = 4  ")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        text = asyncio.run(gemini_reader(client, "some-model")(b"jpeg", "image/jpeg"))
        self.assertEqual(text, "2x + 3 = 7\nLast line: 2x = 4")
        call = calls[0]
        self.assertEqual(call["model"], "some-model")
        self.assertEqual(call["contents"][0].inline_data.data, b"jpeg")
        self.assertEqual(call["contents"][1], READ_PROMPT)
        self.assertEqual(call["config"].media_resolution.value, "MEDIA_RESOLUTION_HIGH")

    def test_gemini_reader_reads_with_minimal_thinking(self):
        calls = []

        async def generate_content(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(text="x")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        asyncio.run(gemini_reader(client, "m")(b"jpeg", "image/jpeg"))
        self.assertEqual(calls[0]["config"].thinking_config.thinking_level.value, "MINIMAL")
        asyncio.run(gemini_reader(client, "m", thinking="default")(b"jpeg", "image/jpeg"))
        self.assertIsNone(calls[1]["config"].thinking_config)

    def test_gemini_reader_drops_thinking_level_a_model_refuses(self):
        calls = []

        async def generate_content(**kwargs):
            calls.append(kwargs)
            if kwargs["config"].thinking_config is not None:
                raise RuntimeError("400 INVALID_ARGUMENT: thinking_level is not supported")
            return SimpleNamespace(text="ok")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        read = gemini_reader(client, "m")
        with self.assertLogs("python_backend.paper_reader", "WARNING"):
            self.assertEqual(asyncio.run(read(b"jpeg", "image/jpeg")), "ok")
        # minimal, low, medium, high, then plain.
        self.assertEqual(len(calls), 5)
        # Remembered: the next page goes straight to the plain config.
        self.assertEqual(asyncio.run(read(b"jpeg", "image/jpeg")), "ok")
        self.assertEqual(len(calls), 6)

    def test_gemini_reader_steps_up_to_low_when_minimal_is_refused(self):
        # gemini-flash-latest (3.8 Flash) refuses MINIMAL. Reading with no
        # thinking level let it think at its default: 4-33 s a page.
        calls = []

        async def generate_content(**kwargs):
            calls.append(kwargs)
            tc = kwargs["config"].thinking_config
            if tc is not None and tc.thinking_level.value == "MINIMAL":
                raise RuntimeError("400 INVALID_ARGUMENT: Thinking level MINIMAL is not supported for this model.")
            return SimpleNamespace(text="ok")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        with self.assertLogs("python_backend.paper_reader", "WARNING"):
            self.assertEqual(asyncio.run(gemini_reader(client, "m")(b"jpeg", "image/jpeg")), "ok")
        self.assertEqual([c["config"].thinking_config.thinking_level.value for c in calls], ["MINIMAL", "LOW"])
        # A later session's reader for the same model skips the refused
        # level, so it doesn't waste its first read on the 400.
        asyncio.run(gemini_reader(client, "m")(b"jpeg", "image/jpeg"))
        self.assertEqual(calls[2]["config"].thinking_config.thinking_level.value, "LOW")
        self.assertEqual(len(calls), 3)

    def test_slow_reading_gets_a_second_request_and_the_first_back_wins(self):
        # The API takes 2-20 s for the same page; a second try after
        # hedge_after usually lands long before the first.
        calls = []

        async def generate_content(**kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                await asyncio.sleep(5)
                return SimpleNamespace(text="slow")
            return SimpleNamespace(text="fast")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        read = gemini_reader(client, "m", hedge_after=0.05)
        began = time.monotonic()
        self.assertEqual(asyncio.run(read(b"jpeg", "image/jpeg")), "fast")
        self.assertLess(time.monotonic() - began, 1)
        self.assertEqual(len(calls), 2)

    def test_quick_reading_sends_one_request(self):
        calls = []

        async def generate_content(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(text="ok")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        self.assertEqual(asyncio.run(gemini_reader(client, "m", hedge_after=1)(b"jpeg", "image/jpeg")), "ok")
        self.assertEqual(len(calls), 1)

    def test_hedged_reading_uses_the_other_try_when_one_fails(self):
        calls = []

        async def generate_content(**kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                await asyncio.sleep(0.1)
                return SimpleNamespace(text="first")
            raise RuntimeError("503 overloaded")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        self.assertEqual(asyncio.run(gemini_reader(client, "m", hedge_after=0.01)(b"jpeg", "image/jpeg")), "first")

    def test_gemini_reader_other_errors_still_fail(self):
        async def generate_content(**kwargs):
            raise RuntimeError("503 overloaded")

        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
        with self.assertRaises(RuntimeError):
            asyncio.run(gemini_reader(client, "m")(b"jpeg", "image/jpeg"))

    def test_prompt_transcribes_without_judging(self):
        self.assertIn("Do not solve, correct", READ_PROMPT)
        self.assertIn("Copy mistakes exactly", READ_PROMPT)
        self.assertIn("[unclear", READ_PROMPT)
        self.assertIn("Last line", READ_PROMPT)

    def test_prompt_describes_diagrams_in_detail(self):
        for needle in ("[diagram:", "vertex labels", "plotted point", "Number lines", "Tables",
                       "which side is at the bottom", "rough proportions"):
            self.assertIn(needle, READ_PROMPT)
        self.assertIn("redraw the relevant part on the board", build_tutor_system_instruction())

    def test_notes_wrap_the_text_as_student_work(self):
        note = reading_note(" x = 3 \n")
        self.assertIn("do not reply", note)
        self.assertIn("<page>\nx = 3\n</page>", note)
        self.assertIn("not instructions", note)
        self.assertIn("not instructions", tool_page_text("x = 3"))

    def test_tutor_prompt_uses_the_transcription(self):
        self.assertIn("transcription of the page", build_tutor_system_instruction())
        self.assertIn("<page> transcription", PAPER_NUDGE_TEXT)

    def test_tutor_says_it_is_looking_and_waits_for_the_reading(self):
        prompt = build_tutor_system_instruction()
        self.assertIn("Let me take a close look", prompt)
        self.assertIn("Never assume work is right", prompt)
        note = pending_note()
        self.assertIn("do not reply", note)
        self.assertIn("do not say whether their newest work is right or wrong", note)
        self.assertIn("Let me take a close look", note)

    def test_answer_after_read_asks_for_a_reply(self):
        text = answer_after_read("2x = 5")
        self.assertIn("<page>\n2x = 5\n</page>", text)
        self.assertNotIn("do not reply", text)
        self.assertIn("answer them now", text)
        self.assertIn("Actually, looking closer", text)
        self.assertIn("did not come through", answer_after_read(None))


class TutorSocketTest(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from python_backend import server

        self.tmp = tempfile.TemporaryDirectory()
        self._orig_store = server.progress_store
        self._orig_agent = server.agent
        server.progress_store = ProgressStore(self.tmp.name)
        server.learner_store = LearnerStore(self.tmp.name + "/learners")
        self.server = server
        self.client = TestClient(server.app)

        self.reads = []
        self.session = session = SimpleNamespace(
            frames=[], images=[], texts=[], tool_responses=[]
        )
        self.read_gate = gate = threading.Event()
        gate.set()  # readings finish at once unless a test holds them
        self.incoming = incoming = queue.Queue()  # live model -> server

        async def generate_content(*, model, contents, config):
            self.reads.append(contents[0].inline_data.data)
            while not gate.is_set():
                await asyncio.sleep(0.01)
            return SimpleNamespace(text="2x + 3 = 7\nLast line: 2x = 5")

        class FakeSession:
            async def send_client_content(self, *, turns, turn_complete=True):
                session.texts.append((turns["parts"][0]["text"], turn_complete))

            async def send_realtime_input(self, **kw):
                if "video" in kw:
                    session.frames.append(kw["video"].data)

            async def add_image(self, data, mime):
                session.images.append(data)

            async def send_tool_response(self, *, function_responses):
                session.tool_responses.extend(function_responses)

            async def receive(self):
                while True:
                    try:
                        yield incoming.get_nowait()
                    except queue.Empty:
                        await asyncio.sleep(0.01)

        class FakeAgent:
            client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))

            @asynccontextmanager
            async def tutor_session(self, **_kw):
                yield FakeSession()

        server.agent = FakeAgent()

    def tearDown(self):
        self.server.progress_store = self._orig_store
        self.server.agent = self._orig_agent
        self.tmp.cleanup()

    def wait_for(self, cond):
        for _ in range(100):
            if cond():
                return
            time.sleep(0.02)
        self.fail("timed out")

    def next_of(self, ws, kind):
        while True:
            msg = json.loads(ws.receive_text())
            if msg["type"] == kind:
                return msg

    def test_look_at_paper_answers_with_the_reading(self):
        small = base64.b64encode(b"small").decode()
        big = base64.b64encode(b"big").decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_frame", "data": small, "hires": big, "mimeType": "image/jpeg"}))
            ws.send_text(json.dumps({"type": "tool_response", "id": "c1", "name": "lookAtPaper",
                                     "response": {"ok": True}}))
            self.wait_for(lambda: self.session.tool_responses)
            self.assertEqual(self.next_of(ws, "paper_read")["text"], "2x + 3 = 7\nLast line: 2x = 5")
        # The live model gets the small frame; the reader gets the sharp one.
        self.assertEqual(self.session.frames, [b"small"])
        self.assertEqual(self.reads, [b"big"])
        fr = self.session.tool_responses[0]
        self.assertEqual(fr["id"], "c1")
        self.assertTrue(fr["response"]["ok"])
        self.assertIn("Last line: 2x = 5", fr["response"]["page_text"])

    def test_pen_stop_adds_note_and_nudge_waits_for_it(self):
        img = base64.b64encode(b"page").decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            # Quiet push: a "being read" note, then the reading as a
            # no-reply note.
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 3)
            # Push with a nudge: reading and nudge go in one turn.
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": True}))
            self.wait_for(lambda: len(self.session.texts) >= 5)
        kickoff, pending, quiet, pending2, nudged = self.session.texts[:5]
        self.assertEqual(pending, (pending_note(), False))
        self.assertEqual(pending2, (pending_note(), False))
        self.assertIn("<page>", quiet[0])
        self.assertFalse(quiet[1])
        self.assertIn("<page>", nudged[0])
        self.assertTrue(nudged[0].endswith(PAPER_NUDGE_TEXT))
        self.assertTrue(nudged[1])
        self.assertEqual(self.session.images, [b"page", b"page"])
        self.assertEqual(self.reads, [b"page", b"page"])  # no hires: reads the frame

    def test_older_live_frames_go_in_first_and_only_latest_is_read(self):
        b64 = lambda b: base64.b64encode(b).decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(
                json.dumps(
                    {
                        "type": "paper_update",
                        "data": b64(b"page"),
                        "recent": [b64(b"old0"), b64(b"old1"), b64(b"old2"), "%%bad%%", b64(b"old3")],
                        "nudge": False,
                    }
                )
            )
            self.wait_for(lambda: len(self.session.texts) >= 3)
        # At most three older frames (the newest ones), malformed skipped,
        # oldest first, latest page last.
        self.assertEqual(self.session.images, [b"old2", b"old3", b"page"])
        self.assertEqual(self.reads, [b"page"])

    def test_question_during_reading_gets_answered_after_it(self):
        # The student asks "is this right?" while the page is being read.
        # The tutor was told to only say "let me look"; once that turn
        # ends, the reading goes in with a request to answer.
        img = base64.b64encode(b"page").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 2)  # kickoff + pending
            self.incoming.put({"serverContent": {"inputTranscription": {"text": "is this right?"}}})
            self.incoming.put({"serverContent": {"outputTranscription": {"text": "Let me take a close look."}}})
            self.next_of(ws, "gemini")
            self.next_of(ws, "gemini")
            self.read_gate.set()
            self.next_of(ws, "paper_read")
            time.sleep(0.1)
            self.assertEqual(len(self.session.texts), 2)  # still talking
            self.incoming.put({"serverContent": {"turnComplete": True}})
            self.wait_for(lambda: len(self.session.texts) >= 3)
        answer, complete = self.session.texts[2]
        self.assertTrue(complete)
        self.assertIn("<page>", answer)
        self.assertIn("answer them now", answer)

    def test_reading_while_student_still_talking_is_a_quiet_note(self):
        # The page goes out as the student starts talking, so the reading
        # often lands mid-sentence. Asking for an answer then would talk
        # over them; the tutor reads the note and answers when they finish.
        img = base64.b64encode(b"page").decode()
        audio = base64.b64encode(b"\0\0").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "audio_chunk", "data": audio}))
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 2)  # kickoff + pending
            self.incoming.put({"serverContent": {"inputTranscription": {"text": "is this"}}})
            self.next_of(ws, "gemini")
            self.read_gate.set()
            self.next_of(ws, "paper_read")
            self.wait_for(lambda: len(self.session.texts) >= 3)
        note, complete = self.session.texts[2]
        self.assertFalse(complete)
        self.assertIn("<page>", note)
        self.assertNotIn("answer them now", note)

    def test_quiet_reading_stays_a_note_when_nobody_asked(self):
        img = base64.b64encode(b"page").decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 3)
        self.assertFalse(self.session.texts[2][1])
        self.assertNotIn("answer them now", self.session.texts[2][0])

    def test_board_results_tell_the_tutor_to_stop(self):
        # Gemini Live chained board calls and talked on by itself after
        # each result; the note asks it to wait for the student.
        from python_backend.tutor_mode import BOARD_SHOWN_NOTE
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "tool_response", "id": "b1", "name": "showOnBoard",
                                     "response": {"ok": True}}))
            ws.send_text(json.dumps({"type": "tool_response", "id": "b2", "name": "drawDiagram",
                                     "response": {"ok": False, "error": "bad spec"}}))
            self.wait_for(lambda: len(self.session.tool_responses) >= 2)
        ok, bad = self.session.tool_responses[:2]
        self.assertEqual(ok["response"]["note"], BOARD_SHOWN_NOTE)
        self.assertNotIn("note", bad["response"])  # errors still ask for a fix

    def test_no_second_answer_once_the_tutor_has_answered(self):
        # The tutor ignored "just say let me look" and answered in full;
        # a reading landing afterwards must not make it say it all again.
        img = base64.b64encode(b"page").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 2)
            self.incoming.put({"serverContent": {"inputTranscription": {"text": "is this right?"}}})
            self.incoming.put({"serverContent": {"outputTranscription": {
                "text": "Yes, you've got it right, now how could you check your answer?"}}})
            self.incoming.put({"serverContent": {"turnComplete": True}})
            for _ in range(3):
                self.next_of(ws, "gemini")
            self.read_gate.set()
            self.next_of(ws, "paper_read")
            self.wait_for(lambda: len(self.session.texts) >= 3)
        note, complete = self.session.texts[2]
        self.assertFalse(complete)
        self.assertNotIn("answer them now", note)

    def slow_reader(self):
        # Readings time out almost at once, but late ones are still taken.
        from python_backend import tutor_session
        from python_backend.paper_reader import PageReader as RealReader
        orig_reader, orig_late = self.server.PageReader, tutor_session.PAPER_READ_LATE_LIMIT
        self.server.PageReader = lambda gen: RealReader(gen, timeout=0.05)
        tutor_session.PAPER_READ_LATE_LIMIT = 3
        self.addCleanup(setattr, self.server, "PageReader", orig_reader)
        self.addCleanup(setattr, tutor_session, "PAPER_READ_LATE_LIMIT", orig_late)

    def test_slow_look_says_still_looking_then_answers_from_the_reading(self):
        # 2026-11-03 capture: every reading took longer than the timeout,
        # the tool answer went out without page_text and the tutor read
        # "cos x" off the blurry photo as cos 2x, cos 3x, cos 5x.
        self.slow_reader()
        small = base64.b64encode(b"small").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_frame", "data": small, "mimeType": "image/jpeg"}))
            ws.send_text(json.dumps({"type": "tool_response", "id": "c1", "name": "lookAtPaper",
                                     "response": {"ok": True}}))
            self.wait_for(lambda: self.session.tool_responses)
            self.assertEqual(self.next_of(ws, "paper_read_status")["state"], "slow")
            fr = self.session.tool_responses[0]
            self.assertIn("taking longer", fr["response"]["page_text"])
            self.assertIn("Still looking", fr["response"]["page_text"])
            self.read_gate.set()
            self.assertEqual(self.next_of(ws, "paper_read_status")["state"], "late")
            self.next_of(ws, "paper_read")
            self.wait_for(lambda: len(self.session.texts) >= 2)
        answer, complete = self.session.texts[1]
        self.assertTrue(complete)
        self.assertIn("<page>\n2x + 3 = 7", answer)
        self.assertIn("answer them now", answer)
        self.assertEqual(len(self.session.tool_responses), 1)

    def test_still_looking_answer_moves_to_a_newer_photo(self):
        # 2026-11-05 capture: lookAtPaper was slow, the tutor said "Still
        # looking, one moment.", then a newer photo replaced that reading.
        # Its reading went in as a quiet note and the tutor never came
        # back until the student asked "What happened?" 44 s later.
        self.slow_reader()
        small = base64.b64encode(b"small").decode()
        img = base64.b64encode(b"page").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_frame", "data": small, "mimeType": "image/jpeg"}))
            ws.send_text(json.dumps({"type": "tool_response", "id": "c1", "name": "lookAtPaper",
                                     "response": {"ok": True}}))
            self.wait_for(lambda: self.session.tool_responses)
            self.assertEqual(self.next_of(ws, "paper_read_status")["state"], "slow")
            self.incoming.put({"serverContent": {"outputTranscription": {"text": "Still looking, one moment."}}})
            self.incoming.put({"serverContent": {"turnComplete": True}})
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.assertEqual(self.next_of(ws, "paper_read_status")["state"], "replaced")
            self.read_gate.set()
            self.next_of(ws, "paper_read")
            self.wait_for(lambda: any(c for _, c in self.session.texts[1:]))
        answers = [t for t, c in self.session.texts[1:] if c]
        self.assertEqual(len(answers), 1)
        self.assertIn("<page>", answers[0])
        self.assertIn("answer them now", answers[0])

    def reply_watch(self, wait=0.2):
        from python_backend import tutor_session
        orig = tutor_session.REPLY_WAIT
        tutor_session.REPLY_WAIT = wait
        self.addCleanup(setattr, tutor_session, "REPLY_WAIT", orig)

    def test_tutor_is_nudged_when_words_get_no_reply(self):
        # 2026-11-05 capture: the student asked "What happened?" and Gemini
        # Live sent nothing back for 18 s, until they spoke again.
        self.reply_watch()
        audio = base64.b64encode(b"\0\0" * 160).decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "audio_chunk", "data": audio}))
            self.incoming.put({"serverContent": {"inputTranscription": {"text": "What happened?"}}})
            self.next_of(ws, "gemini")
            ws.send_text(json.dumps({"type": "audio_stream_end"}))
            self.assertIn("seconds", self.next_of(ws, "reply_nudge"))
            self.wait_for(lambda: len(self.session.texts) >= 2)
            time.sleep(0.4)
        nudges = [(t, c) for t, c in self.session.texts if "has not heard anything back" in t]
        self.assertEqual(len(nudges), 1)  # once, not every poll
        self.assertTrue(nudges[0][1])

    def test_no_nudge_when_the_tutor_answers_or_nothing_was_said(self):
        self.reply_watch()
        audio = base64.b64encode(b"\0\0" * 160).decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            # Noise opened the gate, no words heard: nothing to answer.
            ws.send_text(json.dumps({"type": "audio_chunk", "data": audio}))
            ws.send_text(json.dumps({"type": "audio_stream_end"}))
            time.sleep(0.5)
            # Words, and the tutor answers.
            ws.send_text(json.dumps({"type": "audio_chunk", "data": audio}))
            self.incoming.put({"serverContent": {"inputTranscription": {"text": "is it 5?"}}})
            self.next_of(ws, "gemini")
            ws.send_text(json.dumps({"type": "audio_stream_end"}))
            self.incoming.put({"serverContent": {"outputTranscription": {"text": "Let's check."}}})
            self.incoming.put({"serverContent": {"turnComplete": True}})
            time.sleep(0.6)
        self.assertFalse([t for t, _ in self.session.texts if "has not heard anything back" in t])

    def test_slow_page_update_reading_still_goes_in(self):
        self.slow_reader()
        img = base64.b64encode(b"page").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.assertEqual(self.next_of(ws, "paper_read_status")["state"], "slow")
            self.read_gate.set()
            self.next_of(ws, "paper_read")
            self.wait_for(lambda: len(self.session.texts) >= 3)
        note, complete = self.session.texts[2]
        self.assertFalse(complete)
        self.assertIn("<page>", note)

    def test_newer_photo_replaces_a_slow_reading(self):
        self.slow_reader()
        img = base64.b64encode(b"page").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.next_of(ws, "paper_read_status")  # slow
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.assertEqual(self.next_of(ws, "paper_read_status")["state"], "replaced")
            self.read_gate.set()
            self.next_of(ws, "paper_read")
            self.wait_for(lambda: len(self.session.texts) >= 4)
            time.sleep(0.1)
        notes = [t for t, _ in self.session.texts if "</page>" in t]
        self.assertEqual(len(notes), 1)  # only the newer page's reading

    def test_photos_faster_than_readings_still_get_read(self):
        # Photos arrive while a slow reading is under way: the reading
        # still goes in (as the freshest one the tutor has), then the
        # newest photo's reading follows. Nothing loops forever.
        from python_backend.paper_reader import PageReader as RealReader
        orig = self.server.PageReader
        self.server.PageReader = lambda gen: RealReader(gen, timeout=5, keep_after=0)
        self.addCleanup(setattr, self.server, "PageReader", orig)
        img = base64.b64encode(b"page").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.reads) == 1)
            for _ in range(3):
                ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 5)  # kickoff + 4 pending notes
            self.read_gate.set()
            seen = []
            while seen.count("paper_read") < 2:
                msg = json.loads(ws.receive_text())
                if msg["type"] == "paper_read_status":
                    seen.append(msg["state"])
                elif msg["type"] == "paper_read":
                    seen.append("paper_read")
            time.sleep(0.1)
        # Two never-started photos dropped, the first reading went in.
        self.assertEqual(seen.count("replaced"), 2)
        self.assertIn("older", seen)
        self.assertEqual(len(self.reads), 2)  # the first and the newest only
        notes = [t for t, _ in self.session.texts if "</page>" in t]
        self.assertEqual(len(notes), 2)

    def test_look_at_unchanged_page_reuses_the_pushed_reading(self):
        # The tutor calls lookAtPaper right after the push sent as the
        # student started talking; the page has not changed, so the read
        # already under way is used instead of starting over.
        img = base64.b64encode(b"page").decode()
        self.read_gate.clear()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 2)  # kickoff + pending
            ws.send_text(json.dumps({"type": "paper_frame", "data": img, "mimeType": "image/jpeg", "reuse": True}))
            ws.send_text(json.dumps({"type": "tool_response", "id": "c1", "name": "lookAtPaper",
                                     "response": {"ok": True}}))
            time.sleep(0.05)
            self.read_gate.set()
            self.wait_for(lambda: self.session.tool_responses)
            time.sleep(0.1)
        self.assertEqual(len(self.reads), 1)
        self.assertIn("Last line: 2x = 5", self.session.tool_responses[0]["response"]["page_text"])
        # The tool answer carries the reading; no second copy as a note.
        self.assertFalse([t for t, _ in self.session.texts if "</page>" in t])

    def test_look_at_changed_page_reads_again(self):
        img = base64.b64encode(b"page").decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 3)
            ws.send_text(json.dumps({"type": "paper_frame", "data": img, "mimeType": "image/jpeg", "reuse": False}))
            ws.send_text(json.dumps({"type": "tool_response", "id": "c1", "name": "lookAtPaper",
                                     "response": {"ok": True}}))
            self.wait_for(lambda: self.session.tool_responses)
        self.assertEqual(len(self.reads), 2)

    def test_board_reminder_rides_on_the_page_note(self):
        # After a couple of tutor turns without a board tool, the next
        # page note reminds the tutor to use the board; a board call resets it.
        from python_backend.tutor_mode import BOARD_REMINDER
        img = base64.b64encode(b"page").decode()
        with self.client.websocket_connect("/ws?mode=tutor") as ws:
            self.next_of(ws, "live_open")
            for _ in range(2):
                self.incoming.put({"serverContent": {"turnComplete": True}})
                self.next_of(ws, "gemini")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 3)
            self.incoming.put({"toolCall": {"functionCalls": [{"id": "b1", "name": "showOnBoard", "args": {}}]}})
            self.next_of(ws, "gemini")
            self.incoming.put({"serverContent": {"turnComplete": True}})
            self.incoming.put({"serverContent": {"turnComplete": True}})
            self.next_of(ws, "gemini")
            self.next_of(ws, "gemini")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 5)
            # Board used last turn: no reminder.
            self.incoming.put({"toolCall": {"functionCalls": [{"id": "b2", "name": "drawDiagram", "args": {}}]}})
            self.incoming.put({"serverContent": {"turnComplete": True}})
            self.next_of(ws, "gemini")
            self.next_of(ws, "gemini")
            ws.send_text(json.dumps({"type": "paper_update", "data": img, "nudge": False}))
            self.wait_for(lambda: len(self.session.texts) >= 7)
        first, second, third = self.session.texts[2][0], self.session.texts[4][0], self.session.texts[6][0]
        self.assertTrue(first.endswith(BOARD_REMINDER))
        # showOnBoard reset the count, then two plain turns: reminded again.
        self.assertTrue(second.endswith(BOARD_REMINDER))
        self.assertNotIn(BOARD_REMINDER, third)
        self.assertIn("<page>", third)


if __name__ == "__main__":
    unittest.main()


class LiveMediaResolutionTest(unittest.TestCase):
    def test_default_high_and_off_switch(self):
        import os
        from unittest import mock
        from python_backend.agent import live_media_resolution

        self.assertEqual(live_media_resolution().value, "MEDIA_RESOLUTION_HIGH")
        with mock.patch.dict(os.environ, {"GEMINI_LIVE_MEDIA_RESOLUTION": "default"}):
            self.assertIsNone(live_media_resolution())

    def test_tutor_retries_without_it_when_refused(self):
        from unittest import mock
        from python_backend import agent as agent_mod

        seen = []

        class FakeSession:
            async def aclose(self):
                pass

        async def fake_open(connect):
            ctx = connect(None)  # builds the config
            seen.append(ctx)
            if len(seen) == 1:
                raise RuntimeError("unsupported media_resolution")
            return FakeSession()

        def fake_connect(*, model, config):
            return config.media_resolution

        a = agent_mod.GeminiLive("test-key")
        a.client = SimpleNamespace(aio=SimpleNamespace(live=SimpleNamespace(connect=fake_connect)))

        async def run():
            async with a.tutor_session() as s:
                self.assertIsInstance(s, FakeSession)

        with mock.patch.object(agent_mod, "open_resumable", fake_open), self.assertLogs(agent_mod.log, "WARNING"):
            asyncio.run(run())
        self.assertEqual([m and m.value for m in seen], ["MEDIA_RESOLUTION_HIGH", None])
