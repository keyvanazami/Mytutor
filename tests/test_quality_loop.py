"""Tests for the lesson quality loop: retry, run log, critic, and wiring.

Run from the project root:  python -m pytest tests/test_quality_loop.py
No network or API key needed — every model call is faked.
"""
from __future__ import annotations

import asyncio
import itertools
import json
from types import SimpleNamespace

import httpx
import pytest

from python_backend import critic, retry
from python_backend.agent import LessonAgent
from python_backend.run_log import RunLog, current_run_log


def run(coro):
    return asyncio.run(coro)


def make_paragraphs(tag: str) -> list[dict]:
    return [{"text": f"{tag} paragraph {i}", "bullets": [f"{tag} b{i}"]} for i in range(5)]


def lesson_json(tag: str) -> str:
    return json.dumps({"paragraphs": make_paragraphs(tag)})


def critique_json(score: int, issues: list[dict] | None = None) -> str:
    scores = {key: score for key, _ in critic.RUBRIC}
    return json.dumps({"scores": scores, "issues": issues or []})


class ApiError(Exception):
    def __init__(self, code: int, msg: str = "api error") -> None:
        super().__init__(msg)
        self.code = code


async def no_sleep(_delay: float) -> None:
    return None


# ---------- retry ----------


@pytest.mark.parametrize(
    "err, expected",
    [
        (ApiError(429), True),
        (ApiError(503), True),
        (ApiError(500), True),
        (ApiError(400), False),
        (ApiError(401), False),
        (asyncio.TimeoutError(), True),
        (httpx.ConnectError("boom"), True),
        (RuntimeError("503 UNAVAILABLE: model overloaded"), True),
        (ValueError("bad schema"), False),
    ],
)
def test_is_transient(err, expected):
    assert retry.is_transient(err) is expected


def test_retry_recovers_from_transient_errors():
    calls = []
    retries = []

    async def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ApiError(429, "rate limited")
        return "ok"

    result = run(
        retry.retry_async(
            flaky, attempts=4, sleep=no_sleep, on_retry=lambda a, e, d: retries.append(a)
        )
    )
    assert result == "ok"
    assert len(calls) == 3
    assert retries == [1, 2]


def test_retry_does_not_retry_permanent_errors():
    calls = []

    async def bad():
        calls.append(1)
        raise ApiError(400, "invalid argument")

    with pytest.raises(ApiError):
        run(retry.retry_async(bad, attempts=4, sleep=no_sleep))
    assert len(calls) == 1


def test_retry_gives_up_after_attempts():
    calls = []

    async def down():
        calls.append(1)
        raise ApiError(503)

    with pytest.raises(ApiError):
        run(retry.retry_async(down, attempts=3, sleep=no_sleep))
    assert len(calls) == 3


def test_retry_rejects_zero_attempts():
    async def ok():
        return 1

    with pytest.raises(ValueError):
        run(retry.retry_async(ok, attempts=0))


def test_backoff_grows_and_caps():
    no_jitter = dict(jitter=0.0, base_delay=0.5, max_delay=4.0)
    assert retry.backoff_delay(1, **no_jitter) == 0.5
    assert retry.backoff_delay(2, **no_jitter) == 1.0
    assert retry.backoff_delay(3, **no_jitter) == 2.0
    assert retry.backoff_delay(10, **no_jitter) == 4.0
    # Jitter stays within ±25%.
    assert retry.backoff_delay(2, base_delay=1.0, rand=lambda: 1.0) == pytest.approx(2.5)
    assert retry.backoff_delay(2, base_delay=1.0, rand=lambda: 0.0) == pytest.approx(1.5)


# ---------- run log ----------


def test_run_log_records_stages_retries_and_errors():
    ticks = itertools.count()  # each clock read advances one second
    rl = RunLog("photosynthesis", run_id="abc", clock=lambda: float(next(ticks)))

    async def go():
        async with rl.stage("research"):
            pass
        rl.retry_hook("generate")(1, ApiError(429), 0.5)
        with pytest.raises(RuntimeError):
            async with rl.stage("synthesize"):
                raise RuntimeError("model down")

    run(go())
    rl.finish()
    d = rl.to_dict()
    kinds = [e["kind"] for e in d["events"]]
    assert kinds == ["stage", "retry", "stage_error", "finish"]
    assert d["events"][0] == {"t": 3.0, "kind": "stage", "stage": "research", "duration": 1.0}
    assert d["events"][2]["error"] == "model down"
    assert d["retries"] == 1
    assert d["status"] == "ok"
    assert d["run_id"] == "abc"


def test_run_log_finish_with_error():
    rl = RunLog("x")
    rl.finish(error=RuntimeError("nope"))
    assert rl.status == "error"
    assert rl.error == "nope"


