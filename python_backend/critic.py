"""Lesson critic loop — score a synthesized lesson and revise it.

After ``synthesize_lesson`` produces five paragraphs, a critic call
grades them against a rubric (grounding, level fit, narration flow,
bullet quality). If the score is below the threshold, a reviser call
rewrites the lesson using the critic's issues. The loop keeps the
best-scoring version and never fails the build: if the critic or the
reviser misbehaves, the lesson it already has is returned.

Like ``lesson.py``, this module takes a ``generate(model, prompt)``
callable so it stays free of the genai SDK.
"""
from __future__ import annotations

import json
import os
from typing import Any, Awaitable, Callable

from .lesson import (
    DEFAULT_LESSON_LEVEL,
    DEFAULT_LESSON_MODEL,
    _LEVEL_GUIDANCE,
    build_sources_block,
    extract_json_object,
    extract_paragraphs,
    normalize_level,
)
from .run_log import RunLog

DEFAULT_CRITIC_ROUNDS = int(os.environ.get("LESSON_CRITIC_ROUNDS", "2"))
DEFAULT_PASS_SCORE = int(os.environ.get("LESSON_CRITIC_PASS_SCORE", "8"))
MAX_SCORE = 10

RUBRIC: tuple[tuple[str, str], ...] = (
    ("grounding", "Every claim is supported by the sources; nothing invented or overstated."),
    ("level_fit", "Vocabulary, depth and notation match the audience level."),
    ("narration", "Each paragraph reads aloud naturally, stands on its own, 50–80 words."),
    ("bullets", "2–3 bullets per paragraph, ≤ 14 words, memorable headline facts, not sentences."),
    ("arc", "Paragraph 1 introduces, paragraph 5 wraps up, no repetition between paragraphs."),
)

GenerateFn = Callable[[str, str], Awaitable[str]]


def _paragraphs_json(paragraphs: list[dict]) -> str:
    return json.dumps({"paragraphs": paragraphs}, ensure_ascii=False, indent=1)


def build_critic_prompt(
    topic: str, paragraphs: list[dict], sources: dict | None, *, level: str = DEFAULT_LESSON_LEVEL
) -> str:
    norm_level = normalize_level(level)
    rubric = "\n".join(f"- {key}: {desc}" for key, desc in RUBRIC)
    return "\n".join(
        [
            "You are a strict reviewer of short narrated lessons. Output ONLY a single "
            "JSON object — no markdown, no commentary.",
            "",
            f"Topic: {topic}",
            "",
            _LEVEL_GUIDANCE[norm_level],
            "",
            build_sources_block(sources),
            "",
            "Lesson under review (paragraph indexes are 0-based):",
            _paragraphs_json(paragraphs),
            "",
            f"Score each rubric criterion from 1 to {MAX_SCORE}:",
            rubric,
            "",
            "List concrete issues worth fixing, most important first. Each issue names the "
            "paragraph index (or null for the whole lesson), what is wrong, and how to fix it. "
            "Do not list nitpicks. An excellent lesson may have no issues.",
            "",
            "Return JSON in this shape and nothing else:",
            '{"scores": {"grounding": 8, "level_fit": 7, "narration": 9, "bullets": 6, "arc": 8},',
            ' "issues": [{"paragraph": 2, "problem": "...", "fix": "..."}]}',
        ]
    )


def _clamp_score(v: Any) -> int | None:
    try:
        n = int(round(float(v)))
    except (TypeError, ValueError):
        return None
    return max(1, min(MAX_SCORE, n))


def extract_critique(parsed: Any) -> dict | None:
    """Normalize critic output to ``{score, scores, issues}`` or None.

    ``score`` is the lowest rubric score: one weak criterion is enough to
    warrant a revision, and averaging would hide it.
    """
    if not isinstance(parsed, dict):
        return None
    raw_scores = parsed.get("scores")
    if not isinstance(raw_scores, dict):
        return None
    scores: dict[str, int] = {}
    for key, _ in RUBRIC:
        s = _clamp_score(raw_scores.get(key))
        if s is not None:
            scores[key] = s
    if not scores:
        return None

    issues: list[dict] = []
    for item in parsed.get("issues") or []:
        if not isinstance(item, dict):
            continue
        problem = item.get("problem")
        if not isinstance(problem, str) or not problem.strip():
            continue
        para = item.get("paragraph")
        para = para if isinstance(para, int) and not isinstance(para, bool) and 0 <= para < 5 else None
        fix = item.get("fix")
        issues.append(
            {
                "paragraph": para,
                "problem": problem.strip(),
                "fix": fix.strip() if isinstance(fix, str) else "",
            }
        )
    return {"score": min(scores.values()), "scores": scores, "issues": issues}


