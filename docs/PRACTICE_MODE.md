# Practice mode

When the student says something like "I want to practice", the tutor puts
a picker on the blackboard with the courses we have catalogued, then the
units of the chosen course, then a problem from the chosen unit. The
student can tap a tile on the board (iPad) or just say it.

## Courses menu

The top bar's **Courses** button shows the same course picker at any
time. During a session it goes through the server (`practice_pick` with
`open`) so the tutor knows and asks which course. Before Start, the
pickers come from `GET /api/practice/catalog` and the student can browse
them; tapping a unit starts a session, and once the tutor's greeting is
over the board sends that unit (`pending`), so the session opens on its
first problem.

The course picker is grouped by subject (Math, Science, Computer science,
Social science, Arts: `SUBJECTS` / `COURSE_SUBJECT` in
`python_backend/practice.py`) and tiles use short names (`COURSE_SHORT`,
the heading says AP). Above the groups there is a search box (matches the
start of words in the name, blurb, subject and the course's aliases, so
"phys c" or "chem" work; Enter picks a single match) and subject chips to
narrow the list. The last three courses the student picked on this device
(`localStorage` `mytutor.recentCourses`) are pinned in a "Recent" group on
top. The same picker shows whether the Courses button or the tutor
(`showPracticeMenu`) opened it. The grouping helpers are pure functions in
`frontend/board-render.js` (`groupPracticeItems`, `matchPracticeItem`,
`withRecentCourses`, `rememberCourse`, `courseOfUnit`).

## What is catalogued

The courses and units come from the animation library index
(`animation_library/index.json`), so practice uses the same College Board
unit list as the animations:

- AP Precalculus, units 1-3
- AP Calculus AB / BC, units 1-10 (9 and 10 are marked "BC only")
- AP Statistics, units 1-9
- AP Physics 1, units 1-8, and AP Physics C: Mechanics, units 1-7 (they
  share the "Mech" scenes; C Mechanics has extra calculus ones)
- AP Physics 2, units 9-15, and AP Physics C: E&M, units 8-13 (CED numbering)
- AP Chemistry 1-9, AP Biology 1-8, AP Environmental Science 1-9
- AP Computer Science A 1-4 (2025 CED), AP Computer Science Principles 1-5
- AP Microeconomics 1-6, AP Macroeconomics 1-6 (unit 1 shared with micro)
- AP Psychology 1-5, AP Human Geography 1-7, AP US Government 1-5,
  AP Music Theory 1 and 3

Which library units feed which course is `COURSES` in
`python_backend/practice.py` (unit-name prefix plus the scene's course
list).

Add a unit to the library and it shows up in the picker; give it problems
in the bank too.

## Where the problems come from

`python_backend/practice_problems.py` holds hand-written math problems, 3
to 6 per unit, and `python_backend/practice_bank/<course id>.py` the other
courses' (2 to 7 per unit; a problem may list `also` units it suits), each with a level (1 warm-up, 2 standard, 3 exam style) and an
answer the tutor uses only to check work. A session starts at a warm-up
and moves with the tutor's `difficulty` (`easier`, `same`, `harder`),
never repeating a problem. When a unit runs out, or the student asks for
a topic the bank lacks, the tool asks the live tutor to write one in the
same style and pass it back as `ownProblem`; it then goes on the board
the same way. No extra model call or latency.

## How it fits together

- Tools (declared in `tutor_mode.py`): `showPracticeMenu(course?)` and
  `givePracticeProblem(unit, topic?, difficulty?, ownProblem?)`.
- The browser (`frontend/board.js`) passes those calls to the server as
  `practice_request`. `tutor_session.py` asks `practice.py` for the board
  and the result, sends the board (`practice_board`) and answers the call.
- A tap on a tile sends `practice_pick`; the server shows the next board
  and sends the tutor a note (with the problem and answer when a unit was
  picked) so it carries on talking.
- `frontend/board-render.js` draws `practice_menu` (tiles) and
  `practice_problem` (unit heading, level, problem with KaTeX) boards.

## Per learner

With a learner picked (the board's name chip), "never repeating" holds
across sessions, `givePracticeProblem` may leave out the unit to get the
next topic for that learner, and the tutor reports each problem with
`recordPracticeResult`. See [LEARNERS.md](LEARNERS.md).

## Socratic rules while practising

The usual rules hold. The prompt (`practice_rules` in `practice.py`)
adds: the answer is only for checking, never said or shown; read the
problem out, then let them work on paper quietly; hints only when asked,
stuck, or the page shows a mistake; when they finish, the check-it
question, then offer another one (harder if it went smoothly, same if it
took a lot of help, easier after two hard ones) or a different unit.

Tests: `tests/python/test_practice.py`, `tests/practice-board.test.js`.
