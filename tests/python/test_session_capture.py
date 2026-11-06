"""Debug-mode prompt capture (python_backend/session_capture.py).

Run with:  python3 -m unittest discover -s tests/python
"""
from __future__ import annotations

import base64
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from python_backend.session_capture import (  # noqa: E402
    SCHEMA,
    SessionCapture,
    is_valid_session_id,
    list_captures,
    prompt_version,
    tools_to_json,
)
from python_backend.tutor_mode import (  # noqa: E402
    build_tutor_system_instruction,
    build_tutor_tool_declarations,
)

JPEG = b"\xff\xd8\xff\xe0fake-jpeg"


class FakeClock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class SessionCaptureTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clock = FakeClock()
        self.cap = SessionCapture(
            mode="tutor",
            provider="gemini",
            model="test-model",
            system_instruction=build_tutor_system_instruction(),
            tools=build_tutor_tool_declarations(),
            directory=self.tmp.name,
            clock=self.clock,
        )

    def records(self) -> list[dict]:
        return read_jsonl(self.cap.path)

    def test_header_has_prompt_and_version(self):
        head = self.records()[0]
        self.assertEqual(head["type"], "session_start")
        self.assertEqual(head["schema"], SCHEMA)
        self.assertTrue(is_valid_session_id(head["session_id"]))
        self.assertEqual(head["prompt"]["system_instruction"], build_tutor_system_instruction())
        names = [t["name"] for t in head["prompt"]["tools"]]
        self.assertEqual(names, [
            "lookAtPaper", "showOnBoard", "drawDiagram", "showManipulative", "clearBoard",
            "showPracticeMenu", "givePracticeProblem", "recordPracticeResult", "setCourseUnit",
        ])
        self.assertEqual(len(head["prompt_version"]), 12)

    def test_prompt_version_tracks_prompt(self):
        tools = tools_to_json(build_tutor_tool_declarations())
        a = prompt_version("be kind", tools)
        self.assertEqual(a, prompt_version("be kind", tools))
        self.assertNotEqual(a, prompt_version("be kinder", tools))
        self.assertNotEqual(a, prompt_version("be kind", tools[:1]))

    def test_full_session(self):
        cap, clock = self.cap, self.clock
        cap.injected_text("(greet)", source="kickoff")
        clock.t = 0.5
        cap.server_payload({"serverContent": {"modelTurn": {"parts": [{"inlineData": {"data": "AAAA"}}]}}})
        cap.server_payload({"serverContent": {"outputTranscription": {"text": "Hi! What are you "}}})
        cap.server_payload({"serverContent": {"outputTranscription": {"text": "working on?"}}})
        cap.server_payload({"serverContent": {"turnComplete": True}, "usageMetadata": {"totalTokenCount": 42}})

        # Student speaks, asks the tutor to look; tutor looks then draws.
        clock.t = 3.0
        cap.client_message({"type": "audio_chunk", "data": "AAAA"})
        cap.server_payload({"serverContent": {"inputTranscription": {"text": "Is this right?"}}})
        clock.t = 4.0
        cap.client_message({"type": "audio_stream_end"})
        cap.server_payload({"toolCall": {"functionCalls": [{"id": "c1", "name": "lookAtPaper", "args": {}}]}})
        cap.client_message({"type": "paper_frame", "data": base64.b64encode(JPEG).decode(), "mimeType": "image/jpeg"})
        cap.client_message({"type": "tool_response", "id": "c1", "name": "lookAtPaper", "response": {"ok": True}})
        cap.server_payload(
            {"toolCall": {"functionCalls": [{"id": "c2", "name": "showOnBoard", "args": {"kind": "math", "content": "2x=6"}}]}}
        )
        clock.t = 4.8
        cap.server_payload({"serverContent": {"modelTurn": {"parts": [{"inlineData": {"data": "AAAA"}}]}}})
        cap.server_payload({"serverContent": {"outputTranscription": {"text": "Check step two."}}})
        cap.server_payload({"serverContent": {"turnComplete": True}})
        # Tool response lands after turnComplete: turn waits for it.
        self.assertEqual([r["type"] for r in self.records()], ["session_start", "turn"])
        cap.client_message({"type": "tool_response", "id": "c2", "name": "showOnBoard", "response": {"ok": True}})
        clock.t = 9.0
        cap.close()

        recs = self.records()
        self.assertEqual([r["type"] for r in recs], ["session_start", "turn", "turn", "session_end"])
        t1, t2, end = recs[1], recs[2], recs[3]
        self.assertEqual(t1["turn"], 1)
        self.assertEqual(t1["user"]["injected"], [{"source": "kickoff", "text": "(greet)"}])
        self.assertEqual(t1["tutor"]["text"], "Hi! What are you working on?")
        self.assertEqual(t1["t_first_audio_ms"], 500)
        self.assertEqual(t1["usage"], {"totalTokenCount": 42})
        self.assertIsNone(t1["feedback"])

        self.assertEqual(t2["turn"], 2)
        self.assertEqual(t2["user"]["text"], "Is this right?")
        self.assertEqual(t2["t_user_end_ms"], 4000)
        self.assertEqual(t2["latency_ms"], 800)
        self.assertEqual([c["name"] for c in t2["tutor"]["tool_calls"]], ["lookAtPaper", "showOnBoard"])
        self.assertEqual(t2["tutor"]["tool_calls"][1]["response"], {"ok": True})
        self.assertEqual(t2["board"][0]["content"], "2x=6")
        photo = t2["user"]["photos"][0]
        self.assertEqual(t2["tutor"]["tool_calls"][0]["photo"], photo)
        self.assertEqual((Path(self.tmp.name) / photo["file"]).read_bytes(), JPEG)

        self.assertEqual(end["turns"], 2)
        self.assertEqual(end["photos"], 1)
        self.assertEqual(end["duration_ms"], 9000)

    def test_event_is_its_own_line(self):
        self.clock.t += 2.5
        self.cap.event("paper_read", state="late", seconds=11.2)
        rec = self.records()[-1]
        self.assertEqual(rec["type"], "event")
        self.assertEqual(rec["kind"], "paper_read")
        self.assertEqual(rec["state"], "late")
        self.assertEqual(rec["seconds"], 11.2)
        self.assertEqual(rec["t_ms"], 2500)

    def test_paper_watch_photo_joins_next_turn(self):
        cap = self.cap
        cap.server_payload({"serverContent": {"turnComplete": True}})
        cap.client_message(
            {"type": "paper_update", "data": base64.b64encode(JPEG).decode(), "mimeType": "image/jpeg", "nudge": True}
        )
        cap.injected_text("(stopped writing)", source="paper_nudge")
        cap.server_payload({"serverContent": {"outputTranscription": {"text": "Check step two."}}})
        cap.server_payload({"serverContent": {"turnComplete": True}})
        cap.client_message({"type": "paper_update", "nudge": True})  # nudge with no new photo
        cap.close()
        turns = [r for r in self.records() if r["type"] == "turn"]
        photo_turn = next(t for t in turns if t["user"]["photos"])
        self.assertEqual(photo_turn["user"]["photos"][0]["source"], "paper_watch")
        self.assertEqual(photo_turn["user"]["injected"][0]["source"], "paper_nudge")
        self.assertEqual(photo_turn["tutor"]["text"], "Check step two.")
        end = self.records()[-1]
        self.assertEqual(end["photos"], 1)

    def test_camera_view_saved_beside_the_photo(self):
        cap = self.cap
        cap.client_message(
            {
                "type": "paper_update",
                "data": base64.b64encode(JPEG).decode(),
                "camera": base64.b64encode(b"raw camera").decode(),
                "mimeType": "image/jpeg",
            }
        )
        cap.client_message({"type": "paper_update", "data": base64.b64encode(JPEG).decode()})  # no camera view
        cap.close()
        photos = [p for r in self.records() if r["type"] == "turn" for p in r["user"]["photos"]]
        self.assertEqual(photos[0]["camera_file"], f"{cap.session_id}/camera-001.jpg")
        self.assertEqual((Path(self.tmp.name) / photos[0]["camera_file"]).read_bytes(), b"raw camera")
        self.assertNotIn("camera_file", photos[1])

    def test_interrupted_turn(self):
        self.cap.server_payload({"serverContent": {"outputTranscription": {"text": "So the"}}})
        self.cap.server_payload({"serverContent": {"interrupted": True}})
        self.cap.close()
        turn = self.records()[1]
        self.assertTrue(turn["interrupted"])
        self.assertEqual(turn["tutor"]["text"], "So the")

    def test_list_captures(self):
        self.cap.server_payload({"serverContent": {"turnComplete": True}})
        self.cap.close()
        [summary] = list_captures(self.tmp.name)
        self.assertEqual(summary["session_id"], self.cap.session_id)
        self.assertEqual(summary["turns"], 1)
        self.assertEqual(summary["prompt_version"], self.cap.prompt_version)


