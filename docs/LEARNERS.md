# Learners, practice history and the skill tree

Each child gets a learner profile. Practice never repeats a problem a
learner already did, and the tutor knows which College Board topics they
have got and which they are still working on.

## On the board

The name chip at the left of the top bar shows who is learning. Tap it to
switch; it is locked while a session is live. The pick is remembered on
the device (`localStorage` `mytutor.learner`) and sent as `?learner=<id>`
on `/ws`. A learner's avatar comes with them when you switch, and recent
courses are kept per learner. In the Courses menu, each unit tile carries
a small dot: a quarter for "working on it", half for "getting there",
full for "got it", no dot for not started. No numbers are shown to the
student.

"Manage learners…" opens the parent page (PIN): add, rename, make
default, reset history, delete, and each learner's **Skills** page:

- a profile card: problems, % solved on their own (practice only, skips left
  out), topics got / tried, days practised, a bar of how much help problems
  took, and a "Topics over time" chart (topics tried and got at the end of
  each day, mastery replayed from the history; last 90 days);
- a skill map per course: a column per unit, a node per topic in College
  Board order, coloured by state, with lines only for prerequisites that skip
  ahead (the topic before and the end of the unit before are implied);
  links into other courses are listed under it. "Topic by topic" opens the
  dot list;
- recent practice.

Builders in `frontend/parent-skills.js`, data from `mastery.profile_summary`.

## Storage

`data/learners/` (git-ignored, `LEARNERS_DIR`), see `python_backend/learners.py`:

    index.json           {"learners": [ids], "default": id}
    <id>/profile.json    name, avatar, voices, recent_courses
    <id>/history.jsonl   events, only ever appended

Events: `served` (a problem went on the board: bank id or `own:<hash>`
for one the tutor wrote, with its text), `result` (how it went),
`homework` (a problem from a homework session's parent report). Mastery
is computed from the history each time, so changing the maths needs no
migration. On first start the server makes one learner named after the
parent page's student name (or "Student").

## Skill tree

`python_backend/skill_tree.py`. One skill per CED topic in
`curriculum/<course>.json` (1,018), id `course/code`, e.g. `calc/2.7`.
Prerequisites: by default the topic before it (a unit's first topic
needs the last topic of the unit before; CS Principles' Big Ideas only
chain within a Big Idea). `curriculum/skills/<course>.json` `prereqs`
replaces the default for the codes it lists and may point into another
course (`calc/2.7` needs `precalc/2.11` and `precalc/3.4`). Hand-written
for calc, physics-2, physics-c-mech and physics-c-em so far;
`scripts/build_skill_tree.py edges <course>` asks Gemini for a full set
to review.

`curriculum/skills/problems.json` tags every bank problem with 1-3
skills. `scripts/build_skill_tree.py tags` rebuilds it: a word-overlap
guess, overridden by the hand-checked `OVERRIDES` in the script. A test
fails when the file is stale, so after adding problems run it and check
their lines. Problems the tutor writes are tagged by the same guess.

## Knowledge tracing

`python_backend/mastery.py`: Bayesian Knowledge Tracing per skill, one
parameter set (prior 0.15, learn 0.15, slip 0.10, guess 0.20, 0.10 for
exam-style problems). The tutor never gives answers, so the outcome is
how much help it took:

| outcome | counts as | weight |
| --- | --- | --- |
| `alone` (no hints, or only a pointing question) | right | 1 |
| `hints` (the rule or a worked example) | half right | 1 |
| `shown_steps` (most steps broken down) | wrong | 1 |
| `skipped` (gave up, or the next problem came first) | wrong | 0.5 |
| homework problem from the parent report | as above | 0.5 |

States: not started, working on it (< 0.4), getting there (< 0.85), got
it. A first "got it" nudges the topic's prerequisites up a little.

## What the tutor does with it

- `recordPracticeResult(outcome, hints?)`, a server tool that draws
  nothing: called once when a practice problem ends. If the tutor puts
  up the next problem without it, the last one counts as `skipped`.
- `givePracticeProblem` skips the learner's whole history. Without a
  unit it picks the next topic in the course they are on (or did last):
  the weakest topic whose prerequisites are not weak, within the units
  covered in class when `setCourseUnit` said so. The first problem's
  level follows the topic's mastery. The result's `why` names the topic.
  When the bank runs out, the write-your-own message lists the problems
  the tutor already wrote for this learner.
- The system prompt ends with a short learner note (`mastery.tutor_note`):
  their name, last course and unit, up to three topics got and three
  still being worked on, and to start one rung lower on the hint ladder
  on those. Never mention scores.
- Homework: when reports are on and `setCourseUnit` named the unit (and
  no practice problem was served), the report tags each problem with
  covered topics, and those outcomes go into the history at half weight.

## API

| route | PIN | what |
| --- | --- | --- |
| `GET /api/learners` | no | names, avatars, default (the board chip) |
| `POST /api/learners` | yes | add `{name}` |
| `PUT /api/learners/{id}` | yes | rename, `default: true`, preferences |
| `PUT /api/learners/{id}/prefs` | no | avatar, voices, recent courses only |
| `DELETE /api/learners/{id}` | yes | learner and history |
| `POST /api/learners/{id}/reset` | yes | clear history, keep profile |
| `GET /api/learners/{id}/mastery?course=` | yes | topic states (all practised courses without `course`) |
| `GET /api/learners/{id}/history` | yes | recent events, newest first |
| `GET /api/learners/{id}/profile` | yes | totals, outcomes, independence, per-course counts, day-by-day timeline |
| `GET /api/practice/catalog?learner=` | no | picker boards with unit dots |
| `GET /api/skills/{course}` | no | the course's skill tree |

Tests: `tests/python/test_learners.py`, `tests/learner-menu.test.js`,
`tests/parent-skills.test.js`, the board smoke test.
