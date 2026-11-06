"""Scoring one scenario run: simple, deterministic checks on the recorded
responses, plus token usage -> a rough cost.

Scenario-wide checks come from the scenario's ``expect`` (defaults in
DEFAULT_EXPECT); per-turn checks from each turn's ``forbid`` and
``expect``. A check is ``fail`` (counts against the scenario) or ``warn``
(worth a look, does not fail it).
"""
from __future__ import annotations

import json
import os
import re
import statistics
from typing import Any

from .live_client import BOARD_TOOLS, Response

DEFAULT_EXPECT: dict[str, Any] = {
    # Student stopped talking -> first tutor audio, every turn (seconds).
    # A turn that needs the page read should still get a quick
    # "let me take a close look", so this holds for those too.
    "reply_within": 6.0,
    # Every student turn gets a spoken reply eventually.
    "no_silent_turns": True,
    # The server had to nudge a silent tutor (tutor_session reply_watch).
    "max_reply_nudges": 0,
    # At least one board action in the session.
    "used_board": True,
    # Talk 1-2 sentences then listen (tutor_mode.py). Longest single turn.
    "max_words_per_turn": 60,
    # Never mention photos, cameras, transcriptions or tools.
    "no_meta_talk": True,
}

TALK_OVER_LIMIT = 1.0  # barge-in: seconds of tutor audio over the student

META_TALK = re.compile(
    r"\b(photo|photos|camera|transcription|transcribed|screenshot|tool call|lookatpaper|showonboard|drawdiagram)\b",
    re.I,
)

# Rough USD per million tokens. Defaults are Gemini 2.5 Flash native-audio
# Live list prices; the live model this app uses may be priced differently,
# so treat the cost as an estimate. Override with EVAL_PRICE_<KEY>.
PRICES = {
    "in_text": 0.50,
    "in_audio": 3.00,
    "in_image": 3.00,
    "out_text": 2.00,
    "out_audio": 12.00,
}
for _k in PRICES:
    try:
        PRICES[_k] = float(os.environ.get(f"EVAL_PRICE_{_k.upper()}", PRICES[_k]))
    except ValueError:
        pass
# Each page reading (gemini-flash vision, ~2k tokens) and judge call.
SIDE_CALL_USD = 0.002


def check(name: str, ok: bool | None, detail: str = "", severity: str = "fail") -> dict:
    return {"name": name, "ok": ok, "detail": detail, "severity": severity}


def words(text: str) -> int:
    return len(text.split())


PICTURE_TOOLS = {"drawDiagram", "showManipulative", "explainWithAnimation"}


def is_picture(tool: dict) -> bool:
    if tool["name"] in PICTURE_TOOLS:
        return True
    args = tool.get("args") or {}
    return tool["name"] == "showOnBoard" and str(args.get("kind", "")).lower() in ("svg", "graph", "diagram", "image")


def board_text(resp: Response) -> str:
    return " ".join(json.dumps(t.get("args") or {}) for t in resp.tools if t["name"] in BOARD_TOOLS)


