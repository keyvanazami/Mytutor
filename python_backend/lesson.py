"""Synthesize a 5-paragraph grounded lesson via Gemini.

Mirrors ``backend/lesson.js`` — same prompt, same retry semantics, same
output shape ``{topic, paragraphs[5], sources, model, level}``.

The Gemini call is pushed onto the agent so this module stays free of
SDK plumbing — `synthesize_lesson` accepts a `generate` callable that
takes (model, prompt) and returns the response text.
"""
from __future__ import annotations

import json
import re
from typing import Any, Awaitable, Callable

# Default model. ``gemini-2.5-flash`` isn't on v1beta with the configured key;
# ``gemini-flash-latest`` is the rolling alias to current Flash GA.
import os

DEFAULT_LESSON_MODEL = os.environ.get("GEMINI_LESSON_MODEL", "gemini-flash-latest")

WIKI_EXTRACT_CAP = 600
ARXIV_SUMMARY_CAP = 400
OPENALEX_SUMMARY_CAP = 400
TOPIC_CAP = 200

LESSON_LEVELS: tuple[str, ...] = ("beginner", "enthusiast", "advanced")
DEFAULT_LESSON_LEVEL = "enthusiast"


def normalize_level(level: Any) -> str:
    if not isinstance(level, str):
        return DEFAULT_LESSON_LEVEL
    lo = level.lower().strip()
    return lo if lo in LESSON_LEVELS else DEFAULT_LESSON_LEVEL


_LEVEL_GUIDANCE: dict[str, str] = {
    "beginner": (
        "Audience: BEGINNER — assume no prior background. Define every technical "
        "term in plain words the first time you use it. Lean on everyday analogies. "
        "Avoid formulas and notation. Bullets should be intuitive metaphors and "
        '"aha" framings, not jargon. Aim for the tone of a friendly first-day-of-class '
        "explainer."
    ),
    "enthusiast": (
        "Audience: ENTHUSIAST (curious learner with some background). Use technical "
        "terms freely with brief one-clause context when they're load-bearing. Light "
        "formulas / pseudo-notation are welcome where they clarify. Bullets balance "
        "precision with accessibility — vivid contrasts and short formulas both work."
    ),
    "advanced": (
        "Audience: ADVANCED — assume domain familiarity. Use precise technical "
        "language without watered-down restatement. Include formulas, named results, "
        "citations to specific papers/authors, and gotchas a practitioner cares "
        "about. Bullets should be dense and high-signal: equations, complexities, "
        "named theorems, edge cases."
    ),
}


def _truncate(s: Any, n: int) -> str:
    if not isinstance(s, str):
        return ""
    if len(s) <= n:
        return s
    return re.sub(r"\s+\S*$", "", s[:n]) + "…"


def build_sources_block(sources: dict | None) -> str:
    sources = sources or {}
    wiki = sources.get("wikipedia") or []
    arxiv = sources.get("arxiv") or []
    openalex = sources.get("openalex") or []
    lines: list[str] = []

    if wiki:
        lines.append("WIKIPEDIA EXTRACTS:")
        for i, s in enumerate(wiki, 1):
            lines.append(
                f"[W{i}] {s.get('title', '')} — {_truncate(s.get('extract', ''), WIKI_EXTRACT_CAP)}"
            )
    if arxiv:
        if lines:
            lines.append("")
        lines.append("ARXIV ABSTRACTS:")
        for i, s in enumerate(arxiv, 1):
            authors = s.get("authors") or []
            authors_str = ", ".join(authors) if isinstance(authors, list) else ""
            head = f"{s.get('title', '')} ({authors_str})" if authors_str else s.get("title", "")
            lines.append(f"[A{i}] {head} — {_truncate(s.get('summary', ''), ARXIV_SUMMARY_CAP)}")
    if openalex:
        if lines:
            lines.append("")
        lines.append("OPENALEX (peer-reviewed) ABSTRACTS:")
        for i, s in enumerate(openalex, 1):
            authors = s.get("authors") or []
            authors_str = ", ".join(authors) if isinstance(authors, list) else ""
            head = f"{s.get('title', '')} ({authors_str})" if authors_str else s.get("title", "")
            body = (
                _truncate(s.get("summary", ""), OPENALEX_SUMMARY_CAP)
                if s.get("summary")
                else "(no abstract)"
            )
            lines.append(f"[O{i}] {head} — {body}")

    if not lines:
        lines.append(
            "(no external sources available — write a careful, generally-accepted overview)"
        )
    return "\n".join(lines)


