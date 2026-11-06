"""Prebuilt Manim animations for the AP courses (math, sciences, computer science, economics and more).

Writing and rendering a new animation (animations.py) costs a Gemini call
and 30-90 s of rendering. Most ideas a stuck AP student needs (the chain
rule, Riemann sums, the unit circle...) are the same every time, so they
are written once, by hand, in ``animation_library/scenes`` and rendered
ahead of time with ``scripts/animation_library.py render``.

``animation_library/index.json`` describes each one (topic, concept,
tags, description, scene file, video path). Before the studio writes a
new scene it asks ``LibraryMatcher.find`` whether one of the rendered
library videos teaches the same idea:

  1. A cheap word-overlap score over title, tags, aliases, concept and
     description picks up to five candidates (no network).
  2. A small Gemini call picks one of them, or none, because "the slope
     of sin x" and "derivatives of sine and cosine" share few words but
     are the same idea. Without a model (or if it fails) only a strong
     word match counts.
  3. A candidate whose own example uses the student's numbers (the
     tutor's 'avoid' text) is skipped, so the Socratic rule still holds.

What the session knows about the problem (``MatchContext``: the AP
course and unit, the problem on the board) goes into both steps: clips
from the student's course are looked at first, and the model is shown
the problem so it judges the clip against the problem's core idea, not
only against the tutor's few words. The model must call the fit
"exact"; a merely related clip ("partial") is turned down, so a fresh
animation is drawn instead. Each decision is kept in ``matcher.last``
(a ``Match``) so the Debug panel can say why a clip was or wasn't used.

Videos are not committed (see .gitignore); a library entry only counts
once its MP4 exists. Knobs (env): ANIMATION_LIBRARY=0 turns the lookup
off, ANIMATION_LIBRARY_DIR moves the folder, GEMINI_LIBRARY_MODEL picks
the matching model.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

log = logging.getLogger(__name__)

LIBRARY_ENABLED = os.environ.get("ANIMATION_LIBRARY", "1").strip().lower() not in ("0", "off", "false", "no")
LIBRARY_DIR = Path(
    os.environ.get("ANIMATION_LIBRARY_DIR")
    or Path(__file__).resolve().parent.parent / "animation_library"
)
DEFAULT_MATCH_MODEL = os.environ.get("GEMINI_LIBRARY_MODEL", "gemini-flash-latest")
INDEX_NAME = "index.json"
SHORTLIST = 5
MIN_SCORE = 0.2  # below this a candidate is not worth showing the model
STRONG_SCORE = 0.75  # without a model, only a match this good is used
MATCH_TIMEOUT = 10.0

# ---------- Words ----------

STOPWORDS = frozenset(
    """a an the of to in on for and or with by as at is are be it its this that
    these those how why what when where which who do does doing find finding
    using use used show shows showing explain explaining understand idea ideas
    concept student students their his her your my our we they you i me
    from into over under about between than then so if not no can could
    should would will way ways step steps get gets getting make makes work
    working works problem problems example examples like just also very
    one two three some each any more most less same different new number
    numbers value values thing things""".split()
)

_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ", "0123456789n")


def _stem(word: str) -> str:
    """Crude plural/verb folding: "derivatives" -> "derivative",
    "solving" -> "solv", "parabolas" -> "parabola"."""
    for suffix, keep in (("ies", "y"), ("ing", ""), ("ed", ""), ("s", "")):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith(("ss", "us", "is")):
            return word[: -len(suffix)] + keep
    return word


def words(text: str) -> list[str]:
    """Lower-case, stemmed content words of ``text``."""
    text = (text or "").lower().replace("’", "'").replace("'s ", " ")
    raw = re.findall(r"[a-z0-9]+", text.translate(_SUPERSCRIPTS))
    return [_stem(w) for w in raw if w not in STOPWORDS and (len(w) > 1 or w.isdigit())]


def _compact(text: str) -> str:
    text = (text or "").lower().translate(_SUPERSCRIPTS).replace("^", "")
    return re.sub(r"[\s*·×]+", "", text)


# ---------- Entries ----------


@dataclass(frozen=True)
class LibraryEntry:
    id: str
    title: str
    concept: str
    description: str = ""
    tags: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    example: str = ""
    courses: tuple[str, ...] = ()
    course_ids: tuple[str, ...] = ()
    unit: str = ""
    ced_topics: tuple[str, ...] = ()
    scene_file: str = ""
    scene_class: str = ""
    video: str = ""

    @property
    def key(self) -> str:
        """The 16-hex video key the board's /api/animations URL uses."""
        return hashlib.sha256(f"library:{self.id}".encode("utf-8")).hexdigest()[:16]

    @classmethod
    def from_dict(cls, data: dict) -> "LibraryEntry":
        tup = lambda k: tuple(str(x) for x in (data.get(k) or ()))  # noqa: E731
        return cls(
            id=str(data["id"]),
            title=str(data.get("title") or data["id"]),
            concept=str(data.get("concept") or ""),
            description=str(data.get("description") or ""),
            tags=tup("tags"),
            aliases=tup("aliases"),
            example=str(data.get("example") or ""),
            courses=tup("courses"),
            course_ids=tup("course_ids"),
            unit=str(data.get("unit") or ""),
            ced_topics=tup("ced_topics"),
            scene_file=str(data.get("scene_file") or ""),
            scene_class=str(data.get("scene_class") or ""),
            video=str(data.get("video") or f"videos/{data['id']}.mp4"),
        )


