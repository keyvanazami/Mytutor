# MyTutor

A live AI homework tutor. The student works on paper under a cheap USB
camera; the tutor (Gemini Live, or OpenAI Realtime) listens, talks the
student through the problem Socratic style, reads their page, and draws
on a blackboard shown on an iPad, phone or computer browser.

**The board (`/`).** One Start button opens a
live voice session (`/ws`, Gemini Live or OpenAI Realtime).
The student works on paper; the tutor talks, calls `lookAtPaper` to see
the overhead camera, and puts text, LaTeX or (animated) SVG on a full-
screen blackboard with `showOnBoard` / `clearBoard`. The page also
pushes one photo of the page each time the student starts to answer
(`frontend/paper-watch.js`; skipped if the page has not changed, and
switchable in Debug), and again if they pause and start talking again at
least 4 s later with a changed page ("ok, can you look now?"), so the page is being read while they talk and the
tutor already has the latest work when they finish. If the student switches to another window or
tab for 20 s the tutor is told, and welcomes them back on return; time
away shows in the parent report (`frontend/focus-watch.js`). A buzzing brain shows while it is thinking. **Debug** (or `?debug=1`) opens a side panel
with the voice model picker, camera status and last photo, transcript
and event log.

The back end is **Python (FastAPI + google-genai)** in
[`python_backend/`](./python_backend/); the front end is plain ES
modules in [`frontend/`](./frontend/), no build step. How the pieces fit
together: [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md).

## Prerequisites

- **Python 3.11+** for the server
- **Node.js 24+** for `npm start` (a launcher) and the JS tests
- A **Gemini API key** from <https://ai.google.dev> (an OpenAI key is optional)
- Chrome, Edge or Safari with microphone and camera access

## Setup

```bash
python -m venv .venv
.venv/bin/pip install -r python_backend/requirements.txt
cp .env.example .env
# then edit .env and set GEMINI_API_KEY=...
```

Every setting the server reads is listed, with its default, in
[`python_backend/settings.py`](./python_backend/settings.py);
`.venv/bin/python -m python_backend.settings` prints the values in effect.

## Run

```bash
.venv/bin/python -m python_backend     # or: npm start
```

Open <http://localhost:3000> (or the `PORT` in `.env`).

### Use it from an iPad

Browsers only give a page the microphone and camera over HTTPS (or on
`localhost`), so an iPad opening `http://<computer>:3000` gets neither.
Serve HTTPS with a local certificate:

