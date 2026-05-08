# live-test

A small web app that uses Google's **Gemini Flash Live API** to read paragraphs
aloud with **strict half-duplex turn-taking**. The user can interrupt mid-word
with a "Raise hand" button to ask a spoken question; the model answers in
audio, then control returns to the next paragraph.

## Prerequisites

- **Node.js 24+**
- A **Gemini API key** from <https://ai.google.dev>
- A modern browser with `getUserMedia` and Web Audio support
  (Chrome, Edge, Firefox, Safari Tech Preview)

## Setup

```bash
npm install
cp .env.example .env
# then edit .env and set GEMINI_API_KEY=...
npm start
```

Open <http://localhost:3000>.

## Run the tests

```bash
npm test
```

The tests use the built-in `node:test` runner and exercise the pure state
machine + timing/synchronization contract. They never call real Gemini and
never touch real audio devices.

## State machine

```
                  click "Next"
       +---------------------------+
       |                           v
       |                    +-------------+
       |                    |  SPEAKING   |
       |                    +-------------+
       |          TTS done   /         \  click "Raise hand"
       |          <---------+           +--> (hard-stop TTS, open mic)
       |          /                          \
+-------+                                   +---------------------+
|       |                                   |                     |
| IDLE  |                                   | LISTENING_QUESTION  |
|       |                                   |                     |
+-------+                                   +---------------------+
       ^                                            |
       |                                            | 1.5s silence  OR
       |                                            | "Done speaking" click
       |                                            v
       |                                   +---------------------+
       | answer audio drained              | ANSWERING_QUESTION  |
       +-----------------------------------+                     |
                                           +---------------------+
```

**End-of-user-utterance signal**: this implementation uses **silence
detection** with a **1.5-second** silence threshold (RMS-based VAD on the
mic stream), with a manual "Done speaking" button as a fallback. Both fire
the `USER_DONE_SPEAKING` event into the state machine.

### Button enablement rules

| State                | Next | Raise hand | Done speaking |
|----------------------|------|------------|---------------|
| `IDLE`               | yes  | no         | no            |
| `SPEAKING`           | no   | yes        | no            |
| `LISTENING_QUESTION` | no   | no         | yes           |
| `ANSWERING_QUESTION` | no   | no         | no            |

### Half-duplex enforcement

Two layers:

1. **State-machine effects** (in `frontend/state-machine.js`): every
   transition that crosses the speak/listen boundary calls `stopTTS()` /
   `stopMic()` BEFORE calling `startMic()` / `startAnswerPlayback()`. The test
   suite asserts this strict ordering.
2. **Audio layer** (in `frontend/app.js`):
   - Entering `LISTENING_QUESTION` calls `resetPlayback()` (which
     `stop()`s every `AudioBufferSourceNode` for the active turn) before
     `getUserMedia` is invoked.
   - Entering `SPEAKING` or `ANSWERING_QUESTION` calls `closeMic()` (which
     `stop()`s every `MediaStreamTrack`) before any audio is scheduled.

Plus a **generation token**: each new turn bumps a counter, and any
late-arriving "TTS playback complete" event tagged with the previous
generation is rejected by the state machine, so a slow audio drain cannot
flip a now-`LISTENING_QUESTION` state back to `IDLE`.

## Architecture

```
live-test/
  backend/server.js      Express + ws relay; keeps GEMINI_API_KEY server-side
  frontend/
    index.html
    app.js               State machine + Web Audio playback + mic capture
    state-machine.js     Pure ES module, no DOM (so node:test can import it)
    styles.css
  paragraphs.json
  tests/
    state-machine.test.js
    timing.test.js
```

The browser opens a single WebSocket to `/ws`. The server's `connection`
handler opens a fresh `ai.live.connect({ model: ..., responseModalities:
['AUDIO'], realtimeInputConfig: { automaticActivityDetection: { disabled:
true } } })` session and relays JSON-framed messages in both directions:

| Browser → server         | Server forwards as                        |
|--------------------------|-------------------------------------------|
| `tts_request`            | `liveSession.sendClientContent({ turns })`|
| `activity_start`         | `sendRealtimeInput({ activityStart: {} })`|
| `activity_end`           | `sendRealtimeInput({ activityEnd: {} })`  |
| `audio_chunk` (PCM16/16k)| `sendRealtimeInput({ audio: ... })`       |

The model is configurable via `GEMINI_LIVE_MODEL`; default is
`gemini-2.5-flash-preview-native-audio-dialog`.

## Protocol reference

See [docs/GEMINI_LIVE_PROTOCOL.md](docs/GEMINI_LIVE_PROTOCOL.md) for a deep
dive on Gemini Live's signals and handshakes — the lifecycle, the
`sendClientContent` vs `sendRealtimeInput` distinction (load-bearing on
3.1+), the `serverContent.turnComplete` latch you need for correct UI
sync, manual vs automatic activity detection, and the model-specific
gotchas this project hit while being built.

## Known limitations

These are things this build did not verify end-to-end:

- **Live audio I/O was not exercised in the build environment.** The author
  cannot run a browser microphone or speakers from the build sandbox, so
  TTS playback, mic capture, the silence detector, and the actual
  Gemini Live audio round-trip have not been observed. The state machine
  contract that governs them is exhaustively unit-tested, however.
- The mic uses a `ScriptProcessorNode` rather than an `AudioWorklet` for
  portability (no separate worklet file). On modern browsers the worklet is
  preferable; this is a deliberate simplification.
- Mic audio is downsampled with naive nearest-neighbor from the
  `AudioContext` rate to 16 kHz. Adequate for speech but not pristine.
- The exact shape of `serverContent` chunks emitted by the Gemini Live SDK
  may evolve; the dispatcher in `app.js` looks for
  `payload.serverContent.modelTurn.parts[*].inlineData.data` and
  `payload.serverContent.turnComplete`. If a future SDK version restructures
  these, the audio playback glue may need updating.
- The Gemini Flash Live model name is a moving target. We default to
  `gemini-2.5-flash-preview-native-audio-dialog`; override via the
  `GEMINI_LIVE_MODEL` env var if a newer Flash Live revision ships.
- A "fake" `GEMINI_API_KEY` lets the server boot and serve the static page
  but every WebSocket connection attempt to `/ws` will fail at the
  Gemini handshake — this is expected and only a real API key unlocks audio.

## License

MIT — see [LICENSE](./LICENSE).
