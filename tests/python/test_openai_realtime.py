"""Unit tests for the OpenAI Realtime adapter (no network).

Run with:  python3 -m unittest discover -s tests/python
"""
from __future__ import annotations

import array
import asyncio
import base64
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from python_backend.live_tools import (  # noqa: E402
    build_debate_tool_declarations,
    build_live_tool_declarations,
)
from python_backend.openai_realtime import (  # noqa: E402
    OpenAIRealtimeSession,
    gemini_tools_to_openai,
    resample_pcm16,
    translate_event,
)


class FakeWs:
    def __init__(self, incoming: list[dict] | None = None) -> None:
        self.sent: list[dict] = []
        self._incoming = [json.dumps(e) for e in (incoming or [])]

    async def send(self, raw: str) -> None:
        self.sent.append(json.loads(raw))

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self._incoming:
            raise StopAsyncIteration
        return self._incoming.pop(0)


def run(coro):
    return asyncio.run(coro)


class ResampleTests(unittest.TestCase):
    def test_16k_to_24k_length_and_values(self):
        src = array.array("h", [0, 300, 600, 900]).tobytes()
        out = array.array("h")
        out.frombytes(resample_pcm16(src))
        self.assertEqual(len(out), 6)
        self.assertEqual(list(out), [0, 200, 400, 600, 800, 900])

    def test_empty_and_odd_bytes(self):
        self.assertEqual(resample_pcm16(b""), b"")
        self.assertEqual(resample_pcm16(b"\x01"), b"")


class ToolConversionTests(unittest.TestCase):
    def test_live_tools(self):
        tools = gemini_tools_to_openai(build_live_tool_declarations())
        names = [t["name"] for t in tools]
        self.assertIn("nextSlide", names)
        goto = next(t for t in tools if t["name"] == "gotoSlide")
        self.assertEqual(goto["type"], "function")
        self.assertEqual(goto["parameters"]["type"], "object")
        self.assertEqual(goto["parameters"]["properties"]["index"]["type"], "integer")
        self.assertEqual(goto["parameters"]["required"], ["index"])

    def test_debate_tools(self):
        tools = gemini_tools_to_openai(build_debate_tool_declarations())
        q = next(t for t in tools if t["name"] == "presentInteractiveQuestion")
        self.assertEqual(q["parameters"]["properties"]["params"]["type"], "object")
        self.assertTrue(q["parameters"]["properties"]["widget_kind"]["enum"])


class TranslateTests(unittest.TestCase):
    def test_audio_ga_and_beta_names(self):
        for t in ("response.output_audio.delta", "response.audio.delta"):
            [p] = translate_event({"type": t, "delta": "AAAA"})
            part = p["serverContent"]["modelTurn"]["parts"][0]
            self.assertEqual(part["inlineData"]["data"], "AAAA")

    def test_transcripts_interrupt_and_tool_call(self):
        [p] = translate_event({"type": "response.output_audio_transcript.delta", "delta": "hi"})
        self.assertEqual(p["serverContent"]["outputTranscription"]["text"], "hi")
        [p] = translate_event(
            {"type": "conversation.item.input_audio_transcription.completed", "transcript": " next "}
        )
        self.assertEqual(p["serverContent"]["inputTranscription"]["text"], "next")
        [p] = translate_event({"type": "input_audio_buffer.speech_started"})
        self.assertTrue(p["serverContent"]["interrupted"])
        [p] = translate_event(
            {
                "type": "response.function_call_arguments.done",
                "call_id": "c1",
                "name": "gotoSlide",
                "arguments": '{"index": 3}',
            }
        )
        self.assertEqual(
            p["toolCall"]["functionCalls"][0], {"id": "c1", "name": "gotoSlide", "args": {"index": 3}}
        )

    def test_unknown_event_ignored(self):
        self.assertEqual(translate_event({"type": "rate_limits.updated"}), [])


