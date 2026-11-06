"""Post-session progress report for parents and teachers.

After a blackboard tutor session ends, ``build_progress_report`` turns the
session's ``TutorTranscript`` into a report: counted facts (duration,
turns, board writes, paper looks) plus a model-written analysis of the
problems worked, attempts, hints used per rung of the Socratic hint
ladder (see SOCRATIC_RULES in tutor_mode.py), where the student got
stuck and how independently they worked. If the model call fails the
report is still saved with the counted facts and ``analysis_error``.
"""
from __future__ import annotations

import json
import logging
import os
import secrets
from typing import Any, Awaitable, Callable

from .tutor_transcript import TutorTranscript

log = logging.getLogger(__name__)

DEFAULT_REPORT_MODEL = os.environ.get(
    "GEMINI_REPORT_MODEL", os.environ.get("GEMINI_LESSON_MODEL", "gemini-flash-latest")
)

# Hint ladder rungs, in the order SOCRATIC_RULES climbs them.
HINT_LEVELS = ("pointer", "concept", "example", "breakdown")

TRANSCRIPT_CAP = 60_000

REPORT_PROMPT = """You are writing a short progress report for a parent or teacher about one
homework session between a student and an AI tutor. The tutor follows Socratic
rules: it never gives the final answer and climbs a hint ladder one rung at a time:
  pointer   = a question that points where to look
  concept   = names the idea or rule that applies
  example   = shows a similar worked example with different numbers
  breakdown = splits the student's current step into a smaller sub-question

Read the session transcript below (speech is auto-transcribed, so expect small
errors; BOARD lines are what the tutor wrote on the blackboard; "came back
after N s in another window or tab" lines are times the student left the
tutor, which should count against engagement when frequent or long). Return ONLY a
JSON object with exactly these keys:
{{
  "subject": "e.g. Math, Physics, Reading",
  "topics": ["specific skills practised, e.g. 'solving two-step linear equations'"],
  "summary": "2-3 plain sentences for a parent: what they worked on and how it went",
  "problems": [
    {{
      "description": "the problem in a few words",
      "attempts": <number of answers or steps the student tried>,
      "hints": {{"pointer": n, "concept": n, "example": n, "breakdown": n}},
      "outcome": "solved_independently" | "solved_with_hints" | "not_finished",
      "stuck_on": "where the student got stuck, or empty"
    }}
  ],
  "independence": <0-100, how much of the work the student did on their own>,
  "independence_note": "one sentence explaining the score",
  "strengths": ["specific things the student did well"],
  "struggles": ["specific misconceptions or recurring mistakes"],
  "next_steps": ["1-3 concrete suggestions for the next session"],
  "engagement": "high" | "medium" | "low"
}}
Base every claim on the transcript. Use [] or "" when there is nothing to say.
Write about the student in the third person as "the student".

Transcript:
{transcript}
"""

# Added when the session's AP course unit is known (setCourseUnit), so
# homework outcomes can feed the learner's knowledge tracing (mastery.py).
SKILLS_PROMPT = """
For each problem, also add "skills": the ids (at most 3) of the topics below that
the problem practised, or [] if none fits:
{skills}
"""

# Report outcome -> mastery outcome for a homework problem.
HOMEWORK_OUTCOMES = {
    "solved_independently": "alone",
    "solved_with_hints": "hints",
    "not_finished": "skipped",
}

Generate = Callable[[str], Awaitable[str]]


def new_report_id() -> str:
    return secrets.token_hex(6)


def _int(value: Any, lo: int = 0, hi: int = 10_000) -> int:
    try:
        return max(lo, min(hi, int(round(float(value)))))
    except (TypeError, ValueError):
        return lo


def _strs(value: Any, cap: int = 8) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(v).strip() for v in value if str(v).strip()][:cap]