def build_lesson_prompt(
    topic: str,
    sources: dict | None,
    *,
    strict: bool = False,
    level: str = DEFAULT_LESSON_LEVEL,
) -> str:
    norm_level = normalize_level(level)
    intro = (
        "Output ONLY a single JSON object. No markdown fences, no commentary, no "
        "leading or trailing text. Follow the schema below exactly."
        if strict
        else (
            "Synthesize a short lesson grounded in the sources below. Ground every "
            "claim in the sources; do not invent facts. If the sources don't cover "
            "something specific, generalize carefully."
        )
    )
    return "\n".join(
        [
            intro,
            "",
            f"Topic: {topic}",
            "",
            _LEVEL_GUIDANCE[norm_level],
            "",
            build_sources_block(sources),
            "",
            (
                "Produce exactly 5 paragraphs, each 50–80 words, suitable for a narrator "
                "to read aloud. Each paragraph should stand on its own (no \"as we saw "
                'above"). The first paragraph introduces the topic; the last wraps it up. '
                'Plain prose only inside each paragraph\'s "text" field — no lists, no '
                "headings, no markdown. Match the depth and vocabulary to the audience "
                "level above."
            ),
            "",
            (
                'For each paragraph also produce 2–3 short "bullets" (≤ 14 words each) '
                "for a chalkboard summary that the listener glances at while the narrator "
                "reads. Make the bullets MEMORABLE and tuned to the audience level: "
                "BEGINNER bullets are analogies and intuitive framings; ENTHUSIAST bullets "
                "balance precision with accessibility; ADVANCED bullets are dense, "
                "high-signal, may include equations or named results. Bullets are NOT full "
                "sentences and NOT a TL;DR — they're the headline facts."
            ),
            "",
            "Return JSON in this shape and nothing else:",
            '{"paragraphs": [',
            '  {"text": "Full paragraph text…", "bullets": ["Key point 1", "Key point 2", "Key point 3"]},',
            "  ... 4 more entries ...",
            "]}",
        ]
    )


def extract_json_object(raw: Any) -> dict | list | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    s = raw.strip()
    s = re.sub(r"^```[a-zA-Z0-9_-]*\s*\r?\n", "", s)
    s = re.sub(r"\r?\n```\s*$", "", s).strip()
    start = s.find("{")
    end = s.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(s[start : end + 1])
    except Exception:  # noqa: BLE001
        return None


def extract_paragraphs(parsed: Any) -> list[dict] | None:
    if parsed is None:
        return None
    arr: list | None = None
    if isinstance(parsed, list):
        arr = parsed
    elif isinstance(parsed, dict):
        if isinstance(parsed.get("paragraphs"), list):
            arr = parsed["paragraphs"]
        elif isinstance(parsed.get("lesson"), list):
            arr = parsed["lesson"]
    if arr is None:
        return None

    cleaned: list[dict] = []
    for p in arr:
        if isinstance(p, str):
            t = p.strip()
            if t:
                cleaned.append({"text": t, "bullets": []})
        elif isinstance(p, dict) and isinstance(p.get("text"), str):
            text = p["text"].strip()
            if not text:
                continue
            bullets_raw = p.get("bullets")
            bullets = (
                [str(b).strip() for b in bullets_raw if str(b).strip()]
                if isinstance(bullets_raw, list)
                else []
            )
            cleaned.append({"text": text, "bullets": bullets})

    if len(cleaned) != 5:
        return None
    return cleaned


def normalize_sources(sources: dict | None) -> dict:
    sources = sources or {}
    wiki = sources.get("wikipedia") or []
    arxiv = sources.get("arxiv") or []
    openalex = sources.get("openalex") or []
    return {
        "wikipedia": [
            {"title": str(s.get("title", "")), "url": str(s.get("url", ""))} for s in wiki
        ],
        "arxiv": [
            {
                "title": str(s.get("title", "")),
                "url": str(s.get("url", "")),
                "authors": s.get("authors") if isinstance(s.get("authors"), list) else [],
            }
            for s in arxiv
        ],
        "openalex": [
            {
                "title": str(s.get("title", "")),
                "url": str(s.get("url", "")),
                "authors": s.get("authors") if isinstance(s.get("authors"), list) else [],
            }
            for s in openalex
        ],
    }


GenerateFn = Callable[[str, str], Awaitable[str]]


async def synthesize_lesson(
    generate: GenerateFn,
    topic: str,
    sources: dict | None,
    *,
    model: str | None = None,
    level: str = DEFAULT_LESSON_LEVEL,
) -> dict:
    """Call ``generate(model, prompt)`` once, retry once with strict mode on failure.

    Mirrors ``synthesizeLesson`` from the JS port. ``generate`` is supplied
    by the agent so this module doesn't need to know about the genai SDK.
    """
    if not isinstance(topic, str) or not topic.strip():
        raise TypeError("synthesize_lesson: topic must be a non-empty string")
    chosen_model = model or DEFAULT_LESSON_MODEL
    norm_level = normalize_level(level)
    capped_topic = topic[:TOPIC_CAP].strip()

    async def call_once(strict: bool) -> str:
        prompt = build_lesson_prompt(capped_topic, sources, strict=strict, level=norm_level)
        return await generate(chosen_model, prompt)

    first_raw = ""
    first_err: Exception | None = None
    try:
        first_raw = await call_once(strict=False)
    except Exception as err:  # noqa: BLE001
        first_err = err

    paragraphs = extract_paragraphs(extract_json_object(first_raw))
    if paragraphs is None:
        try:
            second_raw = await call_once(strict=True)
        except Exception as err:  # noqa: BLE001
            raise RuntimeError(
                f"synthesize_lesson: Gemini call failed twice "
                f"(first: {first_err}; second: {err})"
            ) from err
        paragraphs = extract_paragraphs(extract_json_object(second_raw))
        if paragraphs is None:
            raise RuntimeError(
                "synthesize_lesson: model did not return 5 paragraphs in JSON shape "
                f"after retry. Last raw: {str(second_raw)[:200]}"
            )

    return {
        "topic": capped_topic,
        "paragraphs": paragraphs,
        "sources": normalize_sources(sources),
        "model": chosen_model,
        "level": norm_level,
    }