@dataclass(frozen=True)
class MatchContext:
    """What the session knows about the student's problem, beyond the
    tutor's description of the idea: the practice course (its id, as in
    curriculum/ and the index's course_ids, and its name), the unit, and
    the problem itself."""

    course_id: str = ""
    course: str = ""
    unit: str = ""
    problem: str = ""

    def __bool__(self) -> bool:
        return bool(self.course_id or self.course or self.unit or self.problem)

    def in_course(self, entry: LibraryEntry) -> bool | None:
        """True/False when both sides name a course, None when unknown."""
        if not (self.course_id or self.course) or not (entry.course_ids or entry.courses):
            return None
        if self.course_id and self.course_id in entry.course_ids:
            return True
        names = {c.lower() for c in entry.courses}
        return bool(self.course) and self.course.lower() in names

    def text(self) -> str:
        lines = []
        if self.course or self.unit:
            lines.append("Course and unit: " + ", ".join(x for x in (self.course, self.unit) if x))
        if self.problem:
            lines.append(f"The student's problem: {self.problem}")
        return "\n".join(lines)

    def cache_part(self) -> str:
        return "|".join((self.course_id, self.course, self.unit, self.problem))


@dataclass
class Match:
    """One lookup and how it went, for the Debug panel and the log."""

    query: str
    entry: LibraryEntry | None = None
    why: str = ""
    candidates: tuple[str, ...] = ()
    fit: str = ""

    def summary(self) -> str:
        what = f"picked {self.entry.id}" if self.entry is not None else "no clip"
        reason = f" ({self.fit})" if self.fit else ""
        why = f": {self.why}" if self.why else ""
        return f"{what}{reason}{why}"[:300]


# Field weights: a query word found in a tag counts more than one only in
# the description.
_FIELDS = (("tags", 3.0), ("aliases", 2.5), ("title", 2.0), ("concept", 1.5), ("description", 0.6))


@dataclass
class _Doc:
    entry: LibraryEntry
    fields: dict[str, set[str]] = field(default_factory=dict)
    phrases: list[tuple[str, ...]] = field(default_factory=list)


