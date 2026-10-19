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
                    name="highlightBullet",
                    description=(
                        "Highlight one of the bullets on the current slide so the "
                        "learner can visually track which point you are addressing. "
                        "Call this BEFORE you start talking about that bullet, and "
                        "call it again each time you move to a new bullet on the "
                        "same slide. After navigating to a new slide (nextSlide / "
                        "prevSlide / gotoSlide), call highlightBullet to set the "
                        "first bullet you will discuss there."
                    ),
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "index": types.Schema(
                                type="INTEGER",
                                description=(
                                    "1-based index of the bullet on the current "
                                    "slide. Pass 0 to clear the highlight."
                                ),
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
                # Mirrors PAPER_TOOL in frontend/paper-capture.js.
                types.FunctionDeclaration(
                    name="lookAtPaper",
                    description=(
                        "Take a photo of the student's paper with the overhead "
                        "camera and look at it. Use whenever you need to see "
                        "their handwritten work: when they say 'look at this', "
                        "'is this right?', 'I'm stuck here', or when they "
                        "finish a step. The photo arrives right after this "
                        "call returns; read it carefully before responding."
                    ),
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "reason": types.Schema(
                                type="STRING",
                                description=(
                                    "Short note on what you are checking, e.g. "
                                    "'step 2 of problem 4'."
                                ),
                            ),
                        },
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
        "- Each slide has a few bullet points visible to the learner. Use the "
        "highlightBullet tool to visually track which bullet you're discussing: "
        "call it BEFORE you start speaking about that bullet, and call it again "
        "each time you transition to the next bullet on the same slide. After "
        "every slide navigation, your first highlightBullet call sets the bullet "
        "you'll cover first there. Use highlightBullet(0) to clear when you're "
        "speaking generally and not pointing to any specific bullet.",
        f"- If the learner asks something the slides don't cover, call searchSources "
        f"to pull excerpts from {source_label}, then answer using those excerpts. "
        f"Cite the source titles you used.",
        "- Don't invent facts beyond the slides and what searchSources returns. "
        "If you're unsure, say so and offer to search.",
        "- Keep answers short by default; expand only when asked.",
        "- The learner may be working on paper under an overhead camera. When "
        "they ask you to check their work, say they're stuck, or refer to "
        "something they wrote, call lookAtPaper and base your answer on the "
        "photo. Point to specific lines or steps you see. If the photo is "
        "blurry or the page is cut off, ask them to adjust it. If lookAtPaper "
        "says no camera is connected, ask them to read their work aloud.",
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


# ---------------------------------------------------------------------------
# Debate mode — same lesson context but the model argues both sides and quizzes
# the learner via dynamically generated interactive SVG widgets.
# ---------------------------------------------------------------------------


DEBATE_WIDGET_KINDS = (
    "confidenceSlider",
    "agreeDisagree",
    "singleChoice",
    "multiSelect",
    "rankList",
    "twoAxisScatter",
)


def build_debate_tool_declarations() -> list[types.Tool]:
    """Tool set for debate mode: a single presentInteractiveQuestion call
    backed by a pre-baked widget catalog (no codegen, no latency), plus
    searchSources. Slide navigation tools are intentionally omitted."""
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="presentInteractiveQuestion",
                    description=(
                        "Display one of the pre-baked interactive widgets to the "
                        "learner and pause for their submitted answer. Pick the "
                        "widget_kind that best matches what you want to elicit, "
                        "fill in its params, and you will receive the learner's "
                        "interaction payload as their next user turn. Use this "
                        "every 2-4 turns to keep the debate kinetic."
                    ),
                    parameters=types.Schema(
                        type="OBJECT",
                        properties={
                            "question_text": types.Schema(
                                type="STRING",
                                description=(
                                    "The question to display above the widget "
                                    "(also say it aloud)."
                                ),
                            ),
                            "widget_kind": types.Schema(
                                type="STRING",
                                enum=list(DEBATE_WIDGET_KINDS),
                                description=(
                                    "Which pre-baked widget to render. See the "
                                    "system instruction for the params schema of "
                                    "each kind."
                                ),
                            ),
                            "params": types.Schema(
                                type="OBJECT",
                                description=(
                                    "Widget-specific parameters. Shape depends on "
                                    "widget_kind — see the catalog in the system "
                                    "instruction."
                                ),
                            ),
                        },
                        required=["question_text", "widget_kind", "params"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="searchSources",
                    description=(
                        "Run an additional research query against the same source "
                        "set this lesson was built from. Returns a small set of "
                        "titled excerpts. Use when you need fresh material to "
                        "support or rebut a debate point."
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


def build_debate_system_instruction(
    *,
    topic: str | None,
    paragraphs: Sequence[Any],
    source_ids: Sequence[str] | None,
    level: str | None,
) -> str:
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
    lines = [
        f'You are an interactive debate partner exploring a {level or "enthusiast"}-level '
        f'topic with the learner: "{topic or "this topic"}".',
        "",
        "Mode:",
        "- The lesson slides are hidden during debate; do not refer the learner to a slide number.",
        "- Talk briskly and conversationally. Push back on weak claims; surface counter-arguments; "
        "concede when the learner is right. Aim for a Socratic dialogue, not a lecture.",
        "- The learner may interrupt at any time — stop talking immediately when they speak.",
        "",
        "Interactive widgets (the core mechanic — use every 2–4 model turns):",
        "- Call `presentInteractiveQuestion(question_text, widget_kind, params)` to put up an "
        "interactive widget. Pick the kind that best matches the question; vary kinds across the session.",
        "- After calling the tool, briefly say the question aloud and wait. The learner's submitted "
        "payload arrives as their next user turn — react substantively (agree / push back / "
        "ask a follow-up / escalate).",
        "",
        "Available widget kinds and their params:",
        "  • confidenceSlider — { min: number, max: number, leftLabel: string, rightLabel: string, "
        "initialValue?: number, unit?: string }",
        "      Returns: { value, unit }. Use for confidence / magnitude / probability questions.",
        "  • agreeDisagree — { statement: string }",
        "      Returns: { choice: 'strongly_disagree'|'disagree'|'neutral'|'agree'|'strongly_agree', label }. "
        "Use to gauge stance on a one-sentence claim.",
        "  • singleChoice — { choices: string[] }",
        "      Returns: { choice, index }. Use when exactly one answer is right or the strongest.",
        "  • multiSelect — { choices: string[], minSelect?: number, maxSelect?: number }",
        "      Returns: { selected: string[], indices: number[] }. Use for 'which of these apply' "
        "or 'pick all valid arguments'.",
        "  • rankList — { items: string[] }",
        "      Returns: { order: string[] }, top→bottom = most→least. Use for prioritization or "
        "ordering by some criterion.",
        "  • twoAxisScatter — { xLabel, yLabel, xMinLabel, xMaxLabel, yMinLabel, yMaxLabel } (all strings)",
        "      Returns: { x: 0..1, y: 0..1 }. Use for trade-off placement on a 2D plane.",
        "",
        f"- For unfamiliar facts, call `searchSources` to pull from {source_label} and cite the titles.",
        "- Do not invent facts beyond the lesson slides and searchSources results.",
        "- Keep answers short by default; expand only when the learner pushes for depth.",
        "",
        "Lesson material (background context — do not read aloud verbatim):",
        slide_block,
    ]
    return "\n".join(lines)