# ---------- Quiz synthesis ----------

DEFAULT_QUIZ_COUNT = 4
QUIZ_CHOICES = 4


def build_quiz_prompt(
    topic: str,
    paragraphs: list,
    *,
    level: str = DEFAULT_LESSON_LEVEL,
    count: int = DEFAULT_QUIZ_COUNT,
) -> str:
    norm_level = normalize_level(level)
    slide_blocks = []
    for i, p in enumerate(paragraphs or []):
        if isinstance(p, str):
            text = p
        elif isinstance(p, dict) and isinstance(p.get("text"), str):
            text = p["text"]
        else:
            text = ""
        slide_blocks.append(f"[Slide {i + 1}] {text}")
    slide_block = "\n\n".join(slide_blocks) or "(no slides)"
    return "\n".join(
        [
            "Output ONLY a single JSON object — no markdown, no commentary. Schema below.",
            "",
            f'Write {count} {QUIZ_CHOICES}-choice questions a learner can take at the end '
            f'of a lesson on "{topic}".',
            "",
            _LEVEL_GUIDANCE[norm_level],
            "",
            "Ground every question in the slide text below. Each question must:",
            "- Test understanding (not memorization of specific words).",
            f"- Have exactly {QUIZ_CHOICES} plausible choices. The wrong ones must be tempting "
            "but clearly wrong on reflection.",
            "- Specify the correct answer as the 0-based index of the correct choice.",
            "- Include a one-sentence explanation that says why the correct answer is right.",
            "- Phrase question and choices naturally (no \"according to the slides\" / \"as stated above\").",
            "",
            "Slide text:",
            slide_block,
            "",
            "Return JSON in this shape and nothing else:",
            '{"quiz": [',
            '  {"question": "...", "choices": ["A", "B", "C", "D"], "correct": 0, "explanation": "..."},',
            f"  ... {count - 1} more entries ...",
            "]}",
        ]
    )


def extract_quiz(parsed: Any, *, count: int = DEFAULT_QUIZ_COUNT) -> list[dict] | None:
    if parsed is None:
        return None
    arr: list | None = None
    if isinstance(parsed, list):
        arr = parsed
    elif isinstance(parsed, dict):
        if isinstance(parsed.get("quiz"), list):
            arr = parsed["quiz"]
        elif isinstance(parsed.get("questions"), list):
            arr = parsed["questions"]
    if arr is None:
        return None

    cleaned: list[dict] = []
    for q in arr:
        if not isinstance(q, dict):
            continue
        question = q.get("question")
        if not isinstance(question, str) or not question.strip():
            continue
        choices_raw = q.get("choices")
        if not isinstance(choices_raw, list):
            continue
        choices = [str(c).strip() for c in choices_raw if str(c).strip()]
        if len(choices) != QUIZ_CHOICES:
            continue
        try:
            correct = int(q.get("correct"))
        except (TypeError, ValueError):
            continue
        if correct < 0 or correct >= len(choices):
            continue
        explanation = q.get("explanation")
        if not isinstance(explanation, str):
            explanation = ""
        cleaned.append(
            {
                "question": question.strip(),
                "choices": choices,
                "correct": correct,
                "explanation": explanation.strip(),
            }
        )
    if not cleaned:
        return None
    return cleaned[:count]


async def synthesize_quiz(
    generate: GenerateFn,
    topic: str,
    paragraphs: list,
    *,
    model: str | None = None,
    level: str = DEFAULT_LESSON_LEVEL,
    count: int = DEFAULT_QUIZ_COUNT,
) -> list[dict] | None:
    """Synthesize a multiple-choice quiz from the lesson's slides.

    Returns a list of quiz items or ``None`` if both attempts fail. The
    lesson is still useful without a quiz, so we never raise.
    """
    if not isinstance(paragraphs, list) or not paragraphs:
        return None
    chosen_model = model or DEFAULT_LESSON_MODEL
    for _ in range(2):
        try:
            raw = await generate(
                chosen_model,
                build_quiz_prompt(topic, paragraphs, level=level, count=count),
            )
        except Exception:  # noqa: BLE001
            continue
        quiz = extract_quiz(extract_json_object(raw), count=count)
        if quiz:
            return quiz
    return None
