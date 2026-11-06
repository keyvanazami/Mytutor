"""python_backend/settings.py lists every environment variable the back
end reads, and its helpers parse values the way the modules expect."""
from __future__ import annotations

import os
import re
import unittest
from pathlib import Path
from unittest import mock

from python_backend import settings

BACKEND = Path(__file__).resolve().parents[2] / "python_backend"
READ = re.compile(r'(?:environ\.get|getenv|env_flag|env_num|env_str|environ\[)\(?\s*"([A-Z][A-Z0-9_]+)"')


def names_read() -> set[str]:
    found: set[str] = set()
    for path in BACKEND.rglob("*.py"):
        if path.name == "settings.py":
            continue
        found |= set(READ.findall(path.read_text(encoding="utf-8")))
    return found


class SettingsTableTest(unittest.TestCase):
    def test_every_variable_read_is_listed(self):
        listed = {s.name for s in settings.SETTINGS}
        missing = names_read() - listed
        self.assertFalse(missing, f"add these to settings.SETTINGS: {sorted(missing)}")

    def test_every_listed_variable_is_read(self):
        stale = {s.name for s in settings.SETTINGS} - names_read()
        self.assertFalse(stale, f"no module reads these any more: {sorted(stale)}")

    def test_secrets_are_not_shown(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "abc123"}):
            values = {name: value for name, value, _ in settings.effective()}
        self.assertEqual(values["GEMINI_API_KEY"], "set")


class HelpersTest(unittest.TestCase):
    def test_flag(self):
        with mock.patch.dict(os.environ, {"X_FLAG": "off"}):
            self.assertFalse(settings.env_flag("X_FLAG"))
        with mock.patch.dict(os.environ, {"X_FLAG": "1"}):
            self.assertTrue(settings.env_flag("X_FLAG", False))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(settings.env_flag("X_FLAG"))
            self.assertFalse(settings.env_flag("X_FLAG", False))

    def test_num_falls_back_on_junk(self):
        with mock.patch.dict(os.environ, {"X_NUM": "abc"}):
            self.assertEqual(settings.env_num("X_NUM", 4), 4)
        with mock.patch.dict(os.environ, {"X_NUM": "2.5"}):
            self.assertEqual(settings.env_num("X_NUM", 4), 2.5)


if __name__ == "__main__":
    unittest.main()
