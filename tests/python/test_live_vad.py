"""Gemini Live voice activity settings (no network).

Run with:  python3 -m unittest discover -s tests/python
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    from google.genai import types

    from python_backend.agent import live_activity_detection
except ImportError:  # google-genai not installed
    types = None


@unittest.skipIf(types is None, "google-genai not installed")
class LiveActivityDetectionTests(unittest.TestCase):
    def test_defaults_resist_background_noise(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GEMINI_VAD_START_SENSITIVITY", None)
            os.environ.pop("GEMINI_VAD_PREFIX_MS", None)
            vad = live_activity_detection()
        self.assertFalse(vad.disabled)
        self.assertEqual(vad.start_of_speech_sensitivity, types.StartSensitivity.START_SENSITIVITY_LOW)
        self.assertEqual(vad.prefix_padding_ms, 200)
        self.assertIsNone(vad.end_of_speech_sensitivity)

    def test_env_can_restore_sdk_defaults(self):
        env = {"GEMINI_VAD_START_SENSITIVITY": "default", "GEMINI_VAD_PREFIX_MS": "0"}
        with mock.patch.dict(os.environ, env):
            vad = live_activity_detection()
        self.assertIsNone(vad.start_of_speech_sensitivity)
        self.assertIsNone(vad.prefix_padding_ms)


if __name__ == "__main__":
    unittest.main()
