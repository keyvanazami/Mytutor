# `python_backend/` — the tutor's server

FastAPI app plus the live tutor session. Setup, running and tests are in
the [project README](../README.md); how the modules fit together, the
`/ws` messages and which side runs each tool are in
[`docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md). Every environment
setting is listed in [`settings.py`](./settings.py).

| Module | What it does |
|---|---|
| `server.py` | HTTP routes and the `/ws` endpoint that opens each session |
| `tutor_session.py` | Everything while a session is open (turn state, page readings, practice and animation tools) |
| `tutor_mode.py` | The tutor's system instruction, tool declarations and `TOOLS` table |
| `agent.py` | `GeminiLive`: the Gemini Live session and one-off Gemini calls |
| `openai_realtime.py` | OpenAI Realtime behind the same Gemini-shaped interface |
| `live_resume.py` | Reconnects a dropped Gemini Live session with its resumption handle |
| `paper_reader.py` | Reads each page photo with a full vision model |
| `practice.py`, `practice_problems.py`, `practice_bank/` | Practice mode and its problems |
| `curriculum.py` | AP course and unit structure for grounding (`../curriculum/`) |
| `animations.py`, `animation_finder.py`, `animation_library.py`, `animation_store.py`, `animation_prebuild.py`, `animation_critic.py` | Manim animations: writing and rendering, finding existing clips, the prebuilt library, saved clips, the clip prepared ahead, the critic that reviews new clips |
| `voices.py` | Voice menu and avatar default voices |
| `session_capture.py`, `feedback_store.py`, `progress_store.py`, `progress_report.py`, `tutor_transcript.py` | Debug captures, board feedback, parent reports |
| `retry.py`, `settings.py` | Backoff for one-off Gemini calls; the settings table |

## Python SDK traps

See [`../docs/GEMINI_LIVE_PROTOCOL.md` §9](../docs/GEMINI_LIVE_PROTOCOL.md#9-python-sdk-nuances-google-genai):
the per-turn `session.receive()` iterator (wrapped in an outer loop in
`TutorSession.relay_from_model`), `by_alias=True` so frames reach the
browser in camelCase, and URL-safe base64 audio that the browser's
`atob()` can't decode (normalised in `tutor_session._normalize_inline_data`).
