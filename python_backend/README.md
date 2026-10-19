# `python_backend/` — FastAPI backend

The canonical backend for the half-duplex paragraph reader and full-live
conversational tutor. An earlier JS implementation has been archived
under [`../legacy/`](../legacy/README.md); new development happens here.

For the **Gemini Live Python SDK pitfalls** that the bring-up surfaced —
the one-turn `receive()` iterator, the snake_case ↔ camelCase Pydantic
alias issue, and the URL-safe-base64 audio decode trap — see
[`../docs/GEMINI_LIVE_PROTOCOL.md` §9](../docs/GEMINI_LIVE_PROTOCOL.md#9-python-sdk-nuances-google-genai).

## Setup

```bash
# from the project root
pip install -r python_backend/requirements.txt
```

Required env (`.env` at the project root):
`GEMINI_API_KEY` (required), `GEMINI_LIVE_MODEL`, `GEMINI_LESSON_MODEL`,
`GEMINI_VISUAL_MODEL`, `WIKIMEDIA_USER_AGENT`, `LESSON_STORE_DIR`.

Quality loop (optional): `LESSON_CRITIC_ROUNDS` (default 2, 0 disables),
`LESSON_CRITIC_PASS_SCORE` (default 8 of 10, applied to the weakest
rubric criterion), `GEMINI_RETRY_ATTEMPTS` (default 4), and
`LESSON_RUN_LOG_DIR` (write each build's run log as `<run_id>.json`).

Tests for the quality loop: `python -m pytest tests/test_quality_loop.py`.

## Run

```bash
npm start                   # via the launcher: cross-platform py/python3
```

Or directly:

```bash
PORT=3123 python -m python_backend
```

## Architecture

```
python_backend/
  agent.py           LessonAgent — every Gemini call lives here
  server.py          FastAPI app — HTTP routes + WebSocket Live relay
  research.py        Wikipedia + arXiv + OpenAlex (parallel httpx)
  lesson.py          Synthesis prompt + slide extractor + quiz
  critic.py          Critic → revise loop that grades and improves the lesson
  retry.py           Backoff retry for transient Gemini / HTTP failures
  run_log.py         Per-build run log (stage timings, retries, critic scores)
  image_search.py    Wikimedia Commons via MediaWiki API
  visual_generator.py JS-module prompt + cleaner + retry
  visual_router.py   Tool decl + image-to-JS-module wrapper + routing
  lesson_store.py    Pluggable durable-storage abstraction
  live_tools.py      Function decls + system instruction for live mode
  __main__.py        Uvicorn entry point
  requirements.txt   fastapi, uvicorn, httpx, google-genai, python-dotenv
```

The agent abstraction is the deliberate seam: every Gemini call lives on
one `LessonAgent` class so `server.py` stays a dumb routing layer.

| Method                                  | Purpose                                                |
|-----------------------------------------|--------------------------------------------------------|
| `agent.generate(model, prompt)`         | Plain-text generation (lesson synthesis, fallback JS visual) |
| `agent.generate_with_tool(model, prompt, tool)` | Function-calling generation (visual router decide-image-or-JS) |
| `agent.search_images(query, num)`       | Wikimedia Commons image search (the tool's implementation) |
| `agent.gather_sources(query, source_ids=)` | Research aggregation                              |
| `agent.build_lesson(topic, …, on_progress=)` | Full pipeline: research → synthesize → critique/revise → visuals ×N |
| `agent.live_session()` (async ctx mgr)  | Open a Live session (half-duplex: manual VAD, no tools) |
| `agent.live_session_full(lesson...)` (async ctx mgr) | Open a Live session for full-live mode: automatic VAD + tools + system instruction with the lesson's paragraphs |

`server.py` is dumb routing — it parses requests, calls one of the above,
and forwards results.

## Routes + WS protocol

- HTTP: `/healthz`, `/paragraphs.json`, `/api/sources`,
  `/api/research?q=&sources=`, `POST /api/lesson`,
  `/lessons/:id/visuals/paragraph-:idx.js`,
  `GET /api/saved-lessons`, `POST/GET/DELETE /api/saved-lessons/:id`
- WS: `/ws` (half-duplex paragraph reader), `/ws?mode=live` (full-live
  conversational mode with function tools + automatic VAD)
- Live-mode messages: `live_init` opens with the lesson context;
  `tool_response` returns the result of a browser-dispatched function call
- WebSocket types client→server: `tts_request`, `activity_start`,
  `activity_end`, `audio_chunk`
- WebSocket types server→client: `live_open`, `gemini`, `error`,
  `live_close`, `lesson_progress`
- Lesson cache: in-memory `OrderedDict`, LRU-evicting at `MAX_LESSONS=8`
- Visual delivery: per-lesson namespaced JS modules at
  `/lessons/<id>/visuals/paragraph-<NN>.js`, served as
  `application/javascript` with `Cache-Control: no-store`

## Python-SDK-specific quirks

A handful of `google-genai` gotchas the implementation has to work
around; each is documented in `../docs/GEMINI_LIVE_PROTOCOL.md` §9.

| Concern                          | Treatment                                           |
|----------------------------------|-----------------------------------------------------|
| HTTP server                      | FastAPI on Uvicorn                                  |
| WebSocket library                | FastAPI's built-in (websockets driver)              |
| Async HTTP                       | pooled `httpx.AsyncClient` per `LessonAgent`        |
| Live session — receiving         | per-turn `async for` over `session.receive()`; wrapped in an outer `while True` so the loop survives turn boundaries (protocol doc §9.3) |
| Live session — text input        | `send_realtime_input(text=…)`                       |
| Live session — config shape      | typed `types.LiveConnectConfig(...)` with snake_case fields |
| Audio bytes on the wire          | Pydantic dump emits URL-safe-no-padding base64; we re-encode to standard base64 with padding before forwarding (protocol doc §9.6) |
| Field naming on the wire         | `model_dump(by_alias=True)` (protocol doc §9.5)     |
| Wikipedia/Commons User-Agent     | Required: a UA with a contact URL (see below)       |

## Persistence (LessonStore)

`lesson_store.py` defines an abstract `LessonStore` base class with a
`DiskLessonStore` default implementation. Saved lessons live under
`saved-lessons/<id>/` (override with `LESSON_STORE_DIR`):

```
saved-lessons/<id>/
  manifest.json
  visuals/paragraph-<N>.js
```

To plug in a different backend (S3, Postgres, etc.) subclass
`LessonStore`, pass the instance into `create_lesson_store(impl=...)`,
and the FastAPI routes stay unchanged. The disk implementation uses
`asyncio.to_thread` for blocking I/O so the event loop isn't stalled.

## Wikimedia User-Agent requirement

Wikimedia Foundation tightened User-Agent enforcement in late 2025
([phabricator T400119](https://phabricator.wikimedia.org/T400119)).
Default `httpx` requests now get **403 with no body** from `api.php`.
Their policy requires a UA like `app/version (+contact-url-or-mailto)`.

The agent's pooled HTTP client sets one by default (overridable via
`WIKIMEDIA_USER_AGENT`). If you fork or vendor this code, set your own
contact info in the env so anyone debugging Wikimedia rate limits can
find you.

## Compare performance vs the archived JS backend

```bash
# Same .env, same topic — trivially comparable.
time (node legacy/backend/server.js  &  …  # build a lesson, kill the server)
time (npm start                       &  …  # same — Python)
```

The lesson pipeline is the dominant time: research is bound by
Wikipedia/arXiv/OpenAlex latency (similar in both backends — pooled HTTP
helps Python slightly), synthesis is a single Gemini text call, and the
five per-paragraph visuals run in parallel and are bound by the model
roundtrip. The WS relay is bound by Gemini Live; framework overhead
(Express vs FastAPI) is negligible compared to either.
