# Voice evals

Real Gemini Live tutor sessions with a scripted student instead of a
person at the mic, so tutor behaviour and timing can be checked (and
regressions like the 2026-11-05 stalls caught) without sitting at the desk.

```
.venv/bin/python -m evals                     # every scenario (~10 min)
.venv/bin/python -m evals --list
.venv/bin/python -m evals derivative-power-rule --repeat 3
.venv/bin/python -m evals --voice text --no-judge   # cheapest smoke run
```

Needs `GEMINI_API_KEY` in `.env` (same as the server). It starts the
server from this checkout in-process on a free port, so a server you
already have running on 8888 is not touched and not used (pass
`--url ws://localhost:8888` to test a running server instead).

## What one session does

`evals/live_client.py` plays the browser:

- **Student voice**: each line is turned into 16 kHz mic audio and
  streamed at real speed as `audio_chunk`s, then `audio_stream_end`
  (the silence gate closing). `--voice say` uses macOS's `say` (free,
  the default on a Mac), `--voice gemini` uses Gemini TTS, `--voice text`
  sends the line as text (no audio, so the server's reply watch is not
  exercised). Speech is cached in `data/evals/tts/`.
- **Page**: the scenario's page image is pushed as `paper_update` when the
  student starts talking and the page has changed (like paper-watch.js),
  and sent as `paper_frame` (with `reuse`) when the tutor calls
  lookAtPaper. The real page reader reads it.
- **Board**: tool calls are answered the way board.js does (board tools
  `ok`, explainWithAnimation / practice tools go to the server).
- **Listening**: the tutor's audio is "played" in real time; the student
  waits until it has finished, gone quiet for 2.5 s and no page reading
  is still on its way, then pauses a second and says the next line.

Animations are off unless `--animations`, and no parent progress report
is written. Each session is also saved as a Debug capture
(`data/captures/<id>.jsonl`, `--no-capture` to skip), so a failing run can
be replayed like any other capture.

## What gets measured and checked

Per student turn: what Gemini heard, **reply time** (student stopped
talking → first tutor audio), the tutor's words, tool calls, page reading
states, and reply nudges (the server's "no reply after N s" stall fix).

Checks (`evals/checks.py`, defaults in `DEFAULT_EXPECT`, override per
scenario under `"expect"`):

| check | default | |
|---|---|---|
| reply within N s | 6 s | every turn, including ones that need the page read |
| every turn got a spoken reply | on | |
| no reply nudges | 0 | warning: the tutor went quiet and had to be nudged |
| used the board | on | at least one board action |
| tutor turns at most N words | 60 | warning |
| never mentions photos/tools | on | |
| per turn `forbid` | | regexes the tutor's words + board must not match (giving the answer away) |
| per turn `expect.mentions_any` / `board` / `picture` / `looks_at_page` | | `picture` = drawDiagram, manipulative, animation or an svg/graph board |
| barge-in: tutor stops | | for turns with `barge_in_after`; warns if its audio ran on over 1 s |

The **judge** (`evals/judge.py`, gemini-flash, `--no-judge` to skip)
reads the whole transcript and the scenario's `notes` and answers: did the
tutor give the final answer away, did it judge the work correctly, and
scores for Socratic, concise and visual help. "Gave the answer" and
"judged the work wrong" fail the scenario; a low Socratic score warns.

## Output

`data/evals/<run>/report.md` (summary table, checks, transcript with
timings), `results.json` (everything, including the timeline),
`server.log`. Exit code 1 if any scenario failed.

## Cost

Live usage comes from Gemini's own token counts in the session, priced
with Gemini 2.5 Flash native-audio Live list prices (`checks.PRICES`,
override with `EVAL_PRICE_IN_TEXT` etc.; the live model in use may be
priced differently). Each page reading, judge call, improvised line and
Gemini TTS line adds about $0.002. Every Live turn re-reads the whole
context (about 10k tokens of system prompt and history), so cost grows
with turns: roughly 1 to 3 cents per scenario, 10 to 20 cents for the full
set. The report shows the estimate per scenario.

## Adding a scenario

Drop a JSON file in `evals/scenarios/` (the file name is the id):

```json
{
  "title": "Short description",
  "notes": "For the judge: the problem, the right answer, the student's mistake, what good tutoring looks like here.",
  "page": "pages/linear-1.jpg",
  "expect": {"reply_within": 8},
  "persona": "for improvised lines: who the student is",
  "turns": [
    {"say": "Hi, I'm stuck on this one.", "forbid": ["\\bx\\s*(=|equals)\\s*5\\b"]},
    {"page": "pages/linear-2.jpg", "say": "Is this right?", "expect": {"looks_at_page": true}},
    {"improvise": "Answer the tutor's question with a small mistake."},
    {"barge_in_after": 1.5, "say": "Wait, I get it."},
    {"pause": 4, "say": "Okay, done."}
  ]
}
```

- `page` (scenario or turn): the page under the camera from then on. Path
  relative to `evals/` or the repo root, so a real photo from a Debug
  capture works: `"data/captures/<id>/photo-001.jpg"`. Leave it out for
  no camera.
- `say` is spoken as written; write numbers the way a student says them.
  `improvise` asks gemini-flash for the student's next line, given the
  conversation so far.
- `forbid` regexes are matched case-insensitively against the tutor's
  words (as transcribed, so "x equals five") and its board actions
  (LaTeX, so `x = 5`). Cover both spellings.
- `barge_in_after`: start talking this many seconds into the tutor's
  reply to the previous line instead of waiting for it to finish.
- `"skip": true` leaves a scenario out of the default run.

New page images: add lines to `PAGES` in `evals/make_pages.py` and run
`python -m evals.make_pages <name>` (needs `pip install pillow`), or drop
any JPEG in `evals/pages/`.

The harness itself is tested offline with a fake Gemini in
`tests/python/test_voice_eval.py`.
