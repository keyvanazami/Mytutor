# Grounding AP help in what the student has covered

When the tutor knows which AP course and unit a student is on, it keeps
every hint, tip, example and board to the material the student has
already covered, in the order College Board's Course and Exam
Description (CED) teaches it. A Precalculus unit 1 problem gets no
derivatives or limits; a Calculus unit 2 limit gets no L'Hospital's rule
(unit 4); AP Physics 1 gets no calculus.

## The data: `curriculum/`

One JSON file per AP course, plus `curriculum/index.json` listing them.
Only the structure is stored (unit and topic numbers and titles), not
CED prose.

```json
{
  "id": "calc",
  "name": "AP Calculus AB and BC",
  "ced": "Effective Fall 2020",
  "sources": {"ced_pdf": "https://apcentral.collegeboard.org/...pdf",
              "course_page": "https://apcentral.collegeboard.org/courses/ap-calculus-ab"},
  "fetched": "2026-11-05",
  "aliases": ["calc", "calculus", "calculus ab", "..."],
  "assumes": "Precalculus (functions, exponentials and logarithms, trigonometry).",
  "units": [
    {"number": 1, "title": "Limits and Continuity",
     "topics": [{"code": "1.1", "title": "Introducing Calculus: Can Change Occur at an Instant?"}]},
    {"number": 9, "title": "Parametric Equations, ...", "bc_only": true, "topics": ["..."]}
  ]
}
```

- `id`: the key other code joins on (animation scene META `course_ids`,
  practice unit ids). Ids: precalc, calc, stats, physics-1, physics-2,
  physics-c-mech, physics-c-em, chemistry, biology,
  environmental-science, computer-science-a,
  computer-science-principles, macroeconomics, microeconomics,
  psychology, human-geography, us-government, music-theory.
- `units` are in CED order; `number` is the CED's own number (AP Physics
  2 starts at unit 9, Physics C: E&M at unit 8, as their CEDs do).
- `code` is the topic number as the CED prints it ("1.1"; the animation
  library writes Precalculus ones as "P 1.1").
- `bc_only` (Calculus only) on a unit or topic: left out for an AB
  student. `assessed: false` marks a unit not on the exam (Precalculus
  unit 4).
- `unverified: true` on a topic: its title was not in the CED text we
  could read and was filled from the previous edition or the parallel
  wording of its neighbours. The refresh script clears it once it sees
  the title. 61 of 1,018 topics carry it (Calculus 28, Environmental
  Science 15, Statistics 9, Physics 1 4, Human Geography 4, Micro 1).
- `assumes`: our one-line summary of what the course expects from
  before (for "no calculus in AP Physics 1"), not CED text.
- `unit_word` / `any_order`: AP Computer Science Principles has "Big
  Ideas" taught in any order, so only the named one counts as covered.
- `legacy_units` (Statistics): College Board replaced the nine-unit 2020
  Statistics CED with a five-unit one effective fall 2026. The animation
  library and practice bank still number Stats units the 2020 way
  ("stats-7" = means), so each old unit maps to the 2026 unit that holds
  its content (old 7 -> new 4), and grounding uses the 2026 order.

Editions in the data: Precalculus, Statistics, Environmental Science,
Macro, Micro, US Government and Music Theory are the fall 2026 CEDs;
Biology and Computer Science A fall 2025; the four Physics courses,
Chemistry and Psychology fall 2024; CSP fall 2023; Calculus and Human
Geography fall 2020.

## Refreshing: `scripts/fetch_curriculum.py`

```
pip install pypdf                               # only the script needs it
python scripts/fetch_curriculum.py --check      # report differences
python scripts/fetch_curriculum.py              # write them
python scripts/fetch_curriculum.py calc --pdf calc=~/Downloads/ced.pdf
```

It downloads each course's `sources.ced_pdf` (cached in
`data/curriculum-cache/`), reads the `UNIT n` / `TOPIC n.m` headings,
replaces changed titles, adds new topics, clears `unverified`, and
reports headings it could not find, leaving those as they were. Our own
fields are kept. When a new CED edition appears at a new address, put
the URL in `sources.ced_pdf` and `ced`, then run it. The cloud sandbox
these files were built in cannot reach collegeboard.org, so the first
seed came from reading the PDFs through a web reader; run the script on
a normal connection to confirm it.

## How the tutor gets it

`python_backend/curriculum.py` loads the files and builds the note.

1. **Practice picks** (board picker, Courses menu, `givePracticeProblem`):
   `practice.py` maps the unit id to a level and adds `grounding` to the
   tool result or tap note, once per unit change.
2. **Homework**: the tutor calls `setCourseUnit(course, unit)` when the
   page or the student shows it ("AP Calc AB, Unit 3 worksheet"). The
   browser forwards it like the practice tools; `tutor_session.py`
   answers with the grounding. The system prompt (`GROUNDING_RULES`)
   says to call it quietly, to ask once for the unit if it is clearly AP
   work and the unit is unknown, and otherwise to keep to basic methods.

The note (`grounding_note`) lists what the course assumes, the earlier
units' topics, this unit's topics, the next unit's topics by name (so
the tutor recognises a later method) and the later unit titles, then the
rule: use only covered topics, take the route this unit teaches, accept
a later method the student brings up but never introduce one. A whole
unit counts as covered, since we can't tell which topic within it the
class has reached.

Tests: `tests/python/test_curriculum.py`.