def test_run_log_write(tmp_path, monkeypatch):
    rl = RunLog("x", run_id="r1")
    rl.event("note", value=1)
    path = run(rl.write(tmp_path / "logs"))
    assert path == tmp_path / "logs" / "r1.json"
    assert json.loads(path.read_text())["events"][0]["value"] == 1

    monkeypatch.delenv("LESSON_RUN_LOG_DIR", raising=False)
    assert run(rl.write()) is None


# ---------- critic parsing ----------


def test_extract_critique_normalizes():
    parsed = {
        "scores": {"grounding": 9, "level_fit": "6.6", "narration": 14, "bullets": 0, "bogus": 3},
        "issues": [
            {"paragraph": 2, "problem": " Too vague ", "fix": "Name the enzyme."},
            {"paragraph": 9, "problem": "Out of range index"},
            {"paragraph": True, "problem": "Bool index"},
            {"paragraph": 1, "problem": ""},
            "not a dict",
        ],
    }
    c = critic.extract_critique(parsed)
    assert c["scores"] == {"grounding": 9, "level_fit": 7, "narration": 10, "bullets": 1}
    assert c["score"] == 1  # weakest criterion, not the average
    assert c["issues"] == [
        {"paragraph": 2, "problem": "Too vague", "fix": "Name the enzyme."},
        {"paragraph": None, "problem": "Out of range index", "fix": ""},
        {"paragraph": None, "problem": "Bool index", "fix": ""},
    ]


@pytest.mark.parametrize("parsed", [None, [], {"scores": "high"}, {"scores": {"bogus": 5}}])
def test_extract_critique_rejects_garbage(parsed):
    assert critic.extract_critique(parsed) is None


def test_revision_prompt_includes_issues_and_weak_criteria():
    c = {
        "score": 5,
        "scores": {"grounding": 5, "bullets": 9},
        "issues": [{"paragraph": 3, "problem": "Invents a date.", "fix": "Drop it."}],
    }
    prompt = critic.build_revision_prompt("Topic", make_paragraphs("v1"), None, c)
    assert "Paragraph 3: Invents a date. Fix: Drop it." in prompt
    assert "Weakest criteria: grounding." in prompt
    assert "v1 paragraph 4" in prompt


# ---------- critic loop ----------


class ScriptedModel:
    """Fake ``generate`` that answers critic and revision prompts from scripts."""

    def __init__(self, critiques: list, revisions: list) -> None:
        self.critiques = list(critiques)
        self.revisions = list(revisions)
        self.calls: list[str] = []

    async def __call__(self, model: str, prompt: str) -> str:
        kind = "critique" if prompt.startswith("You are a strict reviewer") else "revise"
        self.calls.append(kind)
        queue = self.critiques if kind == "critique" else self.revisions
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def improve(model: ScriptedModel, **kw):
    kw.setdefault("pass_score", 8)
    return run(critic.improve_lesson(model, "Topic", make_paragraphs("v0"), None, **kw))


def test_loop_stops_when_first_draft_passes():
    model = ScriptedModel([critique_json(9)], [])
    out = improve(model, max_rounds=2)
    assert model.calls == ["critique"]
    assert out["paragraphs"] == make_paragraphs("v0")
    assert out["revised"] is False
    assert out["rounds"] == 0
    assert out["critique"]["score"] == 9


def test_loop_revises_until_passing():
    model = ScriptedModel(
        [critique_json(5, [{"paragraph": 1, "problem": "p"}]), critique_json(9)],
        [lesson_json("v1")],
    )
    rl = RunLog("Topic")
    out = improve(model, max_rounds=2, run_log=rl)
    assert model.calls == ["critique", "revise", "critique"]
    assert out["paragraphs"] == make_paragraphs("v1")
    assert out["revised"] is True
    assert out["rounds"] == 1
    assert out["critique"]["score"] == 9
    assert [e["kind"] for e in rl.events] == ["critique", "revised", "critique"]


def test_loop_keeps_best_when_revision_is_worse():
    model = ScriptedModel(
        [critique_json(6), critique_json(4), critique_json(7)],
        [lesson_json("worse"), lesson_json("better")],
    )
    rl = RunLog("Topic")
    out = improve(model, max_rounds=2, run_log=rl)
    assert model.calls == ["critique", "revise", "critique", "revise", "critique"]
    assert out["paragraphs"] == make_paragraphs("better")
    assert out["critique"]["score"] == 7
    assert "revision_rejected" in [e["kind"] for e in rl.events]


def test_loop_respects_max_rounds():
    model = ScriptedModel(
        [critique_json(3), critique_json(4)],
        [lesson_json("v1")],
    )
    out = improve(model, max_rounds=1)
    # One revision, then the revision is scored and the loop stops.
    assert model.calls == ["critique", "revise", "critique"]
    assert out["paragraphs"] == make_paragraphs("v1")
    assert out["rounds"] == 1


def test_loop_disabled_makes_no_calls():
    model = ScriptedModel([], [])
    out = improve(model, max_rounds=0)
    assert model.calls == []
    assert out == {"paragraphs": make_paragraphs("v0"), "critique": None, "rounds": 0, "revised": False}