class FakeRealtimeSession:
    """Stands in for openai_realtime_session: replays one scripted turn."""

    def __init__(self) -> None:
        self.sent: list = []

    async def send_client_content(self, **kw):
        self.sent.append(("client_content", kw))

    async def send_realtime_input(self, **kw):
        self.sent.append(("realtime_input", kw))

    async def send_tool_response(self, **kw):
        self.sent.append(("tool_response", kw))

    async def receive(self):
        if any(kind == "client_content" for kind, _ in self.sent) and not getattr(self, "_done", False):
            self._done = True
            yield {"serverContent": {"outputTranscription": {"text": "Hello!"}}}
            yield {"serverContent": {"turnComplete": True}}
        else:
            import asyncio

            await asyncio.sleep(3600)


class ServerCaptureTest(unittest.TestCase):
    def setUp(self) -> None:
        from fastapi.testclient import TestClient

        from python_backend import server

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        @asynccontextmanager
        async def fake_session(**_kw):
            yield FakeRealtimeSession()

        for patch in (
            mock.patch.dict(os.environ, {"SESSION_CAPTURE_DIR": self.tmp.name}),
            mock.patch.object(server, "OPENAI_API_KEY", "test"),
            mock.patch.object(server, "openai_realtime_session", fake_session),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.client = TestClient(server.app)

    def run_session(self, query: str) -> list[dict]:
        msgs = []
        with self.client.websocket_connect(f"/ws?mode=tutor&provider=openai{query}") as ws:
            while True:
                msg = ws.receive_json()
                msgs.append(msg)
                if msg.get("payload", {}).get("serverContent", {}).get("turnComplete"):
                    break
        return msgs

    def test_no_capture_without_flag(self):
        msgs = self.run_session("")
        self.assertNotIn("capture_open", [m["type"] for m in msgs])
        self.assertEqual(list(Path(self.tmp.name).glob("*.jsonl")), [])

    def test_capture_and_download(self):
        msgs = self.run_session("&capture=1")
        opened = next(m for m in msgs if m["type"] == "capture_open")
        sid = opened["sessionId"]

        listing = self.client.get("/api/captures").json()["captures"]
        self.assertEqual(listing[0]["session_id"], sid)

        recs = [json.loads(line) for line in self.client.get(f"/api/captures/{sid}.jsonl").text.splitlines()]
        self.assertEqual(recs[0]["prompt_version"], opened["promptVersion"])
        self.assertEqual(recs[0]["provider"], "openai")
        turn = next(r for r in recs if r["type"] == "turn")
        self.assertEqual(turn["tutor"]["text"], "Hello!")
        self.assertEqual(turn["user"]["injected"][0]["source"], "kickoff")
        self.assertEqual(recs[-1]["type"], "session_end")

        z = zipfile.ZipFile(io.BytesIO(self.client.get(f"/api/captures/{sid}.zip").content))
        self.assertEqual(z.namelist(), [f"{sid}.jsonl"])

    def test_rejects_bad_ids(self):
        self.assertEqual(self.client.get("/api/captures/..%2F..%2Fetc.jsonl").status_code, 404)
        self.assertEqual(self.client.get("/api/captures/nope.zip").status_code, 404)


if __name__ == "__main__":
    unittest.main()
