# Saved generated animations

Every Manim animation the tutor draws at runtime is kept, with a record of
what it was made for, so a later request (in the same session, a later
session, or after a server restart) plays it again instead of paying for a
Gemini call and 30 to 90 seconds of rendering.

Code: `python_backend/animation_store.py`, wired into `AnimationStudio`
(`animations.py`) and the background prebuild (`animation_prebuild.py`).
Tests: `tests/python/test_animation_store.py`.

## What is saved

Both kinds of generated animation are saved: the ones the tutor asks for
live with `explainWithAnimation`, and the ones drawn ahead of time for the
student's current problem. Each lives in `ANIMATION_DIR`
(default `data/animations/`, git-ignored) as three files:

| File | What |
| --- | --- |
| `<key>.mp4` | the video (as before) |
| `<key>.py` | the Manim scene code that made it (as before) |
| `<key>.json` | the metadata record (new) |

The record:

| Field | Meaning |
| --- | --- |
| `key` | 16-hex cache key, also the `/api/animations/<key>.mp4` URL |
| `concept`, `plan`, `avoid` | the request: idea, what to show, the student's numbers to keep out |
| `source` | `live` (explainWithAnimation) or `prebuild` |
| `problem`, `problem_fingerprint` | the homework problem it was prepared for (prebuild, or a live clip later reused for one) |
| `course`, `unit` | from practice mode, when the student picked a course/unit |
| `nearest_library` | the closest hand-written library animation by word match, as a rough topic label |
| `session_id` | the Debug capture id (`data/captures/<id>.jsonl`), when Debug was on |
| `model`, `generator_version`, `latex`, `quality` | how it was made |
| `attempts`, `render_seconds` | 2 attempts means the first render failed and was fixed |
| `duration_seconds`, `video_bytes` | measured after rendering (duration needs `ffprobe`, which comes with ffmpeg) |
| `created_at`, `uses`, `last_used_at` | when it was made and how often it was played again |
| `critic`, `revised` | the critic's verdict (`verdict`, `major`, `minor`, `summary`, `model`, `seconds`) and whether a major issue led to the one re-render; `{}` when it was not reviewed |

Unknown fields are ignored when reading, so the record can grow.

## The critic

A freshly rendered clip is watched by a critic model (`animation_critic.py`)
before it is kept: the MP4 and its scene code go to Gemini with the concept,
plan and the student's numbers to avoid. Major issues (wrong math,
overlapping or unreadable text, parts off screen, the student's numbers or
answer shown, the idea not taught, a near-empty clip) trigger exactly one
revise-and-re-render pass; the revised video replaces the first only if it
passes the code check and renders, and it is not critiqued again. Minor
issues are only recorded. A critic error or timeout lets the clip through.

Only new renders are reviewed: library clips, saved clips played again and
identical cached requests are not. By default only prebuilds are reviewed,
since nobody is waiting on them; live `explainWithAnimation` requests skip the
critic unless `ANIMATION_CRITIC_LIVE=1`. The verdict shows in the Debug
panel's event log (`{critic: ...}` after "prepared animation ready" or
"animation ready") and in the prepared-animation status tooltip.

Knobs: `ANIMATION_CRITIC=0` turns it off, `ANIMATION_CRITIC_LIVE=1`,
`GEMINI_CRITIC_MODEL`, `ANIMATION_CRITIC_TIMEOUT` (seconds, default 60).

## How it is reused

When the tutor asks for an animation the studio checks, in order:

1. **The same request** (identical concept/plan/avoid): the cached video
   plays at once. This already existed; it now also counts a use.
2. **The hand-written library** (`animation_library/`), as before.
3. **Saved clips**: the saved records are turned into library entries and
   searched the same way as the library (word shortlist, then a small
   Gemini call picks one or says none). So "completing the square to solve
   a quadratic" finds a clip saved for "completing the square". A clip whose
   scene text shows the new student's numbers (their `avoid` text) is
   skipped, so the Socratic rule still holds.
4. Otherwise a new scene is written and rendered, and saved.

For prepared animations, the problem fingerprint goes into the record, and
the studio rebuilds its problem-to-video map from the records at start-up,
so the same homework problem plays its earlier animation after a restart
(before, that map was lost when the server stopped).

