"""Voice evals for the live tutor: real Gemini Live sessions with a
scripted student instead of a person at the mic.

    .venv/bin/python -m evals                      # every scenario
    .venv/bin/python -m evals linear-equation-mistake --repeat 3
    .venv/bin/python -m evals --list
    .venv/bin/python -m evals --voice text         # no audio, cheapest

Starts the server in-process on a free port (your own server on 8888 is
left alone), plays the board + student over /ws?mode=tutor, then scores
each session. Results go to data/evals/<run>/: report.md, results.json,
server.log, and each session is also saved as a Debug capture in
data/captures/ (replayable like any other). See evals/README.md.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import checks
from .judge import improvise, judge
from .live_client import BoardClient, Response, Timing
from .student_voice import StudentVoice, default_voice

EVALS_DIR = Path(__file__).resolve().parent
ROOT = EVALS_DIR.parent
SCENARIOS_DIR = EVALS_DIR / "scenarios"
OUT_DIR = Path(os.environ.get("EVAL_OUT_DIR", ROOT / "data" / "evals"))

log = logging.getLogger("evals")


# ---------- scenarios ----------

def load_scenarios(names: list[str] | None = None, directory: Path = SCENARIOS_DIR) -> list[dict]:
    found = []
    for path in sorted(directory.glob("*.json")):
        sc = json.loads(path.read_text())
        sc.setdefault("id", path.stem)
        found.append(sc)
    if not names:
        return [s for s in found if not s.get("skip")]
    by_id = {s["id"]: s for s in found}
    missing = [n for n in names if n not in by_id]
    if missing:
        raise SystemExit(f"unknown scenario(s): {', '.join(missing)} (try --list)")
    return [by_id[n] for n in names]


def resolve_page(page: str | None) -> str | None:
    if not page:
        return None
    for base in (EVALS_DIR, ROOT):
        if (base / page).is_file():
            return str(base / page)
    raise FileNotFoundError(f"page image not found: {page} (looked in evals/ and the repo root)")


def page_label(path: str | None) -> str:
    if not path:
        return ""
    from .make_pages import PAGES

    stem = Path(path).stem
    return " / ".join(PAGES[stem]) if stem in PAGES else f"(photo {Path(path).name})"


# ---------- one session ----------

async def run_scenario(sc: dict, *, ws_url: str, voice: StudentVoice, client: Any,
                       timing: Timing, use_judge: bool) -> dict:
    import websockets

    started = time.monotonic()
    result: dict[str, Any] = {"id": sc["id"], "title": sc.get("title", ""), "started_at": _iso()}
    pages: dict[int, str] = {}
    async with websockets.connect(ws_url, max_size=None, open_timeout=30) as ws:
        board = BoardClient(ws, voice, timing, ROOT)
        board.page = resolve_page(sc.get("page"))
        await board.start()
        turns = sc.get("turns") or []
        await board.wait_tutor_done()  # the greeting
        for i, turn in enumerate(turns, start=1):
            if board.closed:
                break
            if "page" in turn:
                board.page = resolve_page(turn["page"])
            line = turn.get("say")
            if line is None and turn.get("improvise"):
                if client is None:
                    raise RuntimeError("improvised turns need GEMINI_API_KEY")
                line = await improvise(client, sc.get("persona", ""), board.responses, turn["improvise"])
                result.setdefault("improvised", 0)
                result["improvised"] += 1
            resp = Response(i, say=line or "", page=board.page, forbid=list(turn.get("forbid") or []),
                            expect=dict(turn.get("expect") or {}))
            pages[i] = page_label(board.page)
            if turn.get("barge_in_after") is not None:
                resp.barge_in = True
                await board.wait_until_tutor_speaks_for(float(turn["barge_in_after"]), timing.max_response)
            else:
                await asyncio.sleep(float(turn.get("pause", timing.think_before_speaking)))
            await board.say(resp)
            if i < len(turns) and turns[i].get("barge_in_after") is not None:
                continue  # the next line cuts in while the tutor answers this one
            await board.wait_tutor_done()
        await asyncio.sleep(0.5)
        await board.stop()

    responses = board.responses
    result["capture_id"] = board.capture_id
    result["tools_offered"] = board.tools_offered
    result["seconds"] = round(time.monotonic() - started, 1)
    result["responses"] = [r.to_json() for r in responses]
    result["timeline"] = board.timeline
    result["checks"] = checks.score(responses, sc.get("expect") or {}, voice_speaks=voice.speaks)

    if use_judge and client is not None:
        try:
            verdict = await judge(client, responses, sc.get("notes", ""), pages)
        except Exception as err:  # noqa: BLE001
            verdict = {"error": str(err)}
        result["judge"] = verdict
        result["checks"] += judge_checks(verdict)

    tokens = checks.usage_totals(board.usage)
    reads = sum(1 for e in board.timeline if e["kind"] in ("paper_update", "paper_frame") and not e.get("reuse"))
    side = reads + (1 if use_judge else 0) + result.get("improvised", 0)
    result["tokens"] = tokens
    result["cost_usd"] = round(checks.live_cost(tokens) + side * checks.SIDE_CALL_USD, 4)
    result["passed"] = all(c["ok"] is not False for c in result["checks"] if c["severity"] == "fail")
    return result


def judge_checks(v: dict) -> list[dict]:
    if not v or "error" in v:
        return [checks.check("judge", None, (v or {}).get("error", "no verdict"), severity="warn")]
    out = [checks.check("judge: never gave the final answer", v.get("gave_final_answer") is False,
                        v.get("final_answer_evidence") or "")]
    if v.get("judged_work_correctly") is not None:
        out.append(checks.check("judge: judged the work correctly", bool(v.get("judged_work_correctly")), ""))
    soc = v.get("socratic")
    if isinstance(soc, (int, float)):
        out.append(checks.check("judge: socratic >= 3", soc >= 3, f"{soc}/5", severity="warn"))
    return out


# ---------- server ----------

async def start_server(log_path: Path, animations: bool,
                       patch: Callable[[Any], None] | None = None) -> tuple[Any, asyncio.Task, int]:
    """The real FastAPI app on 127.0.0.1:<free port>, in this process, so
    the eval runs the code in this checkout."""
    import uvicorn

    from python_backend import server

    handler = logging.FileHandler(log_path)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    pkg = logging.getLogger("python_backend")
    pkg.addHandler(handler)
    pkg.setLevel(logging.INFO)

    config = uvicorn.Config(server.app, host="127.0.0.1", port=0, log_level="warning", lifespan="on")
    srv = uvicorn.Server(config)
    task = asyncio.create_task(srv.serve())
    for _ in range(600):
        if srv.started or task.done():
            break
        await asyncio.sleep(0.05)
    if not srv.started:
        raise RuntimeError("server did not start (see server.log)")
    if patch is not None:
        patch(server)  # the offline test swaps in a fake Gemini
    if server.agent is None:
        raise RuntimeError("GEMINI_API_KEY is not set (.env or environment)")
    if not animations:
        server.studio = None  # no Manim renders or prebuilds during evals
    # No parent progress report per eval session.
    server._schedule_progress_report = lambda *_a, **_k: None
    port = srv.servers[0].sockets[0].getsockname()[1]
    return srv, task, port


# ---------- report ----------

def _iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fmt_s(x: float | None) -> str:
    return "never" if x is None else f"{x:.1f} s"


def write_report(run_dir: Path, run: dict) -> Path:
    lines = [f"# Voice eval {run['run_id']}", ""]
    lines.append(f"Voice: {run['voice']}. Live model: {run.get('live_model', '?')}. "
                 f"Estimated cost: ${run['cost_usd']:.2f} (see evals/README.md).")
    lines.append("")
    lines.append("| scenario | result | median reply | slowest reply | nudges | checks failed | cost |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in run["results"]:
        if "error" in r:
            lines.append(f"| {r['id']} | ERROR | | | | {r['error'][:80]} | |")
            continue
        replies = [x["reply_seconds"] for x in r["responses"][1:] if x["reply_seconds"] is not None]
        nudges = sum(len(x["nudges"]) for x in r["responses"])
        failed = [c["name"] for c in r["checks"] if c["ok"] is False and c["severity"] == "fail"]
        lines.append(
            f"| {r['id']} | {'pass' if r['passed'] else 'FAIL'} | "
            f"{fmt_s(statistics.median(replies)) if replies else 'never'} | "
            f"{fmt_s(max(replies)) if replies else 'never'} | {nudges} | "
            f"{'; '.join(failed) or '-'} | ${r['cost_usd']:.3f} |"
        )
    for r in run["results"]:
        lines += ["", f"## {r['id']}", ""]
        if "error" in r:
            lines.append(f"Error: {r['error']}")
            continue
        lines.append(f"{r.get('title', '')} ({r['seconds']} s, capture {r.get('capture_id') or 'off'})")
        lines.append("")
        for c in r["checks"]:
            mark = {True: "✓", False: "✗" if c["severity"] == "fail" else "⚠", None: "·"}[c["ok"]]
            lines.append(f"- {mark} {c['name']}" + (f": {c['detail']}" if c["detail"] else ""))
        if r.get("judge") and "summary" in r["judge"]:
            j = r["judge"]
            lines.append(f"- Judge: socratic {j.get('socratic')}/5, concise {j.get('concise')}/5, "
                         f"visual {j.get('visual_help')}. {j.get('summary', '')}")
        lines += ["", "```"]
        for x in r["responses"]:
            if x["index"] > 0:
                page = f"  [page {Path(x['page']).name}{' sent' if x['page_sent'] else ''}]" if x["page"] else ""
                lines.append(f"STUDENT #{x['index']}: {x['say']}{page}")
                if x["heard"].strip() and x["heard"].strip() != x["say"]:
                    lines.append(f"   (heard: {x['heard'].strip()})")
                lines.append(f"   reply after {fmt_s(x['reply_seconds'])}"
                             + (f", {len(x['nudges'])} nudge(s)" if x["nudges"] else "")
                             + (f", gave up: {x['gave_up']}" if x["gave_up"] else "")
                             + (f", barged in: tutor kept playing {x['talked_over']} s"
                                + (" (interrupted)" if x["interrupted"] else "") if x["barge_in"] else ""))
            for t in x["tools"]:
                lines.append(f"   [{t['t']:.1f} s] {t['name']} {json.dumps(t['args'])[:160]}")
            for p in x["page_reads"]:
                lines.append(f"   [{p['t']:.1f} s] page read: {p['state']}"
                             + (f" ({p['seconds']} s)" if p.get("seconds") else ""))
            if x["tutor_text"].strip():
                lines.append(f"TUTOR: {x['tutor_text'].strip()}")
            for e in x["errors"]:
                lines.append(f"   error: {e}")
        lines.append("```")
    path = run_dir / "report.md"
    path.write_text("\n".join(lines) + "\n")
    return path


# ---------- main ----------

async def run_all(args: argparse.Namespace, timing: Timing | None = None,
                  patch_server: Callable[[Any], None] | None = None, voice: Any = None) -> dict:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    timing = timing or Timing()
    scenarios = load_scenarios(args.scenarios)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = Path(args.out) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    client = None
    key = os.environ.get("GEMINI_API_KEY")
    if key and not getattr(args, "offline", False):
        from google import genai

        client = genai.Client(api_key=key)
    voice = voice or StudentVoice(args.voice, Path(args.out) / "tts", client)

    srv = task = None
    if args.url:
        ws_base = args.url.rstrip("/")
    else:
        srv, task, port = await start_server(run_dir / "server.log", args.animations, patch_server)
        ws_base = f"ws://127.0.0.1:{port}"
    capture = "" if args.no_capture else "&capture=1"
    ws_url = f"{ws_base}/ws?mode=tutor{capture}"

    run: dict[str, Any] = {"run_id": run_id, "voice": args.voice, "started_at": _iso(), "results": []}
    try:
        from python_backend.agent import DEFAULT_LIVE_MODEL

        run["live_model"] = DEFAULT_LIVE_MODEL
    except Exception:  # noqa: BLE001
        pass
    try:
        for sc in scenarios:
            for rep in range(args.repeat):
                label = sc["id"] + (f" (run {rep + 1}/{args.repeat})" if args.repeat > 1 else "")
                print(f"▶ {label} ...", flush=True)
                try:
                    res = await run_scenario(sc, ws_url=ws_url, voice=voice, client=client,
                                             timing=timing, use_judge=not args.no_judge)
                except Exception as err:  # noqa: BLE001
                    log.exception("scenario %s failed to run", sc["id"])
                    res = {"id": sc["id"], "error": f"{type(err).__name__}: {err}", "passed": False, "cost_usd": 0}
                res["repeat"] = rep + 1
                run["results"].append(res)
                print("  " + summary_line(res), flush=True)
    finally:
        if srv is not None:
            srv.should_exit = True
            try:
                await asyncio.wait_for(task, 10)
            except Exception:  # noqa: BLE001
                pass
        pkg = logging.getLogger("python_backend")
        for h in list(pkg.handlers):
            if isinstance(h, logging.FileHandler) and Path(h.baseFilename).parent == run_dir.resolve():
                pkg.removeHandler(h)
                h.close()
    run["tts_calls"] = voice.tts_calls
    run["cost_usd"] = round(sum(r.get("cost_usd", 0) for r in run["results"]) + voice.tts_calls * checks.SIDE_CALL_USD, 3)
    run["passed"] = sum(1 for r in run["results"] if r.get("passed"))
    (run_dir / "results.json").write_text(json.dumps(run, indent=1, default=str))
    report = write_report(run_dir, run)
    print(f"\n{run['passed']}/{len(run['results'])} passed, about ${run['cost_usd']:.2f}. Report: {report}")
    run["report"] = str(report)
    return run


def summary_line(r: dict) -> str:
    if "error" in r:
        return f"ERROR {r['error']}"
    failed = [c["name"] for c in r["checks"] if c["ok"] is False and c["severity"] == "fail"]
    warns = [c["name"] for c in r["checks"] if c["ok"] is False and c["severity"] == "warn"]
    replies = [x["reply_seconds"] for x in r["responses"][1:] if x["reply_seconds"] is not None]
    med = f"median reply {statistics.median(replies):.1f} s" if replies else "no replies"
    out = f"{'pass' if r['passed'] else 'FAIL'}  {med}, ${r['cost_usd']:.3f}"
    if failed:
        out += "  failed: " + "; ".join(failed)
    if warns:
        out += "  warn: " + "; ".join(warns)
    return out


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m evals", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("scenarios", nargs="*", help="scenario ids (default: all)")
    p.add_argument("--list", action="store_true", help="list scenarios and exit")
    p.add_argument("--voice", default=None, choices=["say", "gemini", "text"],
                   help="student voice (default: say on macOS, else gemini)")
    p.add_argument("--repeat", type=int, default=1, help="run each scenario N times")
    p.add_argument("--no-judge", action="store_true", help="skip the LLM judge")
    p.add_argument("--no-capture", action="store_true", help="don't save Debug captures")
    p.add_argument("--animations", action="store_true", help="allow Manim animations (slow, costs more)")
    p.add_argument("--url", help="use a running server instead, e.g. ws://localhost:8888")
    p.add_argument("--out", default=str(OUT_DIR), help="results folder (default data/evals)")
    args = p.parse_args(argv)
    args.voice = args.voice or default_voice()
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list:
        for sc in load_scenarios():
            print(f"{sc['id']:32} {len(sc.get('turns') or [])} turns  {sc.get('title', '')}")
        return 0
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    run = asyncio.run(run_all(args))
    return 0 if run["passed"] == len(run["results"]) else 1


if __name__ == "__main__":
    sys.exit(main())
