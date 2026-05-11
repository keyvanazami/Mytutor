# `legacy/` — archived JS backend

The Node + Express + ws backend that originally shipped alongside the
Python one. Archived on 2026-05-11 — **`python_backend/` is now the
canonical backend**. New work goes there.

This directory is kept around for:

- **Reference.** The wire protocol, the visual-router design, the lesson
  synthesis prompt, and the LessonStore abstraction were all prototyped
  here first; comparing the two implementations is useful when porting
  features.
- **Regression checks.** The JS-backend-specific unit tests still run on
  demand (`npm run test:legacy`) — they exercise the parsers, the
  Wikimedia response shape, and the disk lesson-store round-trip. None
  of these depend on Gemini, the network, or audio.

## What's in here

```
backend/
  server.js              HTTP + WS Live relay (Express + ws)
  research.js            Wikipedia + arXiv + OpenAlex
  lesson.js              Synthesis prompt + paragraph extractor + quiz
  image-search.js        Wikimedia Commons via MediaWiki API
  visual-generator.js    JS-module prompt + cleaner + retry
  visual-router.js       Tool decl + image-to-JS-module wrapper
  lesson-store.js        DiskLessonStore (file-system manifest + visuals)
  live-tools.js          Function declarations + system instruction for live mode
```

The Python mirror in `../python_backend/` has feature parity (same routes,
same WS protocol, same lesson + quiz pipeline, same live-mode tools).

## Running it

If you really need to compare against the JS backend:

```bash
node legacy/backend/server.js
```

The dependencies (`express`, `ws`, `@google/genai`, `dotenv`) are still in
`package.json` to make this work without re-installing. Same `.env`,
same port (`PORT` env var, default 3000 — set to 3123 to match the Python
default).

## Why archive instead of delete

Source history is preserved in git, but checking out an old SHA loses
context — the README, the docs, the surrounding files. Keeping the JS
backend physically present in the tree lets future-me read both
implementations side-by-side without time-traveling.

If the JS backend ever gets in the way (build noise, security scans,
etc.) it's safe to remove this whole directory and the matching
`tests/legacy/` — neither is imported by `python_backend/` or anything
the user-facing app needs at runtime.
