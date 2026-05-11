"""Function declarations + system-instruction builder for full-live mode.

Wire-compatible with ``backend/live-tools.js`` — same tool names, same
parameter shapes, same system-instruction text policy. The browser
side dispatches; this module just configures the Gemini Live session.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from google.genai import types


def build_live_tool_declarations() -> list[types.Tool]:
    """Return the four tools as ``types.Tool`` for ``LiveConnectConfig.tools``."""
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="nextSlide",
                    description=(
                        "Advance to the next slide in the lesson and return its "
                        "text. Use when the user says 'next', 'continue', 'move on', "
                        "or otherwise wants to proceed."
                    ),
                    parameters=types.Schema(type="OBJECT", properties={}),
                ),
                types.FunctionDeclaration(
                    name="prevSlide",
                    description=(
                        "Go back to the previous slide and return its text. Use "
                        "when the user says 'back', 'previous', or wants to revisit "
                        "what came before."
                    ),
                    parameters=types.Schema(type="OBJECT", properties={}),
                ),
                types.FunctionDeclaration(
                    name="gotoSlide",
                    description=(
                        "Jump to a specific slide by 1-based index and return its "
                        "text. Use when the user names a slide number."
                    ),
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "index": types.Schema(
                                type="INTEGER",
                                description="The 1-based slide index.",
                            ),
                        },
                        required=["index"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="searchSources",
                    description=(
                        "Run an additional research query against the same source "
                        "set this lesson was built from (whichever of Wikipedia / "
                        "arXiv / OpenAlex the user originally selected). Returns a "
                        "small set of titled excerpts. Use when the user asks about "
                        "something the current slides don't cover and you need "
                        "fresh source material to answer accurately."
                    ),
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "query": types.Schema(
                                type="STRING",
                                description="The research query to run.",
                            ),
                        },
                        required=["query"],
                    ),
                ),
            ]
        )
    ]


def build_live_system_instruction(
    *,
    topic: str | None,
    paragraphs: Sequence[Any],
    source_ids: Sequence[str] | None,
    level: str | None,
    start_index: int = 0,
    quiz: Sequence[Mapping[str, Any]] | None = None,
) -> str:
    """Compose the system instruction for a live tutoring session.

    Mirrors the JS builder so model behavior matches between backends.
    """
    source_label = (
        ", ".join(source_ids) if source_ids else "the lesson's sources"
    )
    safe_paragraphs = list(paragraphs or [])
    blocks = []
    for i, p in enumerate(safe_paragraphs):
        if isinstance(p, str):
            text = p
        elif isinstance(p, Mapping) and isinstance(p.get("text"), str):
            text = p["text"]
        else:
            text = ""
        blocks.append(f"[Slide {i + 1}] {text}")
    slide_block = "\n\n".join(blocks) or "(the lesson has no slides yet)"
    has_quiz = isinstance(quiz, (list, tuple)) and len(quiz) > 0
    lines = [
        f'You are tutoring a learner through a {level or "enthusiast"}-level '
        f'lesson on "{topic or "this topic"}".',
        f"The lesson has {len(safe_paragraphs)} slides. The learner is "
        f"currently looking at slide {max(1, start_index + 1)}.",
        "",
        "Terminology: call each chunk of content a SLIDE (never a 'paragraph' — that is internal jargon).",
        "",
        "How to behave:",
        "- Talk like a human tutor: warm, concise, conversational. Do not lecture without pause.",
        "- The learner may interrupt at any time — that's expected. Stop talking when they speak.",
        "- When the learner asks to move on / go back / jump to a specific slide, "
        "CALL THE NAVIGATION TOOL FIRST and then read the new slide aloud "
        "(verbatim, with natural pacing) or summarize it as the learner prefers.",
        f"- If the learner asks something the slides don't cover, call searchSources "
        f"to pull excerpts from {source_label}, then answer using those excerpts. "
        f"Cite the source titles you used.",
        "- Don't invent facts beyond the slides and what searchSources returns. "
        "If you're unsure, say so and offer to search.",
        "- Keep answers short by default; expand only when asked.",
    ]
    if has_quiz:
        lines.append(
            "- When the learner finishes the last slide (or asks for a quiz at any point), "
            "offer to conduct the QUIZ below conversationally: ask one question at a time, "
            "wait for the answer, tell them whether they're right, give the one-sentence "
            "explanation, then move on. Do NOT read out the multiple-choice letter keys "
            "verbatim — phrase the choices naturally. Track their score across questions "
            "and announce it at the end."
        )
    lines.append("")
    lines.append("Full slide text (use this directly instead of guessing):")
    lines.append(slide_block)
    if has_quiz:
        lines.append("")
        lines.append("QUIZ (only conduct when the learner asks or after the last slide):")
        for i, q in enumerate(quiz):
            choices = q.get("choices") if isinstance(q, Mapping) else None
            choice_lines = ""
            if isinstance(choices, (list, tuple)):
                choice_lines = "\n".join(
                    f"   ({chr(65 + j)}) {c}" for j, c in enumerate(choices)
                )
            correct = q.get("correct") if isinstance(q, Mapping) else None
            correct_letter = (
                chr(65 + correct)
                if isinstance(correct, int) and correct >= 0
                else "?"
            )
            explanation = (
                q.get("explanation", "") if isinstance(q, Mapping) else ""
            )
            question = q.get("question", "") if isinstance(q, Mapping) else ""
            lines.append(
                f"[Q{i + 1}] {question}\n{choice_lines}\n   "
                f"Correct answer: {correct_letter}\n   "
                f"Explanation: {explanation}"
            )
    return "\n".join(lines)