async def critique_lesson(
    generate: GenerateFn,
    topic: str,
    paragraphs: list[dict],
    sources: dict | None,
    *,
    model: str | None = None,
    level: str = DEFAULT_LESSON_LEVEL,
) -> dict | None:
    """One critic call. Returns the normalized critique, or None if unusable."""
    raw = await generate(
        model or DEFAULT_LESSON_MODEL,
        build_critic_prompt(topic, paragraphs, sources, level=level),
    )
    return extract_critique(extract_json_object(raw))


def build_revision_prompt(
    topic: str,
    paragraphs: list[dict],
    sources: dict | None,
    critique: dict,
    *,
    level: str = DEFAULT_LESSON_LEVEL,
) -> str:
    norm_level = normalize_level(level)
    issue_lines = []
    for i in critique.get("issues") or []:
        where = f"Paragraph {i['paragraph']}" if i.get("paragraph") is not None else "Whole lesson"
        line = f"- {where}: {i['problem']}"
        if i.get("fix"):
            line += f" Fix: {i['fix']}"
        issue_lines.append(line)
    weak = [k for k, v in (critique.get("scores") or {}).items() if v < DEFAULT_PASS_SCORE]
    if weak:
        issue_lines.append(f"- Weakest criteria: {', '.join(weak)}.")
    return "\n".join(
        [
            "Revise the lesson below to fix the reviewer's issues. Keep everything that "
            "already works. Ground every claim in the sources; do not invent facts. "
            "Output ONLY a single JSON object — no markdown, no commentary.",
            "",
            f"Topic: {topic}",
            "",
            _LEVEL_GUIDANCE[norm_level],
            "",
            build_sources_block(sources),
            "",
            "Current lesson:",
            _paragraphs_json(paragraphs),
            "",
            "Reviewer issues:",
            "\n".join(issue_lines) or "- General polish.",
            "",
            "Keep exactly 5 paragraphs of 50–80 words with 2–3 bullets (≤ 14 words) each.",
            "Return JSON in this shape and nothing else:",
            '{"paragraphs": [{"text": "...", "bullets": ["...", "..."]}, ... 4 more entries ...]}',
        ]
    )


async def revise_lesson(
    generate: GenerateFn,
    topic: str,
    paragraphs: list[dict],
    sources: dict | None,
    critique: dict,
    *,
    model: str | None = None,
    level: str = DEFAULT_LESSON_LEVEL,
) -> list[dict] | None:
    raw = await generate(
        model or DEFAULT_LESSON_MODEL,
        build_revision_prompt(topic, paragraphs, sources, critique, level=level),
    )
    return extract_paragraphs(extract_json_object(raw))


async def improve_lesson(
    generate: GenerateFn,
    topic: str,
    paragraphs: list[dict],
    sources: dict | None,
    *,
    model: str | None = None,
    level: str = DEFAULT_LESSON_LEVEL,
    max_rounds: int = DEFAULT_CRITIC_ROUNDS,
    pass_score: int = DEFAULT_PASS_SCORE,
    run_log: RunLog | None = None,
) -> dict:
    """Critique → revise loop. Returns ``{paragraphs, critique, rounds, revised}``.

    A round is one critique plus, if it fails, one revision. The final
    revision is critiqued too, so the returned ``critique`` always scores
    the returned ``paragraphs``. The best-scoring version wins; a revision
    that scores worse than its parent is discarded.
    """

    def note(kind: str, **data: Any) -> None:
        if run_log is not None:
            run_log.event(kind, **data)

    best = paragraphs
    best_critique: dict | None = None
    current = paragraphs
    rounds = 0

    if max_rounds <= 0:
        return {"paragraphs": best, "critique": None, "rounds": 0, "revised": False}

    while True:
        try:
            critique = await critique_lesson(
                generate, topic, current, sources, model=model, level=level
            )
        except Exception as err:  # noqa: BLE001
            note("critic_error", round=rounds, error=str(err)[:300])
            critique = None
        if critique is None:
            note("critic_unusable", round=rounds)
            break
        note("critique", round=rounds, score=critique["score"],
             scores=critique["scores"], issues=len(critique["issues"]))

        if best_critique is None or critique["score"] > best_critique["score"]:
            best, best_critique = current, critique
        elif current is not best:
            note("revision_rejected", round=rounds, score=critique["score"],
                 best=best_critique["score"])

        if best_critique["score"] >= pass_score or rounds >= max_rounds:
            break

        rounds += 1
        try:
            revised = await revise_lesson(
                generate, topic, best, sources, best_critique, model=model, level=level
            )
        except Exception as err:  # noqa: BLE001
            note("revise_error", round=rounds, error=str(err)[:300])
            break
        if revised is None:
            note("revise_unusable", round=rounds)
            break
        note("revised", round=rounds)
        current = revised

    return {
        "paragraphs": best,
        "critique": best_critique,
        "rounds": rounds,
        "revised": best is not paragraphs,
    }