class AnimationLibrary:
    """The index plus where its videos live."""

    def __init__(self, entries: list[LibraryEntry], root: Path = LIBRARY_DIR) -> None:
        self.root = Path(root)
        self.entries = list(entries)
        self._by_key = {e.key: e for e in self.entries}
        self._docs = []
        df: dict[str, int] = {}
        for e in self.entries:
            doc = _Doc(e)
            doc.fields = {
                "tags": {w for t in e.tags for w in words(t)},
                "aliases": {w for a in e.aliases for w in words(a)},
                "title": set(words(e.title)),
                "concept": set(words(e.concept)),
                "description": set(words(e.description)),
            }
            doc.phrases = [tuple(words(p)) for p in (*e.tags, *e.aliases, e.title) if len(words(p)) >= 2]
            for w in set().union(*doc.fields.values()):
                df[w] = df.get(w, 0) + 1
            self._docs.append(doc)
        n = max(1, len(self.entries))
        self._idf = {w: math.log(1 + n / c) for w, c in df.items()}
        self._unknown_idf = math.log(1 + n)

    @classmethod
    def load(cls, root: Path = LIBRARY_DIR) -> "AnimationLibrary":
        """The library at ``root`` (empty if the index is missing or bad)."""
        root = Path(root)
        try:
            data = json.loads((root / INDEX_NAME).read_text(encoding="utf-8"))
            entries = [LibraryEntry.from_dict(d) for d in data.get("animations", [])]
        except (OSError, ValueError, KeyError, TypeError) as err:
            if (root / INDEX_NAME).exists():
                log.warning("[animations] library index unreadable: %s", err)
            entries = []
        return cls(entries, root)

    # -- files --

    def video_path(self, entry: LibraryEntry) -> Path:
        return self.root / entry.video

    def has_video(self, entry: LibraryEntry) -> bool:
        return self.video_path(entry).is_file()

    def rendered(self) -> list[LibraryEntry]:
        return [e for e in self.entries if self.has_video(e)]

    def by_key(self, key: str) -> LibraryEntry | None:
        return self._by_key.get(key)

    def get(self, entry_id: str) -> LibraryEntry | None:
        return next((e for e in self.entries if e.id == entry_id), None)

    # -- matching --

    def score(self, entry: LibraryEntry, query: str) -> float:
        doc = next(d for d in self._docs if d.entry is entry)
        return self._score(doc, words(query))

    def _score(self, doc: _Doc, q: list[str]) -> float:
        if not q:
            return 0.0
        uniq = list(dict.fromkeys(q))
        total = sum(self._idf.get(w, self._unknown_idf) for w in uniq)
        got = 0.0
        for w in uniq:
            weight = max((wt for name, wt in _FIELDS if w in doc.fields[name]), default=0.0)
            got += weight * self._idf.get(w, self._unknown_idf)
        score = got / (3.0 * total)  # 1.0 = every word in the tags
        # Whole multi-word tags ("chain rule", "riemann sum") are strong evidence.
        return score + 0.25 * self._phrases(doc, q)

    @staticmethod
    def _phrases(doc: _Doc, q: list[str]) -> int:
        joined = " " + " ".join(q) + " "
        return sum(1 for phrase in doc.phrases if " " + " ".join(phrase) + " " in joined)

    def names_it(self, entry: LibraryEntry, query: str) -> bool:
        """The query contains one of the entry's multi-word tags, aliases
        or its title, e.g. "chain rule"."""
        doc = next(d for d in self._docs if d.entry is entry)
        return self._phrases(doc, words(query)) > 0

    def shortlist(
        self,
        query: str,
        k: int = SHORTLIST,
        *,
        rendered_only: bool = True,
        context: MatchContext | None = None,
    ) -> list[tuple[float, LibraryEntry]]:
        """The best ``k`` word matches. With a course in ``context``,
        clips from other courses are left out (a biology clip never
        answers a calculus question just because words overlap), unless
        the student's course has no match at all."""
        q = words(query)
        scored = [
            (self._score(d, q), d.entry)
            for d in self._docs
            if not rendered_only or self.has_video(d.entry)
        ]
        scored = [s for s in scored if s[0] > 0]
        if context:
            same = [s for s in scored if context.in_course(s[1]) is not False]
            if any(context.in_course(e) for _, e in same):
                scored = same
        scored.sort(key=lambda s: -s[0])
        return scored[:k]


# Words that name a kind of idea rather than the idea ("the power RULE",
# "the chain RULE"), so sharing one alone doesn't make two ideas the same.
GENERIC_WORDS = frozenset(
    words(
        """rule rules law laws property properties method methods formula
        formulas theorem theorems solve solving equation equations function
        functions expression expressions term terms basic simple general
        problem find calculate compute differentiation derivative derivatives
        integral integrals graph graphs"""
    )
)