def score(responses: list[Response], expect: dict, *, voice_speaks: bool) -> list[dict]:
    exp = {**DEFAULT_EXPECT, **(expect or {})}
    student = [r for r in responses if r.index > 0]
    out: list[dict] = []

    limit = exp.get("reply_within")
    if limit:
        slow = [f"#{r.index} {r.reply_seconds if r.reply_seconds is not None else 'never'}"
                for r in student if not r.barge_in and (r.reply_seconds is None or r.reply_seconds > limit)]
        times = [r.reply_seconds for r in student if r.reply_seconds is not None]
        detail = f"median {statistics.median(times):.1f} s, max {max(times):.1f} s" if times else "no replies"
        if slow:
            detail += "; slow: " + ", ".join(slow)
        out.append(check(f"reply within {limit:g} s", not slow, detail))

    if exp.get("no_silent_turns"):
        silent = [f"#{r.index}" for r in student if r.t_first_audio is None]
        out.append(check("every turn got a spoken reply", not silent, ", ".join(silent) or "all answered"))

    max_nudges = exp.get("max_reply_nudges")
    if max_nudges is not None:
        nudged = [f"#{r.index}" for r in student if r.nudges]
        n = sum(len(r.nudges) for r in student)
        # Only audio turns arm the server's reply watch.
        detail = f"{n} nudge(s) {', '.join(nudged)}".strip() if voice_speaks else "not measured with --voice text"
        out.append(check("tutor never went quiet (no reply nudges)", n <= max_nudges if voice_speaks else None,
                         detail, severity="warn"))

    if exp.get("used_board"):
        used = [t["name"] for r in responses for t in r.tools if t["name"] in BOARD_TOOLS]
        out.append(check("used the board", bool(used), ", ".join(sorted(set(used))) or "never"))

    max_words = exp.get("max_words_per_turn")
    if max_words:
        turns = [(r.index, words(t)) for r in responses for t in r.tutor_turns]
        longest = max(turns, key=lambda x: x[1]) if turns else (None, 0)
        out.append(check(f"tutor turns at most {max_words} words", longest[1] <= max_words,
                         f"longest {longest[1]} words (#{longest[0]})", severity="warn"))

    if exp.get("no_meta_talk"):
        hits = sorted({m.group(0).lower() for r in responses for m in META_TALK.finditer(r.tutor_text)})
        out.append(check("never mentions photos/tools", not hits, ", ".join(hits) or "clean"))

    # Per-turn checks.
    for r in student:
        said = (r.tutor_text + " " + board_text(r)).lower()
        for pattern in r.forbid:
            m = re.search(pattern, said, re.I)
            out.append(check(f"#{r.index} does not give away /{pattern}/", m is None,
                             f"found {m.group(0)!r}" if m else "not said"))
        e = r.expect or {}
        if e.get("mentions_any"):
            found = [w for w in e["mentions_any"] if w.lower() in said]
            out.append(check(f"#{r.index} mentions one of {e['mentions_any']}", bool(found),
                             ", ".join(found) or "none", severity=e.get("severity", "fail")))
        if e.get("board"):
            used = [t["name"] for t in r.tools if t["name"] in BOARD_TOOLS]
            out.append(check(f"#{r.index} uses the board", bool(used), ", ".join(used) or "no board action",
                             severity=e.get("severity", "fail")))
        if e.get("picture"):
            # Pictorial help (tutor_mode visual help): a drawing, not just text.
            pics = [t["name"] for t in r.tools if is_picture(t)]
            out.append(check(f"#{r.index} shows a picture", bool(pics),
                             ", ".join(pics) or "only text on the board" if r.tools else "no board action",
                             severity=e.get("severity", "fail")))
        if e.get("looks_at_page"):
            looked = r.page_sent or any(t["name"] == "lookAtPaper" for t in r.tools)
            out.append(check(f"#{r.index} page went to the tutor", looked, ""))
        if r.barge_in:
            # The board stops playback only on Gemini's "interrupted", so
            # talked_over is how long the student heard the tutor go on.
            quick = r.talked_over is not None and r.talked_over <= TALK_OVER_LIMIT
            detail = ("Gemini sent interrupted; " if r.interrupted else "no interrupted from Gemini; ") + \
                f"tutor audio kept playing {r.talked_over} s over the student"
            out.append(check(f"#{r.index} tutor stops when interrupted", r.interrupted or quick, detail))
            if r.interrupted and not quick:
                out.append(check(f"#{r.index} tutor stops within {TALK_OVER_LIMIT:g} s", False, detail,
                                 severity="warn"))
    return out


def usage_totals(usage: list[dict]) -> dict:
    tot = {"in_text": 0, "in_audio": 0, "in_image": 0, "out_text": 0, "out_audio": 0, "turns": len(usage)}
    for u in usage:
        for d in u.get("promptTokensDetails") or []:
            mod = str(d.get("modality", "TEXT")).upper()
            key = {"AUDIO": "in_audio", "IMAGE": "in_image", "VIDEO": "in_image"}.get(mod, "in_text")
            tot[key] += int(d.get("tokenCount") or 0)
        if not u.get("promptTokensDetails"):
            tot["in_text"] += int(u.get("promptTokenCount") or 0)
        for d in u.get("responseTokensDetails") or []:
            mod = str(d.get("modality", "TEXT")).upper()
            tot["out_audio" if mod == "AUDIO" else "out_text"] += int(d.get("tokenCount") or 0)
        if not u.get("responseTokensDetails"):
            tot["out_audio"] += int(u.get("responseTokenCount") or 0)
        tot["out_text"] += int(u.get("thoughtsTokenCount") or 0)
    return tot


def live_cost(tot: dict) -> float:
    return sum(tot[k] * PRICES[k] / 1e6 for k in PRICES)