@pytest.mark.parametrize("bad", ["not json at all", RuntimeError("critic down")])
def test_loop_survives_critic_failure(bad):
    model = ScriptedModel([bad], [])
    out = improve(model, max_rounds=2)
    assert out["paragraphs"] == make_paragraphs("v0")
    assert out["critique"] is None
    assert out["revised"] is False


@pytest.mark.parametrize("bad", ['{"paragraphs": [{"text": "only one"}]}', RuntimeError("reviser down")])
def test_loop_survives_revision_failure(bad):
    model = ScriptedModel([critique_json(5)], [bad])
    out = improve(model, max_rounds=2)
    assert model.calls == ["critique", "revise"]
    assert out["paragraphs"] == make_paragraphs("v0")
    assert out["critique"]["score"] == 5
    assert out["revised"] is False


# ---------- build_lesson wiring ----------


class FakeModels:
    """Stands in for ``client.aio.models``; dispatches on prompt content."""

    def __init__(self, *, fail_first: int = 0) -> None:
        self.fail_first = fail_first
        self.prompts: list[str] = []

    async def generate_content(self, *, model, contents, config=None):
        self.prompts.append(contents)
        if self.fail_first > 0:
            self.fail_first -= 1
            raise ApiError(503, "UNAVAILABLE")
        if config is not None:  # visual router: answer with an inline JS module
            text = "export function init(container) { return () => {}; }"
        elif contents.startswith("You are a strict reviewer"):
            draft = "draft paragraph" in contents
            text = critique_json(5 if draft else 9)
        elif contents.startswith("Revise the lesson"):
            text = lesson_json("revised")
        elif "4-choice questions" in contents:
            text = json.dumps({"quiz": [
                {"question": "Q?", "choices": ["a", "b", "c", "d"], "correct": 0, "explanation": "e"}
            ]})
        else:
            text = lesson_json("draft")
        return SimpleNamespace(text=text, function_calls=[])


def make_agent(models: FakeModels, **kw) -> LessonAgent:
    agent = LessonAgent("test-key", **kw)
    agent.client = SimpleNamespace(aio=SimpleNamespace(models=models))

    async def fake_sources(query, *, source_ids):
        return {"wikipedia": [{"title": "T", "extract": "E", "url": "u"}]}

    agent.gather_sources = fake_sources
    return agent


@pytest.fixture(autouse=True)
def fast_retries(monkeypatch):
    monkeypatch.setattr(retry.asyncio, "sleep", no_sleep)
    monkeypatch.delenv("LESSON_RUN_LOG_DIR", raising=False)


def test_build_lesson_runs_critic_and_logs(tmp_path, monkeypatch):
    monkeypatch.setenv("LESSON_RUN_LOG_DIR", str(tmp_path))
    models = FakeModels(fail_first=1)
    agent = make_agent(models, critic_rounds=2)
    phases: list[str] = []

    result = run(
        agent.build_lesson(
            "Photosynthesis", source_ids=["wikipedia"], on_progress=lambda p, m, e: phases.append(p)
        )
    )

    assert [p["text"] for p in result["paragraphs"]] == [f"revised paragraph {i}" for i in range(5)]
    assert result["critique"]["score"] == 9
    assert len(result["visuals"]) == 5
    assert result["quiz"]
    assert "critique" in phases and "critique_done" in phases
    assert phases.index("critique_done") < phases.index("visuals")

    rl = result["run_log"]
    assert rl["status"] == "ok"
    assert rl["retries"] == 1  # the 503 on the first call was absorbed
    stages = [e["stage"] for e in rl["events"] if e["kind"] == "stage"]
    assert stages == ["research", "synthesize", "critique", "visuals"]
    assert (tmp_path / f"{rl['run_id']}.json").exists()
    assert current_run_log.get() is None


def test_build_lesson_with_critic_disabled():
    models = FakeModels()
    agent = make_agent(models, critic_rounds=0)
    result = run(agent.build_lesson("Photosynthesis", source_ids=["wikipedia"]))
    assert result["critique"] is None
    assert result["paragraphs"][0]["text"] == "draft paragraph 0"
    assert not any(p.startswith("You are a strict reviewer") for p in models.prompts)


def test_build_lesson_failure_is_logged(tmp_path, monkeypatch):
    monkeypatch.setenv("LESSON_RUN_LOG_DIR", str(tmp_path))
    models = FakeModels(fail_first=100)
    agent = make_agent(models)
    with pytest.raises(Exception):
        run(agent.build_lesson("Photosynthesis", source_ids=["wikipedia"]))
    logs = list(tmp_path.glob("*.json"))
    assert len(logs) == 1
    data = json.loads(logs[0].read_text())
    assert data["status"] == "error"
    assert any(e["kind"] == "stage_error" and e["stage"] == "synthesize" for e in data["events"])