def same_idea(a: str, b: str) -> bool:
    """Rough check that two short descriptions name the same idea:
    at least half of the shorter one's specific words are in the other.
    "The power rule in differentiation" vs "using the additive identity
    property to find a missing value" -> False; "the power rule" vs
    "power rule for derivatives" -> True; "chain rule" vs "power rule" ->
    False. Used before playing a prepared clip for a request that may be
    about something else."""
    wa = set(words(a)) - GENERIC_WORDS or set(words(a))
    wb = set(words(b)) - GENERIC_WORDS or set(words(b))
    if not wa or not wb:
        return True  # nothing to compare: don't second-guess
    small = min(wa, wb, key=len)
    return len(wa & wb) * 2 >= len(small)


def shows_avoided(entry: LibraryEntry, avoid: str) -> bool:
    """True if the entry's own example uses the student's problem (the
    tutor's 'avoid' text), which the animation must never show."""
    if not avoid.strip():
        return False
    shown = _compact(entry.example + " " + entry.description)
    for item in re.split(r"[,;]|\band\b|\bor\b", avoid):
        item = _compact(item)
        # Single digits/letters match everything; only real expressions count.
        if len(item) >= 3 and item in shown:
            return True
    return False


# ---------- Asking a model to pick ----------

ChooseFn = Callable[[str, list[LibraryEntry]], Awaitable[str | None]]

CHOOSE_PROMPT = (
    "An AI tutor wants a short animation to help a stuck student. "
    "Prebuilt animations already exist; using one saves a minute of drawing. "
    "First work out the core idea the student needs: the method or concept "
    "the problem is really about in its course and unit (for 'find f\'(x) for "
    "4x^3 - 5x + 7' in a derivatives unit that is the power rule, not "
    "combining constants). Then pick the prebuilt animation that teaches that "
    "SAME idea well enough that showing it would help the student just as "
    "much. A clip on a related topic, a neighbouring step, or the same words "
    "used for a different idea is not enough: answer none, and a new "
    "animation will be drawn for exactly this idea.\n\n"
    "<request>\n{request}\n</request>\n\n"
    "Prebuilt animations:\n{candidates}\n\n"
    'Reply with JSON only: {{"core_idea": "the idea in a few words", '
    '"id": "<one id from the list>" or "none", '
    '"fit": "exact" if it teaches that very idea, "partial" if only related, "none", '
    '"why": "one short sentence"}}'
)


def choose_prompt(request: str, candidates: list[LibraryEntry]) -> str:
    lines = [f"- {e.id}: {e.title}. Teaches: {e.concept}. Shows: {e.description}" for e in candidates]
    return CHOOSE_PROMPT.format(request=request.strip(), candidates="\n".join(lines))


def parse_choice(text: str, candidates: list[LibraryEntry]) -> str | None:
    """The chosen id, "" for an explicit none (or a fit that is not
    exact), or None if unreadable."""
    full = parse_choice_full(text, candidates)
    if full is None:
        return None
    return full["id"] if full["fit"] == "exact" else ""


def parse_choice_full(text: str, candidates: list[LibraryEntry]) -> dict | None:
    """{"id", "fit", "why", "core_idea"} from the model's reply, or None
    if unreadable. A reply without "fit" counts as exact."""
    text = (text or "").strip()
    try:
        data = json.loads(text[text.find("{"): text.rfind("}") + 1])
        choice = str(data.get("id") or "").strip()
        fit = str(data.get("fit") or "").strip().lower()
        why = " ".join(str(data.get("why") or "").split())[:200]
        core = " ".join(str(data.get("core_idea") or "").split())[:120]
    except (ValueError, TypeError, AttributeError):
        return None
    if choice.lower() in ("", "none", "null"):
        return {"id": "", "fit": fit or "none", "why": why, "core_idea": core}
    if not any(e.id == choice for e in candidates):
        return None
    return {"id": choice, "fit": fit or "exact", "why": why, "core_idea": core}