def _parse_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):]
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in model reply")
    data = json.loads(text[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("model reply is not a JSON object")
    return data


def normalize_analysis(raw: dict[str, Any]) -> dict[str, Any]:
    """Coerce the model's JSON into the stored shape; drops unknown keys."""
    problems = []
    for p in raw.get("problems") or []:
        if not isinstance(p, dict):
            continue
        hints_raw = p.get("hints") if isinstance(p.get("hints"), dict) else {}
        outcome = p.get("outcome")
        problems.append({
            "description": str(p.get("description") or "").strip(),
            "attempts": _int(p.get("attempts")),
            "hints": {lvl: _int(hints_raw.get(lvl)) for lvl in HINT_LEVELS},
            "outcome": outcome if outcome in ("solved_independently", "solved_with_hints", "not_finished") else "not_finished",
            "stuck_on": str(p.get("stuck_on") or "").strip(),
            "skills": _strs(p.get("skills"), 3),
        })
    engagement = raw.get("engagement")
    return {
        "subject": str(raw.get("subject") or "").strip(),
        "topics": _strs(raw.get("topics")),
        "summary": str(raw.get("summary") or "").strip(),
        "problems": problems[:20],
        "independence": _int(raw.get("independence"), 0, 100),
        "independence_note": str(raw.get("independence_note") or "").strip(),
        "strengths": _strs(raw.get("strengths")),
        "struggles": _strs(raw.get("struggles")),
        "next_steps": _strs(raw.get("next_steps"), 3),
        "engagement": engagement if engagement in ("high", "medium", "low") else "",
    }


def hint_totals(problems: list[dict[str, Any]]) -> dict[str, int]:
    return {lvl: sum(p["hints"][lvl] for p in problems) for lvl in HINT_LEVELS}


async def build_progress_report(
    transcript: TutorTranscript,
    generate: Generate | None,
    *,
    student: str = "",
    learner: str = "",
    skills: list[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Build the stored report. ``generate`` is a prompt → text coroutine
    (None skips the analysis, e.g. no GEMINI_API_KEY)."""
    stats = transcript.stats()
    report: dict[str, Any] = {
        "id": new_report_id(),
        "student": student,
        **({"learner": learner} if learner else {}),
        "started_at": transcript.started_at,
        "ended_at": transcript.ended_at,
        "provider": transcript.provider,
        "stats": stats,
        "analysis": None,
        "analysis_error": None,
        "transcript": transcript.turns(),
    }
    if generate is None:
        report["analysis_error"] = "No model configured for the analysis."
        return report
    script = transcript.as_text()
    if len(script) > TRANSCRIPT_CAP:
        # Keep the start (the problem) and the end (how it finished).
        half = TRANSCRIPT_CAP // 2
        script = script[:half] + "\n…(middle of session omitted)…\n" + script[-half:]
    try:
        prompt = REPORT_PROMPT.format(transcript=script)
        if skills:
            prompt += SKILLS_PROMPT.format(skills="\n".join(f"{sid}: {title}" for sid, title in skills))
        text = await generate(prompt)
        analysis = normalize_analysis(_parse_json(text))
    except Exception as err:  # noqa: BLE001
        log.warning("progress report analysis failed: %s", err)
        report["analysis_error"] = str(err)[:300]
        return report
    if skills:
        allowed = {sid for sid, _t in skills}
        for prob in analysis["problems"]:
            prob["skills"] = [s for s in prob["skills"] if s in allowed]
    else:
        for prob in analysis["problems"]:
            prob["skills"] = []
    analysis["hint_totals"] = hint_totals(analysis["problems"])
    report["analysis"] = analysis
    return report


def homework_events(report: dict[str, Any]) -> list[dict[str, Any]]:
    """History events (learners.py, kind "homework") for the report's
    problems that name skills."""
    out = []
    for prob in (report.get("analysis") or {}).get("problems") or []:
        if not prob.get("skills"):
            continue
        out.append({
            "kind": "homework",
            "report": report.get("id"),
            "skills": list(prob["skills"]),
            "outcome": HOMEWORK_OUTCOMES.get(prob.get("outcome"), "skipped"),
            "hints": prob.get("hints") or {},
            "description": str(prob.get("description") or "")[:200],
        })
    return out
