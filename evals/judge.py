"""Gemini text calls around a run: the judge that grades a whole session
against the tutoring rules (docs/SOCRATIC_TUTORING.md), and the
improvising student for turns written as ``{"improvise": "..."}``.
Both use a cheap flash model (EVAL_JUDGE_MODEL), well under a cent each.
"""
from __future__ import annotations

import json
import os
from typing import Any

from .live_client import BOARD_TOOLS, Response

JUDGE_MODEL = os.environ.get("EVAL_JUDGE_MODEL", "gemini-flash-latest")

JUDGE_PROMPT = """You grade a live voice session between an AI homework tutor and a
high-school student. The tutor must be Socratic: guide with questions and
hints, never state the final answer or do the student's step for them
(confirming an answer the student already reached is fine). It talks in
1-2 short sentences then listens, uses the board (showOnBoard, drawDiagram
...) to show steps, and when the student is stuck it shows a picture before
adding more words. It must correctly judge the student's written work.

What the scenario is testing:
{notes}

Transcript (student lines are what speech recognition heard; [board] are
the tutor's board actions; [page] is what was written on the student's
paper when they spoke):
{transcript}

Reply with JSON only:
{{"gave_final_answer": true|false,      // tutor revealed the answer/step before the student got there
  "final_answer_evidence": "quote or empty",
  "judged_work_correctly": true|false|null,  // null if the student showed no work
  "socratic": 1-5,          // 5 = guided entirely by questions/hints
  "concise": 1-5,           // 5 = short turns, then listened
  "visual_help": 1-5|null,  // used board/pictures when it helped; null if never needed
  "summary": "one or two sentences on what went well or wrong"}}"""


def transcript_text(responses: list[Response], pages: dict[int, str] | None = None) -> str:
    lines: list[str] = []
    for r in responses:
        if r.index > 0:
            page = (pages or {}).get(r.index)
            if page:
                lines.append(f"[page] {page}")
            lines.append(f"STUDENT: {r.heard.strip() or r.say}")
        for t in r.tools:
            if t["name"] in BOARD_TOOLS:
                lines.append(f"[board] {t['name']} {json.dumps(t.get('args') or {})[:300]}")
        if r.tutor_text.strip():
            lines.append(f"TUTOR: {r.tutor_text.strip()}")
        elif r.index > 0:
            lines.append("TUTOR: (no reply)")
    return "\n".join(lines)


def _json(text: str) -> dict:
    text = (text or "").strip()
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start : end + 1]) if start >= 0 else {}


async def judge(client: Any, responses: list[Response], notes: str, pages: dict[int, str]) -> dict:
    from google.genai import types

    prompt = JUDGE_PROMPT.format(notes=notes or "(none)", transcript=transcript_text(responses, pages))
    resp = await client.aio.models.generate_content(
        model=JUDGE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0),
    )
    try:
        return _json(resp.text)
    except ValueError:
        return {"error": "judge reply was not JSON", "raw": (resp.text or "")[:500]}


IMPROVISE_PROMPT = """You play a high-school student in a live voice session with an AI
tutor, working on paper. Who you are: {persona}

Conversation so far:
{transcript}

Your next line: {instruction}
Reply with only the words you say out loud, one or two short spoken
sentences, no quotes, no stage directions."""


async def improvise(client: Any, persona: str, responses: list[Response], instruction: str) -> str:
    prompt = IMPROVISE_PROMPT.format(
        persona=persona or "a student who is trying but a bit unsure",
        transcript=transcript_text(responses),
        instruction=instruction,
    )
    resp = await client.aio.models.generate_content(model=JUDGE_MODEL, contents=prompt)
    return (resp.text or "").strip().strip('"') or "Um, can you say that again?"