class SessionTests(unittest.TestCase):
    def test_text_turn_creates_item_and_response(self):
        ws = FakeWs()
        s = OpenAIRealtimeSession(ws)
        run(s.send_client_content(turns={"role": "user", "parts": [{"text": "hello"}]}))
        self.assertEqual([e["type"] for e in ws.sent], ["conversation.item.create", "response.create"])
        self.assertEqual(ws.sent[0]["item"]["content"][0]["text"], "hello")

    def test_audio_is_upsampled(self):
        ws = FakeWs()
        s = OpenAIRealtimeSession(ws)
        run(s.send_realtime_input(audio={"data": bytes(640), "mime_type": "audio/pcm;rate=16000"}))
        self.assertEqual(ws.sent[0]["type"], "input_audio_buffer.append")
        self.assertEqual(len(base64.b64decode(ws.sent[0]["audio"])), 960)

    def test_tool_outputs_wait_for_all_calls_then_one_response(self):
        ws = FakeWs(
            [
                {"type": "response.created"},
                {"type": "response.function_call_arguments.done", "call_id": "a", "name": "x", "arguments": "{}"},
                {"type": "response.function_call_arguments.done", "call_id": "b", "name": "y", "arguments": "{}"},
                {"type": "response.done"},
            ]
        )
        s = OpenAIRealtimeSession(ws)

        async def go():
            async for _ in s.receive():
                pass
            await s.send_tool_response(function_responses=[{"id": "a", "response": {"ok": True}}])
            await s.send_tool_response(function_responses=[{"id": "b", "response": {"ok": True}}])

        run(go())
        types = [e["type"] for e in ws.sent]
        self.assertEqual(types.count("response.create"), 1)
        self.assertEqual(types[-1], "response.create")

    def test_response_deferred_while_active(self):
        ws = FakeWs([{"type": "response.created"}, {"type": "response.done"}])
        s = OpenAIRealtimeSession(ws)

        async def go():
            it = s.receive()
            # Simulate a response being in flight when a text turn arrives.
            s._response_active = True
            await s.send_client_content(turns={"role": "user", "parts": [{"text": "q"}]})
            self.assertNotIn("response.create", [e["type"] for e in ws.sent])
            async for _ in it:
                pass

        run(go())
        self.assertEqual([e["type"] for e in ws.sent][-1], "response.create")

    def test_paper_frame_sent_as_image_after_tool_output(self):
        ws = FakeWs()
        s = OpenAIRealtimeSession(ws)
        run(s.send_realtime_input(video={"data": b"\xff\xd8jpeg", "mime_type": "image/jpeg"}))
        self.assertEqual(ws.sent, [])
        run(s.send_tool_response(function_responses=[{"id": "p1", "response": {"ok": True}}]))
        self.assertEqual(
            [e["type"] for e in ws.sent],
            ["conversation.item.create", "conversation.item.create", "response.create"],
        )
        self.assertEqual(ws.sent[0]["item"]["type"], "function_call_output")
        image = ws.sent[1]["item"]["content"][0]
        self.assertEqual(image["type"], "input_image")
        self.assertEqual(image["image_url"], "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8jpeg").decode())
        run(s.send_tool_response(function_responses=[{"id": "x", "response": {}}]))
        self.assertNotIn("input_image", json.dumps(ws.sent[3:]))

    def test_add_image_adds_photo_without_response(self):
        ws = FakeWs()
        s = OpenAIRealtimeSession(ws)
        run(s.add_image(b"\xff\xd8jpeg", "image/jpeg"))
        self.assertEqual([e["type"] for e in ws.sent], ["conversation.item.create"])
        image = ws.sent[0]["item"]["content"][0]
        self.assertEqual(image["type"], "input_image")
        self.assertTrue(image["image_url"].startswith("data:image/jpeg;base64,"))
        # It is not held for the next tool response.
        run(s.send_tool_response(function_responses=[{"id": "x", "response": {}}]))
        self.assertNotIn("input_image", json.dumps(ws.sent[1:]))

    def test_live_tools_include_look_at_paper(self):
        names = [t["name"] for t in gemini_tools_to_openai(build_live_tool_declarations())]
        self.assertIn("lookAtPaper", names)

    def test_error_event_raises_except_active_response_race(self):
        ws = FakeWs(
            [
                {"type": "error", "error": {"code": "conversation_already_has_active_response"}},
                {"type": "error", "error": {"message": "bad key"}},
            ]
        )
        s = OpenAIRealtimeSession(ws)

        async def go():
            async for _ in s.receive():
                pass

        with self.assertRaisesRegex(RuntimeError, "bad key"):
            run(go())


class SilenceGateTest(unittest.TestCase):
    def test_audio_stream_end_is_a_noop(self):
        ws = FakeWs()
        session = OpenAIRealtimeSession(ws)
        run(session.send_realtime_input(audio_stream_end=True))
        self.assertEqual(ws.sent, [])

    def test_gemini_live_compression_config(self):
        from python_backend.agent import live_context_compression

        cfg = live_context_compression()
        self.assertGreater(cfg.trigger_tokens, cfg.sliding_window.target_tokens)


if __name__ == "__main__":
    unittest.main()


class AudioInputConfigTests(unittest.TestCase):
    def test_noise_resistant_turn_detection(self):
        from python_backend.openai_realtime import openai_audio_input_config

        cfg = openai_audio_input_config()
        self.assertEqual(cfg["turn_detection"]["type"], "server_vad")
        self.assertGreater(cfg["turn_detection"]["threshold"], 0.5)
        self.assertEqual(cfg["noise_reduction"], {"type": "near_field"})
