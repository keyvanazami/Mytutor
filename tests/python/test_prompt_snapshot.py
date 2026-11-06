"""Guards what the live tutor is told: its system instruction and tool
declarations, with and without animations.

A refactor that only moves code must leave these byte-identical. When a
prompt change is intended, rewrite the saved copy with

    PROMPT_UPDATE=1 python -m unittest tests/python/test_prompt_snapshot.py

and read the diff of tests/python/fixtures/tutor-prompt*.txt before
committing it.
"""
from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
from unittest import mock

from python_backend import tutor_mode

FIXTURES = Path(__file__).parent / "fixtures"
UPDATE = os.environ.get("PROMPT_UPDATE") == "1"
# Which library animations are rendered differs per machine, so the
# snapshot uses a fixed list.
READY = ["Slope of a line", "Chain rule"]


def render(animations: bool) -> str:
    with mock.patch.object(tutor_mode, "_ready_topics", return_value=READY):
        instruction = tutor_mode.build_tutor_system_instruction(animations=animations)
    tools = [
        fd.model_dump(mode="json", exclude_none=True)
        for t in tutor_mode.build_tutor_tool_declarations(animations=animations)
        for fd in t.function_declarations or []
    ]
    return (
        "=== system instruction ===\n"
        + instruction
        + "\n\n=== tools ===\n"
        + json.dumps(tools, indent=2, sort_keys=True)
        + "\n"
    )


class PromptSnapshotTest(unittest.TestCase):
    def check(self, animations: bool) -> None:
        path = FIXTURES / ("tutor-prompt-animations.txt" if animations else "tutor-prompt.txt")
        text = render(animations)
        if UPDATE or not path.exists():
            path.write_text(text, encoding="utf-8")
        self.assertEqual(
            path.read_text(encoding="utf-8"),
            text,
            f"The tutor prompt changed. If intended, rerun with PROMPT_UPDATE=1 and review {path.name}.",
        )

    def test_without_animations(self) -> None:
        self.check(False)

    def test_with_animations(self) -> None:
        self.check(True)


if __name__ == "__main__":
    unittest.main()