1. Install [mkcert](https://github.com/FiloSottile/mkcert#installation)
   and run `scripts/make-cert.sh`. It writes `certs/mytutor.pem` and
   `certs/mytutor-key.pem` for this computer's name and LAN address.
2. Add to `.env`:
   ```
   SSL_CERTFILE=certs/mytutor.pem
   SSL_KEYFILE=certs/mytutor-key.pem
   ```
3. Trust the certificate on the iPad once: AirDrop the `rootCA.pem` the
   script points to, install the profile under **Settings > General > VPN &
   Device Management**, then turn on full trust under **Settings > General >
   About > Certificate Trust Settings**.
4. Start the server; it prints the `https://<lan-ip>:3000` address to open on the iPad.

If the computer's address changes, run the script again. With
[Tailscale](https://tailscale.com) on both devices, `tailscale serve 3000`
is an alternative that needs no certificate setup on the iPad.

## Tests

```bash
npm test                                         # JS: board rendering, page detection, diagrams, audio gate, ...
.venv/bin/python -m unittest discover -s tests/python   # Python, including the two below
npm run test:smoke                               # the board page in headless Chrome (needs Playwright)
.venv/bin/python -m evals                        # real Gemini Live sessions with a scripted student (~10 min, ~$0.40)
```

GitHub Actions runs the JS and Python tests on every push
(`.github/workflows/ci.yml`). Two Python tests guard the tutor's
behaviour during refactors:

- `test_capture_replay.py` replays a real session through `/ws` with a
  fake model and compares what the model was sent with saved traces
  (`REPLAY_UPDATE=1` rewrites them after an intended change).
- `test_prompt_snapshot.py` compares the tutor's system instruction and
  tool declarations with a saved copy (`PROMPT_UPDATE=1` rewrites it).

The voice evals are described in [`evals/README.md`](./evals/README.md).

## How the tutor works

### Gemini Live or OpenAI Realtime

The tutor runs on **Gemini Live** by default, or on **OpenAI Realtime**
(`gpt-realtime`): pick one in Debug > Voice model. Set `OPENAI_API_KEY`
in `.env` to enable OpenAI. The browser always speaks the Gemini wire
format; `python_backend/openai_realtime.py` opens the Realtime WebSocket
with the same system instruction and tools, upsamples mic audio from
16 kHz to 24 kHz, and translates OpenAI events back to Gemini-shaped
messages. On OpenAI, a `lookAtPaper` photo is added to the conversation
as an `input_image` right after the tool's output. The page reader always
uses Gemini.

### How the tutor reads the paper

Gemini Live looks at camera photos at low resolution, so pencil digits and
signs on a whole page often blur together. In tutor mode every paper photo
(lookAtPaper and the per-response push) is also read by a regular Gemini vision
call: the browser sends a sharper copy (up to 2048 px, contrast stretched),
the server asks `GEMINI_PAPER_MODEL` (default `gemini-flash-latest`, high
media resolution) for a plain transcription, never a judgement, with
diagrams, graphs, number lines and tables spelled out label by label, and hands it
to the tutor as text. lookAtPaper waits for it and returns it as
`page_text`; a per-response push adds it as a no-reply note (or, if the
student already finished asking, with a request to answer). The tutor waits at most `PAPER_READ_TIMEOUT`
seconds (default 8) before answering. A slower reading is not dropped: it still goes in when it lands, up
to `PAPER_READ_LATE_LIMIT` more seconds (default 15). For lookAtPaper the call is answered at once with
"still reading" (the tutor says it is still looking rather than reading the page off the low-res photo),
then the reading follows with a request to answer. When the tutor calls lookAtPaper on a page that has not
changed since the photo pushed as the student started talking, that photo's reading (often nearly done)
is reused rather than started over. A newer photo only cancels a reading that started less than
`PAPER_READ_KEEP_AFTER` seconds ago (default 1.5); a reading further along finishes and goes in, and the
newest photo is read right after it, so photos arriving faster than readings can no longer starve the
tutor of every reading. Debug shows how each reading went ("page read slow",
"landed late after 11.2 s", "failed: ..."), and the prompt capture logs it as `event` lines. Only if the
reading fails outright does the tutor carry on from the photo alone, asking the student to read out
anything it cannot make out.
`PAPER_READ=0` turns it off. The reader runs with minimal thinking
(`GEMINI_PAPER_THINKING` minimal|low|medium|high|default), since copying a
page needs eyes rather than reasoning and thinking was most of the wait; a
model that refuses the setting is read without it. While the tutor waits
for a lookAtPaper reading, the board shows "Looking at your page" (the
avatar looks down at the page). The tutor's live session also asks Gemini Live to look at
photos at high media resolution (`GEMINI_LIVE_MEDIA_RESOLUTION`, default
`high`; `default` leaves it unset) and reconnects without it if the model
refuses. Each reading shows in the Debug panel
transcript as "page read:". This works with OpenAI Realtime too, as long as
`GEMINI_API_KEY` is set.

### Finding the page and turning it upright

Like a scanner app, the browser finds the page (or the open workbook) in each
camera photo before anyone sees it (`frontend/page-detect.js`): the paper is
the big bright shape on a darker desk, so it thresholds a small copy, wraps
the largest bright blob in a hull, boils that down to four corners
(restoring a corner that a thumb or the photo's edge cut off) and flattens
the quad. Then it decides which way is up from the writing: lines run
left to right, start at a common left margin with ragged right ends, and
tall letters stick up more often than g, j, p, q, y hang down. Since the
camera sits on a stand, one confident reading is trusted and a change needs
two in a row. The tutor, the page reader and the "Your page" pane all get
the same straightened, upright page. If no page-shaped outline turns up
(page fills the photo, pale desk) the plain photo is used and only the turn
is applied.

The pane's turn button (&#8635;) turns the page a quarter turn and keeps
that turn on this device; "Back to automatic" in the Debug panel undoes it.
"Find the page and turn it upright" in the Debug panel (or
`?paperStraighten=0`) switches straightening off, and "Turn the photo upside
down" is then the only turn, as before; with straightening on it is just
the starting guess. The Debug panel's "Page:" line says whether the page
was found and how far it was turned.

### Background noise

The tutor ignores most room noise in three layers. In the browser, the
silence gate (`frontend/silence-gate.js`) learns the room's steady noise
floor and only opens for sound clearly above it (capped, so a quiet child
still gets through), and a single loud bump such as a dropped pencil or a
cough doesn't open it: it takes about a third of a second of sound. Gemini
Live then runs its own speech detection at low start sensitivity with
200 ms of speech needed before a turn counts (`GEMINI_VAD_START_SENSITIVITY`
low|high|default, `GEMINI_VAD_PREFIX_MS`). OpenAI Realtime uses server VAD
at threshold 0.6 (`OPENAI_VAD_THRESHOLD`) with near-field noise reduction
(`OPENAI_NOISE_REDUCTION` near_field|far_field|off). If the tutor starts
missing quiet answers, set `GEMINI_VAD_START_SENSITIVITY=default` first.

### Voice and avatar

The **Voice** menu in the top bar lists the voices of the active voice
model (Gemini Live or OpenAI Realtime, picked in Debug): the list comes
from `/healthz` (`python_backend/voices.py`), the pick is remembered per
model on the device and sent at Start as `?voice=`, and it is fixed for
the session. Unknown names fall back to the default
(`GEMINI_LIVE_VOICE`, unset = the model's own; `OPENAI_REALTIME_VOICE`,
default `marin`). If Gemini refuses a voice, the tutor reconnects in its
default voice.

The **Avatar** button shows or hides the tutor's face in a strip under
the board, bottom-left (`frontend/avatar.js`), so it never covers the
board or your page. It sleeps until Start, then shows listening (the
student is talking), thinking (waiting for an answer, with the thinking
brain's sparks), looking (reading the page) and talking (the mouth follows
the voice). With it on, the board's thinking brain is hidden. Remembered
on the device; `?avatar=0` or `1` overrides.

### Exact diagrams on the board

Live voice models are bad at writing SVG coordinates by hand: triangles
come out with the wrong proportions, upside down, or with a graph's y axis
pointing down. So shapes and graphs go through the `drawDiagram` tool: the
model describes the figure in short lines (`triangle ABC AB=5 BC=12 angle
B=90`, `label CA x`, `axes grid`, `curve y = x^2 - 3`, `angle ABC 40`,
`segment BD highlight`) and `frontend/diagram.js` solves the geometry (law
of cosines/sines), keeps x and y on one scale, puts y up and places the
labels. A triangle that can't exist, or measures that contradict each other
("right triangle 3, 4, 6"), come back to the model as an error to fix. The
tool reply tells the model exactly what was drawn (every side and angle,
which side is at the bottom) so it knows what the student sees without a
slow image check. To redraw the student's own diagram it copies the labels
and orientation from the page reading, which now describes which side is at
the bottom and the rough proportions. `showOnBoard` svg stays for free
sketches.

### Manipulatives on the board

The tutor's `showManipulative` tool puts virtual manipulatives on the
blackboard: algebra tiles (expressions, equation mats, factored rectangles,
with a "frame only" version so the student works out the inside), base-ten
blocks (including regrouping like "2 hundreds 13 tens 5 ones"), fraction
bars and circles, two-color counters with zero pairs, number lines with
jumps and fraction steps, a balance scale, ten frames and area models. The
model gives a kind and a short value (`x^2 + 3x - 2`, `47 + 38`, `1/2, 3/4`);
`frontend/manipulatives.js` draws the exact pieces as SVG in the browser, so
they appear instantly and are always the right count. A value it can't draw
goes back to the model as an error to fix. The prompt has the tutor use them
on the middle hint rungs and ask a question about them, never lay out the
answer.

### Pictures first when the student struggles

When the student is struggling (a wrong try, the same mistake again, "I
don't get it", silence after a hint), the prompt tells the tutor to make
its next hint a picture rather than more words: a `drawDiagram`, a
`showManipulative`, their line with the spot to check in orange, or a
worked similar example, then one sentence about it, and a different kind
of picture if the first didn't help. Still one board action per turn and
never the answer. The server backs this up: when the student's own words
sound stuck (`sounds_stuck` in `python_backend/tutor_mode.py`: "I don't
get it", "I'm lost", "confused", "I don't know", "huh"...), the next page
note carries `VISUAL_HELP_REMINDER` (once per struggle, dropped if the
tutor already put something new on the board) instead of the usual
board reminder.

### AP courses: only what the student has covered

`curriculum/` holds the unit and topic structure of 18 AP courses from the
College Board Course and Exam Descriptions (one JSON per course, with source
URLs; refresh with `python scripts/fetch_curriculum.py`). Once the tutor knows
the course and unit (a practice pick, the Courses menu, or its
`setCourseUnit` call when the page or student shows it), it gets the topics up
to and including that unit and is told not to use methods from later units or
courses: no derivatives on a Precalculus unit 1 problem, no calculus in AP
Physics 1. See [docs/CURRICULUM_GROUNDING.md](docs/CURRICULUM_GROUNDING.md).

### Learners, practice history and skills

Several children can use the same set-up: the name chip at the top left
picks who is learning. Practice never repeats a problem that learner has
done, the tutor reports how much help each problem took, and Bayesian
knowledge tracing over the College Board topics (a skill tree built from
`curriculum/`) picks the next topic and level. Parents add learners and
see each one's skills on the parent page. See [docs/LEARNERS.md](docs/LEARNERS.md).

### Math animations for a struggling student (Manim)

When a student is struggling with the idea itself (they have tried and a
hint on the board hasn't helped, or they say they don't understand the
idea), the tutor can call `explainWithAnimation` with the idea, a sentence on what to
show, and the numbers of the student's own problem to keep out. The call is
answered at once and the tutor keeps talking while the server
(`python_backend/animations.py`) has `GEMINI_ANIMATION_MODEL` (default
`gemini-flash-latest`) write a ~30 second [Manim](https://www.manim.community)
scene and renders it. When the MP4 is ready (typically 10 to 60 seconds) it
plays on the blackboard and the tutor is told to talk it through. A
"Drawing an animation…" badge shows on the board meanwhile. The animation
teaches the general idea with its own example and never shows the
student's problem or answer. Videos are kept in `data/animations/` with a
metadata record (what it was made for, problem, unit, model, render time),
so the same idea plays instantly next time and a differently worded request
for it reuses the saved clip; see [docs/SAVED_ANIMATIONS.md](docs/SAVED_ANIMATIONS.md). One animation at a time
per session, at most `ANIMATIONS_PER_SESSION` (default 4) new ones;
playing a prepared one doesn't count, since it was already drawn.

**Prepared ahead of time** (`python_backend/animation_prebuild.py`). Once
the page reader has read the student's page, a small Gemini call
(`GEMINI_PROBLEM_MODEL`) works out which problem they are on and the
method an animation should teach for it (its own example, with the
student's numbers and answer listed to avoid). The server then draws it in
the background, and the tutor gets a quiet note when it is ready. The tutor
still only offers it when the student is struggling (same rule as
above) or as a recap once they have finished the problem, and plays it
with `explainWithAnimation(usePrepared=true)`, which shows up at once. If
the student moves to another problem, an unfinished build nobody asked for
is cancelled and the new problem's starts; a live request for a different
idea pauses the background build until it is done. Finished videos are
remembered per problem, also across sessions. Debug panel: "Prepared
animation" shows drawing / ready / cancelled / failed. Cost knobs:
`ANIMATION_PREBUILD=0` turns it off, `ANIMATION_PREBUILDS_PER_SESSION`
(default 3 renders), `PROBLEM_CHECKS_PER_SESSION` (default 30 calls),
`PROBLEM_CHECK_GAP` (default 20 s between calls); readings whose printed
problem didn't change skip the call.

**Prebuilt AP library** (`animation_library/`, `python_backend/animation_library.py`).
347 hand-written scenes cover AP Precalculus (units 1 to 3), AP Calculus
AB/BC (units 1 to 10), AP Statistics (units 1 to 9), and since 2026-11-05
AP Physics 1, 2 and C (Mechanics, E&M), Chemistry, Biology, Environmental
Science, Computer Science A and Principles, Micro- and Macroeconomics,
Psychology, Human Geography, US Government and Music Theory (each by its
College Board CED unit and topic numbers; see `animation_library/CURRICULUM.md`).
The math scenes cover limits, the
derivative rules, related rates, MVT, Riemann sums, the FTC, volumes, slope
fields, series tests, Taylor polynomials, the unit circle, logs, boxplots,
z-scores, regression and residuals, sampling and experiments, probability
rules, binomial and geometric models, the CLT, confidence intervals,
significance tests, t procedures, chi-square and inference for slope. `animation_library/index.json`
lists each one's course, unit, CED topics, concept, tags, description,
scene file and video path, and `animation_library/CURRICULUM.md` is the
readable list. Before the studio writes a new scene (for a live
`explainWithAnimation` call or a prepared one) it looks there first: a word
match picks up to five candidates and a small Gemini call
(`GEMINI_LIBRARY_MODEL`) chooses one that teaches the same idea, or none.
A hit plays at once, costs no render and doesn't count toward
`ANIMATION_PREBUILDS_PER_SESSION`; anything else is drawn as before. An
entry whose own example uses the student's numbers is skipped. The videos
aren't committed; render them once on the machine that runs the server:

```bash
.venv/bin/python scripts/animation_library.py render      # all missing videos, 720p, 2 at a time
.venv/bin/python scripts/animation_library.py status      # what is rendered
.venv/bin/python scripts/animation_library.py render chain-rule --force -q h
```

(About 25 s of video and 0.4 to 1 MB each at `-q m`.) With library videos
rendered but no Manim, the tool is still offered and plays library
animations only. `ANIMATION_LIBRARY=0` turns the lookup off. To add or
change an animation, edit or add `animation_library/scenes/<unit>/<id>.py`
(with its `META` dict), then run `scripts/animation_library.py index`; the
tests check that the index is up to date.

The tool is only offered to the tutor when the server finds Manim (or rendered library videos), so
without it nothing changes. To turn it on, install Manim's system libraries
and Manim itself, in the same venv as the server:

```bash
# macOS
brew install cairo pango pkg-config ffmpeg
# Debian/Ubuntu
sudo apt install libcairo2-dev libpango1.0-dev pkg-config ffmpeg

pip install manim
manim --version          # check it runs
```

LaTeX is optional. Without it scenes write formulas with plain text (×, ÷,
², √); with it they can use proper math typesetting (`MathTex`). To add it:
`brew install --cask mactex-no-gui` on macOS (large but complete; the
smaller `basictex` needs the extra packages listed in Manim's install docs),
`sudo apt install texlive texlive-latex-extra dvisvgm` on Linux. Restart the
server after installing; the log says `[animations] on: ... LaTeX yes`.

Knobs (`.env`): `ANIMATIONS=0` turns it off, `MANIM_CMD` points at a manim
outside the server's venv, `ANIMATION_QUALITY` `l`/`m`/`h` (480p/720p/1080p,
default `m`), `ANIMATION_RENDER_TIMEOUT` (seconds, default 120),
`ANIMATION_DIR`, `ANIMATIONS_PER_SESSION`.

Safety: the scene code is written by a model from text the tutor passes on,
so treat it as untrusted. Before it runs it must pass a check that only
allows imports from manim, numpy and math and blocks file, process and
network access, `eval`/`getattr`, dunder attributes and image/SVG loading.
It then runs in its own process with a temp working directory, no API keys
in its environment, CPU and file-size limits and a timeout. That is a
filter, not a full sandbox: run the server in a container if it is reachable
by people you don't trust. If a render fails, the error goes back to the
model once for a fix; the generated code is saved next to each video
(`<key>.py`) for debugging.

### Parent progress reports

`/parent.html` (also linked from the board's Debug panel) is a PIN-protected
page for a parent or teacher. The first visit sets a 4 to 8 digit PIN; then
**Settings** has the opt-in switch, the student's name and a PIN change.

With reports on, every blackboard tutor session (`/ws`, Gemini or
OpenAI) keeps a transcript on the server: student and tutor speech, board
writes and paper looks, never audio or photos. When the session closes, a
Gemini text call (`GEMINI_REPORT_MODEL`, default `GEMINI_LESSON_MODEL`) turns
it into a report: topics, problems with attempts and outcome, hints used per
rung of the Socratic hint ladder, where the student got stuck, an
independence score, strengths, struggles and next steps. If the call fails,
the report is kept with the counted facts and the transcript. Sessions where
the student never spoke are skipped.

The parent page lists sessions newest first with an independence trend
chart, and opens each report with its transcript. Reports and the hashed PIN
live under `progress-reports/` (override with `PROGRESS_DIR`; gitignored).
Code: `python_backend/tutor_transcript.py`, `progress_report.py`,
`progress_store.py`, `frontend/parent.*`.

## Where it runs

The main copy runs on a Windows PC with a GPU ("bigbadboy"); the Mac is for
development. See [docs/bigbadboy.md](docs/bigbadboy.md) for deploying,
restarting and the iPad certificate.

A second copy runs on Google Cloud for trusted tester families: Cloud Run
behind Google sign-in, each family's data kept apart, a daily minutes cap,
library and saved animations only, no photo avatar. See
[docs/gcp.md](docs/gcp.md).

## Live photo avatar (optional)

The tutor's face can be a real person's photo that lip-syncs to the voice,
rendered on a separate GPU machine. See
[avatar_service/README.md](avatar_service/README.md). Off unless
`AVATAR_URL` is set; the drawn characters are used whenever it is not
running.

## HTTP endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/healthz` | Health probe, models, which tutor tools are ready, voices |
| GET | `/api/practice/catalog` | Course and unit pickers for the Courses menu |
| WS | `/ws` | The live tutor session (`?provider=openai`, `?voice=`, `?capture=1`) |
| GET | `/api/animations/:key.mp4` | A Manim animation for the board |
| GET | `/api/captures`, `/api/captures/:id.jsonl`, `.zip` | Debug session captures |
| POST, GET | `/api/feedback`, `/api/feedback/:id/:name` | Feedback from the board's pencil button |
| GET | `/api/parent/status` | Whether a parent PIN is set and reports are on |
| POST | `/api/parent/setup`, `/api/parent/login` | Set the first PIN / log in; returns a bearer token |
| GET, PUT | `/api/parent/settings` | Reports on/off, student name, PIN change (token required) |
| GET, DELETE | `/api/parent/reports[/:id]` | Progress reports (token required) |

The `/ws` messages are listed in [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md#the-ws-session).

## Protocol reference

[`docs/GEMINI_LIVE_PROTOCOL.md`](docs/GEMINI_LIVE_PROTOCOL.md) covers the
Live API in depth, including the Python SDK traps: the per-turn
`session.receive()` iterator, `by_alias=True` for camelCase JSON, and
URL-safe versus standard base64 in audio bytes.

## Known limitations

- The mic uses a `ScriptProcessorNode` rather than an `AudioWorklet`
  (no separate worklet file) and downsamples to 16 kHz by nearest
  neighbour: fine for speech.
- Gemini Live model names change often; the default is
  `gemini-4-live`, override with `GEMINI_LIVE_MODEL`. The Debug panel's
  Voice model menu can switch a session back to
  `GEMINI_LIVE_PREVIOUS_MODEL` (default `gemini-3.8-live`).
- The server listens on the whole LAN without authentication apart from
  the parent PIN.

## License

MIT — see [LICENSE](./LICENSE).
