# How MyTutor fits together

One browser page (the board) holds a live voice session with a model
through the Python server. The server relays audio and tool calls,
reads the student's page with a second, sharper model, and draws or
finds animations in the background.

```mermaid
flowchart LR
  subgraph Browser["Browser: frontend/index.html + board.js"]
    mic["mic + speaker<br/>audio-io.js, silence-gate.js"]
    cam["overhead camera<br/>paper-capture.js, page-detect.js, paper-watch.js"]
    board["blackboard<br/>board-render.js, diagram.js, manipulatives.js"]
  end
  subgraph Server["Server: python_backend/"]
    ws["server.py /ws"]
    sess["tutor_session.py<br/>TutorSession, PageReading,<br/>PracticeTools, AnimationTools"]
    reader["paper_reader.py<br/>page reader"]
    anim["animations.py + animation_finder.py<br/>animation_prebuild.py"]
    practice["practice.py, curriculum.py"]
    learners["learners.py, mastery.py,<br/>skill_tree.py"]
  end
  live["Gemini Live<br/>(agent.py)<br/>or OpenAI Realtime<br/>(openai_realtime.py)"]
  flash["Gemini Flash<br/>(page reading, scene writing,<br/>clip matching)"]

  mic <-- "audio_chunk / audio" --> ws
  cam -- "paper_update, paper_frame" --> ws
  ws -- "gemini frames, practice_board,<br/>animation_ready" --> board
  board -- "tool_response" --> ws
  ws --> sess
  sess <--> live
  sess --> reader --> flash
  sess --> anim --> flash
  sess --> practice
  practice --> learners
```

## Who does what

- **`server.py`** opens the session: picks the provider and voice,
  builds the prompt and tools (`tutor_mode.py`), opens the live model
  (`agent.GeminiLive` or `openai_realtime`), starts the Debug capture
  (`session_capture.py`) and hands over to `TutorSession.run`. It also
  serves the parent reports, captures, feedback and animation videos.
- **`tutor_session.py`** is everything while a session is open.
  `TutorSession` routes messages both ways and keeps the turn state
  (`SessionState`: who is talking, whether an answer is owed, board
  reminders, the reply watch). `PageReading` turns photos into readings
  and decides how each reaches the tutor. `PracticeTools` and
  `AnimationTools` run the tools the server answers itself.
- **`tutor_mode.py`** is what the tutor is told: the system instruction,
  the tool declarations, and the `TOOLS` table saying, for each tool,
  whether the browser or the server runs it and whether it counts as
  using the board. `tests/python/test_prompt_snapshot.py` guards it.
- **`board.js`** wires the page: the session socket, the board, the
  camera and page pane, the avatar and the menus. The pure pieces it uses
  live in their own modules with tests in `tests/*.test.js`.
- **`learners.py`**, **`skill_tree.py`**, **`mastery.py`**: learner
  profiles and their practice history, the College Board skill tree, and
  knowledge tracing. `PracticeSession` reads and writes the history;
  `server.py` adds the learner note to the prompt. See
  [LEARNERS.md](LEARNERS.md).
- **`settings.py`** lists every environment setting.

## The /ws session

The browser speaks Gemini Live's message shapes for both providers.

| Browser to server | What it is |
|---|---|
| `audio_chunk` `{data}` | 16 kHz PCM16 mic audio, already silence-gated |
| `audio_stream_end` | the student stopped talking (the mic gate closed) |
| `paper_update` `{data, nudge}` | photo of the page, pushed as the student starts to answer |
| `paper_frame` `{data, reuse}` | photo taken for a lookAtPaper call |
| `tool_response` `{id, name, response}` | the browser ran a board tool or lookAtPaper |
| `practice_pick` | a tap on the practice picker, or the Courses button |
| `animation_shown`, `animation_back`, `tutorial_request` | the board played a clip, left it, or the student tapped Tutorial |
| `focus` | the student switched away from or back to the page |
| `tts_request` `{text}` | text for the model to answer (the voice evals use it) |

| Server to browser | What it is |
|---|---|
| `live_open` `{provider, voice, tools}` | the model session is open |
| `gemini` `{payload}` | a live-model frame: audio, transcripts, `toolCall` |
| `practice_board` `{board}` | a practice menu or problem to show |
| `animation_status`, `animation_ready`, `animation_prebuild`, `tutorial` | animation progress and clips |
| `paper_read`, `paper_read_status`, `reply_nudge` | Debug panel notes |
| `capture_open` | the Debug capture's id |
| `error`, `live_close` | failures and the end of the session |

### Tool calls

| Tool | Runs on | Answer |
|---|---|---|
| `lookAtPaper` | browser | sends a `paper_frame`, then `tool_response`; the server adds the page reading |
| `showOnBoard`, `drawDiagram`, `showManipulative`, `clearBoard` | browser | draws, then `tool_response` |
| `explainWithAnimation` | server | answered at once; the clip arrives later as `animation_ready` |
| `showPracticeMenu`, `givePracticeProblem` | server | `practice_board`, then the tool response |
| `recordPracticeResult` | server | tool response only (how the practice problem went, into the learner's history) |
| `setCourseUnit` | server | tool response only (course and unit for curriculum grounding) |

## Design notes

- [SOCRATIC_TUTORING.md](SOCRATIC_TUTORING.md): how the tutor teaches
- [tutor-stalls.md](tutor-stalls.md): the reply watch and carried-over answers
- [PRACTICE_MODE.md](PRACTICE_MODE.md), [CURRICULUM_GROUNDING.md](CURRICULUM_GROUNDING.md)
- [LEARNERS.md](LEARNERS.md): learner profiles, practice history, skill tree, knowledge tracing
- [SAVED_ANIMATIONS.md](SAVED_ANIMATIONS.md): library, saved and prepared clips
- [GEMINI_LIVE_PROTOCOL.md](GEMINI_LIVE_PROTOCOL.md): Live API details and SDK traps
- [../evals/README.md](../evals/README.md): the voice evals
