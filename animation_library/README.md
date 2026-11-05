# Prebuilt animation library

Short (about 25 second) Manim animations for **AP Precalculus** (units 1 to 3),
**AP Calculus AB/BC** (units 1 to 10), **AP Statistics** (units 1 to 9), and the
sciences, computer science, economics, psychology, human geography, US government
and music theory courses (see CURRICULUM.md), drawn on the same chalkboard green as
the tutor's board. The tutor looks here before it asks a model to write a new
animation; see "Math animations" in the main README.

- `scenes/<unit>/<id>.py`: one scene per file, with a `META` dict (id, title,
  courses, unit, CED topics, concept, description, tags, aliases, the example
  it uses) and one scene class. Scenes use Text only, so no LaTeX is needed.
- `scenes/style.py`: the shared look (board colour, chalk colours, captions,
  axes with text numbers, fractions) and diagram helpers (boxes and arrows,
  force vectors, blocks, springs, atoms, code panels, tables, economics axes).
- Unit names are "<Prefix> <CED unit number>: <CED unit title>"; the prefixes
  and course names are listed in `scripts/animation_library.py` (COURSES,
  UNIT_ORDER). `ced_topics` are the CED topic codes; the index adds
  `course_ids` matching `curriculum/<id>.json`.
- `index.json`: built from the `META` dicts; the server matches against it.
  Don't edit it by hand.
- `CURRICULUM.md`: the same list grouped by course unit, for people.
- `videos/<id>.mp4`: rendered locally, ignored by git.

```bash
python scripts/animation_library.py index     # after adding or editing a scene
python scripts/animation_library.py render    # render all missing videos (needs manim)
python scripts/animation_library.py status
```

Rules every scene follows, like the generated ones: teach the general idea
with its own example (never a student's problem or answer), a few short
captions that end on a question sending the student back to their own step,
big type, nothing off the board. Each ends with a prompt like "What is the
inside function in your problem?".
