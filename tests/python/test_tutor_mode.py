"""Blackboard tutor tool declarations stay in sync with frontend/board.js."""
import unittest

from python_backend.openai_realtime import gemini_tools_to_openai
from python_backend.tutor_mode import (
    build_tutor_system_instruction,
    build_tutor_tool_declarations,
)


class TutorModeTest(unittest.TestCase):
    def test_tools(self):
        names = [fd.name for fd in build_tutor_tool_declarations()[0].function_declarations]
        self.assertEqual(names, ["lookAtPaper", "showOnBoard", "clearBoard"])

    def test_openai_conversion(self):
        tools = gemini_tools_to_openai(build_tutor_tool_declarations())
        board = next(t for t in tools if t["name"] == "showOnBoard")
        self.assertEqual(board["parameters"]["properties"]["kind"]["enum"], ["text", "math", "svg"])

    def test_instruction_mentions_tools(self):
        text = build_tutor_system_instruction()
        for name in ("lookAtPaper", "showOnBoard"):
            self.assertIn(name, text)


if __name__ == "__main__":
    unittest.main()