Gating is unchanged: the per-session caps, when the tutor may offer an
animation, and the prebuild limits work exactly as before. A reused clip
counts toward `ANIMATIONS_PER_SESSION` like any other. If manim is not
installed but saved clips (or library videos) exist, explainWithAnimation
stays on and only plays those.

## Knobs and tools

* `ANIMATION_REUSE=0` keeps saving records but stops matching saved clips
  to differently worded requests (an identical request still plays the
  cached video).
* `ANIMATION_DIR` moves the folder.
* `python scripts/saved_animations.py` lists the saved clips (newest first);
  `--json` dumps every record; `<key>` shows one record and its file paths.

Videos made before this change have no `.json` and are not offered for
other wordings (an identical request still finds them).

## Not done (yet)

* Promoting a good saved clip into the hand-written library
  (`animation_library/scenes`, with a META block) is still by hand: copy
  `<key>.py`, add META, run `scripts/animation_library.py index`.
* No pruning: the folder grows by one ~1 MB clip per new animation. Delete
  `<key>.*` to drop one; `uses` shows which are worth keeping.
* Saved clips are local to the machine; copy `data/animations/` to move them.

## How a clip is chosen (core-concept matching)

Added 2026-11-06 after a live session (Debug capture
`20261105T235356Z-f295dc`) played an "additive identity" clip when the
tutor asked for the power rule on `f(x) = 4x^3 - 5x + 7`. Two things went
wrong: the prebuilder took the student's working line (`12x^2 - 5 + 7`)
for the problem, and `usePrepared` played whatever was prepared without
checking it was about the idea the tutor asked for.

Now:

- The session passes what it knows (`MatchContext`: practice course id
  and name, unit or setCourseUnit level, the problem on the board) to the
  prebuilder and to every library/saved lookup.
- A practice problem is identified the moment it goes on the board
  (`AnimationPrebuilder.see_board_problem`), and the identify prompt says
  the handwriting is the student's attempt, never the problem, and asks
  for the CORE idea the problem tests in its unit.
- With a course known, the word shortlist leaves out other courses' clips
  (unless the course has no match at all).
- The model pick sees the problem and course, names the core idea, and
  rates the fit `exact` / `partial` / `none`; only `exact` is used. Anything
  else falls through to drawing a fresh animation for exactly that idea.
- `usePrepared` is ignored when the prepared clip's idea doesn't match the
  tutor's `concept` (`animation_library.same_idea`), and the asked-for
  animation is looked up or drawn instead.
- Debug panel: "prepared animation ..." and "animation ready ..." lines
  show the problem, the clip id, and why it was (or wasn't) picked
  (hover the prepared-animation line for the reason). The same reason is
  written to the Debug capture as `animation` / `animation_prebuild`
  events.
- Saved clips now record `course_id` so the course filter works for them
  too (older clips have only `course`, which also matches by name).

## Tutorial button

When the prebuilder has a clip ready for the current problem (drawn for
it, or a library/saved clip the model judged an exact fit), the board
shows a small "▶ Tutorial" button in its bottom-left corner
(`animation_prebuild` state `ready` with `current: true`). Any other state
hides it, as does a live animation being drawn or the session stopping.

Tapping it sends `tutorial_request`; `TutorSession.play_tutorial` plays the
clip like `explainWithAnimation` (on the dark card, `animation_ready` with
`tutorial: true`) and marks it shown, so the tutor's `usePrepared` offer is
refused afterwards. The browser answers `animation_shown` with
`by: "student"`, and the tutor gets `tutorial_text`/`tutorial_note`
(animations.py): the student opened it, do not offer it again. The student
can tap again to replay.

## Back to the problem

When any clip on the board finishes (`explainWithAnimation`, a library or
saved clip, or the Tutorial button), a "← Back to the problem" pill appears
in the same bottom-left spot (the Tutorial button hides while it shows).
Tapping it puts back the board from just before the clip, problem, steps
and highlights included, since a board is one whole picture
(`boardToReturnTo` in board-render.js keeps it, also across two clips in a
row). Anything else the tutor puts on the board drops the way back. The
browser sends `animation_back` and the tutor gets `back_note` (no reply):
the student is back on their problem, carry on from there.
