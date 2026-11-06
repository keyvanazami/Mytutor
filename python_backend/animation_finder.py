"""Finding an animation that already exists for what the tutor asked:
a prebuilt library clip first (animation_library.py), then a clip drawn
earlier and saved (animation_store.py). Only an exact fit counts; the
matcher judges it against the problem's core idea when it gets a
MatchContext.

AnimationStudio (animations.py) asks here before drawing anything, for
explainWithAnimation and for the prepared clip (animation_prebuild.py),
so both use the same finder. Each request's answer is remembered, so
asking again costs nothing, and ``why_for`` says how it was decided (the
Debug panel shows it).
"""
from __future__ import annotations

import hashlib
import logging
from typing import Callable

from .animation_library import ChooseFn, LibraryMatcher, MatchContext
from .animation_store import REUSE_ENABLED, AnimationStore

log = logging.getLogger("python_backend.animations")


class AnimationFinder:
    def __init__(
        self,
        library: LibraryMatcher | None,
        store: AnimationStore,
        key_for: Callable[[str, str, str], str],
        saved_choose: ChooseFn | None = None,
        reuse: Callable[[], bool] = lambda: REUSE_ENABLED,
    ) -> None:
        self.library = library
        self.store = store
        self._key_for = key_for
        self._reuse = reuse  # ANIMATION_REUSE, read at each lookup
        # The saved clips are matched with the library's model pick.
        self._saved_choose = saved_choose if saved_choose is not None else getattr(library, "_choose", None)
        self._hits: dict[str, str] = {}  # request key -> video key ("" = none)
        self._hit_ids: dict[str, str] = {}  # request key -> library id, or "saved-<key>"
        self._why: dict[str, str] = {}  # request key -> why that clip (or none) was chosen

    async def lookup(
        self, concept: str, plan: str = "", avoid: str = "", context: MatchContext | None = None
    ) -> str | None:
        """The video key of a library clip, or else of a saved one, for
        this idea; None if neither has it."""
        if self.library is None and not self._reuse_saved:
            return None
        key = self._request_key(concept, plan, avoid, context)
        if key not in self._hits:
            try:
                entry, why = await self._find(concept, plan, avoid, context)
            except Exception:  # noqa: BLE001
                log.exception("library lookup failed")
                return None  # not remembered: try again next time
            self._hits[key] = entry.key if entry is not None else ""
            self._hit_ids[key] = entry.id if entry is not None else ""
            self._why[key] = why
            log.info("[animations] lookup for %r: %s", concept, why)
        return self._hits[key] or None

    def why_for(self, concept: str, plan: str = "", avoid: str = "", context: MatchContext | None = None) -> str:
        """How the last lookup for this request was decided ('' if none ran)."""
        return self._why.get(self._request_key(concept, plan, avoid, context), "")

    def hit_id(self, concept: str, plan: str = "", avoid: str = "", context: MatchContext | None = None) -> str:
        """The library id of the clip the last lookup found ('' if none)."""
        return self._hit_ids.get(self._request_key(concept, plan, avoid, context), "")

    def _request_key(self, concept: str, plan: str, avoid: str, context: MatchContext | None) -> str:
        key = self._key_for(concept, plan, avoid)
        if context:
            key += "|" + hashlib.sha256(context.cache_part().encode("utf-8")).hexdigest()[:8]
        return key

    @property
    def _reuse_saved(self) -> bool:
        return self._reuse() and bool(self.store.all())

    async def _find(self, concept: str, plan: str, avoid: str, context: MatchContext | None = None):
        """(entry or None, why) over the library, then the saved clips."""
        notes = []
        if self.library is not None:
            entry = await self.library.find(concept, plan, avoid, context)
            if entry is not None and self.library.library.has_video(entry):
                return entry, "library " + self.library.last.summary()
            notes.append("library: " + self.library.last.summary())
        if self._reuse_saved:
            saved = LibraryMatcher(self.store.as_library(), self._saved_choose)
            entry = await saved.find(concept, plan, avoid, context)
            if entry is not None and self.store.video_path(entry.key).is_file():
                return entry, "saved clip " + saved.last.summary()
            notes.append("saved: " + saved.last.summary())
        return None, "; ".join(notes) + "; drawing a new one"
