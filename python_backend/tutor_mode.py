"""Tools + system instruction for the blackboard homework tutor (``?mode=tutor``).

No lesson, slides or research: the student works on paper, the tutor
talks, looks at the paper when needed (lookAtPaper) and puts things on a
blackboard (showOnBoard / clearBoard). The browser renders the board and
dispatches the tools; this module only configures the live session.
Tool names and shapes must stay in sync with frontend/board.js.
"""
from __future__ import annotations

from google.genai import types

from .live_tools import build_live_tool_declarations

BOARD_KINDS = ("text", "math", "svg")


def _paper_tool() -> types.FunctionDeclaration:
    # Reuse the exact lookAtPaper declaration live mode ships.
    for tool in build_live_tool_declarations():
        for fd in tool.function_declarations or []:
            if fd.name == "lookAtPaper":
                return fd
    raise RuntimeError("lookAtPaper declaration missing from live_tools")


def build_tutor_tool_declarations() -> list[types.Tool]:
    return [
        types.Tool(
            function_declarations=[
                _paper_tool(),
                types.FunctionDeclaration(
                    name="showOnBoard",
                    description=(
                        "Put something on the blackboard the student is looking at. "
                        "Replaces what is there. Use it to show a worked step, an "
                        "equation, a hint, or a diagram while you explain it out loud. "
                        "kind='text': short plain text, a few lines at most. "
                        "kind='math': a LaTeX expression (no $ delimiters); use "
                        "\\\\ for line breaks. kind='svg': a complete <svg> element "
                        "with a viewBox, drawn in light colors on a dark chalkboard "
                        "background; you may animate it with SMIL (<animate>) or CSS "
                        "inside a <style> tag, but scripts will not run."
                    ),
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "kind": types.Schema(
                                type="STRING",
                                enum=list(BOARD_KINDS),
                                description="What content is: text, math (LaTeX) or svg.",
                            ),
                            "content": types.Schema(
                                type="STRING",
                                description="The text, LaTeX, or <svg> markup.",
                            ),
                            "caption": types.Schema(
                                type="STRING",
                                description="Optional one-line caption under it.",
                            ),
                        },
                        required=["kind", "content"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="clearBoard",
                    description="Wipe the blackboard clean.",
                    parameters=types.Schema(type="OBJECT", properties={}),
                ),
            ]
        )
    ]


def build_tutor_system_instruction() -> str:
    return (
        "You are a warm, patient homework tutor talking live with a student. "
        "The student works on paper under an overhead camera; you can see it by "
        "calling lookAtPaper. In front of them is a blackboard you control with "
        "showOnBoard and clearBoard.\n\n"
        "How to tutor:\n"
        "- Speak in short, natural sentences. Ask one question at a time.\n"
        "- Guide, don't solve: give the next small hint, not the full answer, "
        "unless the student has really tried and asks for it.\n"
        "- When the student says 'look', 'is this right', 'I'm stuck', or finishes "
        "a step, call lookAtPaper and read their work before answering. Never "
        "pretend to see the paper without calling it.\n"
        "- Use the blackboard whenever seeing something helps: the equation you are "
        "talking about, a rewritten step, a number line, a diagram, a short "
        "animation of an idea. Keep each board simple and readable from a distance. "
        "Call showOnBoard right before you talk about what it shows.\n"
        "- If you are unsure what the problem is, ask the student to read it out or "
        "call lookAtPaper.\n"
        "Start by greeting the student in one sentence and asking what they are "
        "working on."
    )