def _as_choice(answer: Any) -> dict | None:
    """A chooser may answer a bare id ("" = none) or a parse_choice_full dict."""
    if answer is None:
        return None
    if isinstance(answer, dict):
        return answer
    choice = str(answer)
    return {"id": choice, "fit": "exact" if choice else "none", "why": "", "core_idea": ""}


def gemini_library_chooser(client: Any, model: str = DEFAULT_MATCH_MODEL) -> ChooseFn:
    from google.genai import types

    config = types.GenerateContentConfig(temperature=0.0, response_mime_type="application/json")

    async def choose(request: str, candidates: list[LibraryEntry]) -> dict | None:
        response = await client.aio.models.generate_content(
            model=model, contents=[choose_prompt(request, candidates)], config=config
        )
        return parse_choice_full(response.text or "", candidates)

    return choose


class LibraryMatcher:
    """Finds a rendered library animation for a tutor's request."""

    def __init__(self, library: AnimationLibrary, choose: ChooseFn | None = None, *, timeout: float = MATCH_TIMEOUT) -> None:
        self.library = library
        self._choose = choose
        self.timeout = timeout
        self.last = Match("")

    async def find(
        self, concept: str, plan: str = "", avoid: str = "", context: MatchContext | None = None
    ) -> LibraryEntry | None:
        """The clip to play, or None. How it was decided is left in
        ``self.last``."""
        query = f"{concept} {plan}".strip()
        self.last = Match(query)
        if not query:
            return None
        found = [
            (s, e) for s, e in self.library.shortlist(query, context=context)
            if s >= MIN_SCORE and not shows_avoided(e, avoid)
        ]
        self.last.candidates = tuple(f"{e.id} {s:.2f}" for s, e in found)
        if not found:
            self.last.why = "no clip shares enough words with the idea"
            return None
        if self._choose is not None:
            request = f"Idea: {concept}\nWhat it should show: {plan or '(not given)'}"
            if context:
                request += "\n" + context.text()
            try:
                answer = await asyncio.wait_for(self._choose(request, [e for _, e in found]), self.timeout)
            except Exception as err:  # noqa: BLE001
                log.warning("[animations] library match call failed (%s); using word match", err)
            else:
                choice = _as_choice(answer)
                if choice is not None:
                    self.last.fit, self.last.why = choice["fit"], choice["why"]
                    if choice["core_idea"]:
                        self.last.why = f"core idea {choice['core_idea']!r}. {self.last.why}".strip()
                    if not choice["id"] or choice["fit"] != "exact":
                        return None
                    self.last.entry = self.library.get(choice["id"])
                    return self.last.entry
        # No model answer: only trust a match that names the idea outright.
        best_score, best = found[0]
        if best_score >= STRONG_SCORE and self.library.names_it(best, query):
            self.last.entry, self.last.fit = best, "word match"
            self.last.why = f"names {best.title!r}"
            return best
        self.last.why = "no model to judge, and no clip names the idea outright"
        return None


def load_matcher(client: Any = None) -> LibraryMatcher | None:
    """The server's matcher, or None when the library is off or has no
    rendered videos yet."""
    if not LIBRARY_ENABLED:
        return None
    library = AnimationLibrary.load()
    rendered = library.rendered()
    log.info("[animations] library: %d of %d animations rendered", len(rendered), len(library.entries))
    if not rendered:
        return None
    choose = gemini_library_chooser(client) if client is not None else None
    return LibraryMatcher(library, choose)


def ready_topics() -> list[str]:
    """Short names of the library animations that can play right now, for
    the tutor's prompt ("the chain rule as linked gears" etc.)."""
    if not LIBRARY_ENABLED:
        return []
    return [short_title(e.title) for e in AnimationLibrary.load().rendered()]


def short_title(title: str) -> str:
    """"Riemann sums: left, right and midpoint" -> "Riemann sums". With
    hundreds of animations across the AP courses, the prompt lists just
    the idea; the matcher still finds the entry from it."""
    head = title.split(":", 1)[0].strip()
    return head if ":" in title and len(head) >= 8 else title


def rendered_count() -> int:
    """How many library videos exist (0 when the library is off)."""
    if not LIBRARY_ENABLED:
        return 0
    return len(AnimationLibrary.load().rendered())
