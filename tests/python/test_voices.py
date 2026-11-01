"""Voice menu: which voices each provider offers and how a pick is applied."""
from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace
from unittest import mock

from python_backend import agent as agent_mod
from python_backend.voices import (
    DEFAULT_OPENAI_VOICE,
    GEMINI_VOICES,
    OPENAI_VOICES,
    pick_voice,
    voice_catalog,
)


class PickVoiceTest(unittest.TestCase):
    def test_known_voice_is_used_in_its_canonical_spelling(self):
        self.assertEqual(pick_voice("gemini", "kore"), "Kore")
        self.assertEqual(pick_voice("openai", "Cedar"), "cedar")

    def test_unknown_or_other_providers_voice_falls_back_to_default(self):
        self.assertEqual(pick_voice("openai", "Kore"), DEFAULT_OPENAI_VOICE)
        self.assertEqual(pick_voice("openai", ""), DEFAULT_OPENAI_VOICE)
        self.assertIsNone(pick_voice("gemini", "marin"))
        self.assertIsNone(pick_voice("gemini", None))

    def test_catalog_lists_both_providers(self):
        cat = voice_catalog()
        self.assertEqual(cat["gemini"]["voices"], GEMINI_VOICES)
        self.assertEqual(cat["openai"]["voices"], OPENAI_VOICES)
        ids = [v["id"] for v in GEMINI_VOICES + OPENAI_VOICES]
        self.assertEqual(len(ids), len(set(ids)))


class TutorSessionVoiceTest(unittest.TestCase):
    def _run(self, voice, refuse_voice=False):
        seen = []

        class FakeSession:
            async def aclose(self):
                pass

        async def fake_open(connect):
            config = connect(None)
            sc = config.speech_config
            name = sc.voice_config.prebuilt_voice_config.voice_name if sc else None
            seen.append(name)
            if refuse_voice and name:
                raise RuntimeError("unknown voice")
            return FakeSession()

        a = agent_mod.LessonAgent("test-key")
        a.client = SimpleNamespace(
            aio=SimpleNamespace(live=SimpleNamespace(connect=lambda *, model, config: config))
        )

        async def run():
            async with a.tutor_session(voice=voice):
                pass

        with mock.patch.object(agent_mod, "open_resumable", fake_open):
            asyncio.run(run())
        return seen

    def test_voice_goes_into_speech_config(self):
        self.assertEqual(self._run("Kore"), ["Kore"])
        self.assertEqual(self._run(None), [None])

    def test_refused_voice_falls_back_to_default(self):
        with self.assertLogs(agent_mod.log, "WARNING"):
            self.assertEqual(self._run("Kore", refuse_voice=True), ["Kore", None])


if __name__ == "__main__":
    unittest.main()
