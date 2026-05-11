# Gemini Live — protocol notes

A practical reference for how the Gemini Live API works in the JS SDK
(`@google/genai`), focused on the signals and handshakes you actually have
to get right to build a half-duplex voice app like this one. Everything
here is grounded in what we hit while building `live-test`, plus the
authoritative Google docs.

If you are looking for a marketing overview, read [ai.google.dev/gemini-api/docs/live-api](https://ai.google.dev/gemini-api/docs/live-api). This file is for the protocol mechanics.

---

## 1. Connection lifecycle

Gemini Live runs over a single bidirectional WebSocket. The SDK wraps it as
`ai.live.connect({ model, config, callbacks })` and returns a `LiveSession`
object you call `sendClientContent` / `sendRealtimeInput` on.

```
   client                              server
     │                                    │
     │ ──────────── open WS ───────────►  │
     │                                    │
     │ ◄──────── BidiGenerateContentSetup ┤   (init handshake)
     │                                    │
     │ ──── BidiGenerateContentClientContent / ClientRealtimeInput ────►
     │ ◄─── BidiGenerateContentServerContent (audio / text deltas)  ───
     │ ◄─── serverContent.turnComplete=true                          ───
     │                                    │
     │ ────────── close (any) ──────────► │
```

Lifecycle events the JS SDK surfaces via `callbacks`:

| Event       | Meaning                                                       |
|-------------|---------------------------------------------------------------|
| `onopen`    | WS handshake done; you may now send messages.                 |
| `onmessage` | Server frame received. Your handler decodes the union type.   |
| `onerror`   | Transport or auth error. Often delivered just before `onclose`. |
| `onclose`   | Session is dead. Inspect `event.reason` to decide what to do. |

Common close reasons we observed:

- `Request had invalid authentication credentials.` — your API key is the wrong type. AI Studio keys begin with `AIzaSy`. OAuth access tokens (`AQ.…`) won't work without `vertexai: true`.
- `Precondition check failed.` — you broke a protocol rule. The model and SDK list says what's allowed; common cause is sending `sendClientContent` after the session has already opened on Gemini 3.1+ (see §6).

---

## 2. Setup config — what each field actually does

```js
const session = await ai.live.connect({
  model: "gemini-2.5-flash-native-audio-latest",
  config: {
    responseModalities: [Modality.AUDIO],
    realtimeInputConfig: {
      automaticActivityDetection: { disabled: true },
    },
  },
  callbacks: { onopen, onmessage, onerror, onclose },
});
```

| Field                                                 | Purpose                                                                                                                                                                            |
|-------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `responseModalities`                                  | What you want back. `[AUDIO]` for voice; `[TEXT]` for transcripts; you can include both but most models pick one path per turn.                                                    |
| `realtimeInputConfig.automaticActivityDetection`      | Server-side VAD. **Default: enabled** — server decides when the user finished speaking. **`{ disabled: true }`** — you signal turn boundaries manually with `activityStart/End`.   |
| `outputAudioTranscription` / `inputAudioTranscription` | If you want word-level transcripts of either side as a side-stream.                                                                                                                |
| `speechConfig`                                         | Choose voice, language. Optional.                                                                                                                                                  |
| `systemInstruction`                                    | The system prompt. Sent once on connect.                                                                                                                                           |

**Picking the model is half the battle.** Each model variant supports a
different subset of the above. As of writing:

- `gemini-2.5-flash-native-audio-latest` and the dated previews — full
  feature set including manual activity detection.
- `gemini-3.1-flash-live-preview` — newer, but **also restricts
  `sendClientContent`** (see §6); manual activity detection works.

Always cross-check support against `https://ai.google.dev/gemini-api/docs/live-api/capabilities` for the model you are pinning.

---

## 3. Sending things to the model

There are two send methods and you must use them for the right purposes.

### 3.1 `sendClientContent({ turns, turnComplete })`

This is for **seeding initial conversation history** — for example, replaying
prior turns when reconnecting. On Gemini 3.1+ that is *the only* time it is
legal; calling it for live messaging after the session has opened produces
`Precondition check failed.`

```js
session.sendClientContent({
  turns: [
    { role: "user", parts: [{ text: "Hi, who are you?" }] },
    { role: "model", parts: [{ text: "I'm a model." }] },
  ],
  turnComplete: true,
});
```

### 3.2 `sendRealtimeInput({ … })`

This is the workhorse. It accepts one of several union shapes per call:

| Shape                                               | When to send                                                                                                                                  |
|-----------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| `{ text: "…" }`                                     | You want the model to receive text and respond. **Use this for live text input on 2.5 *and* 3.1.** Treated as a complete user turn server-side. |
| `{ audio: { data: <base64-pcm>, mimeType: "audio/pcm;rate=16000" } }` | Streaming user audio chunk. Send as you capture from the mic; format is **16-bit signed PCM little-endian @ 16 kHz**.                         |
| `{ activityStart: {} }`                             | (Manual VAD only) "User turn begins now." You generally call this once and follow with `audio` chunks.                                          |
| `{ activityEnd: {} }`                               | (Manual VAD only) "User turn ends now." Tells the server to commit and respond.                                                                 |
| `{ videoStart / videoEnd / video }`                 | Same idea for camera/screen frames if your model is multimodal.                                                                               |

**The critical rule:** with `automaticActivityDetection.disabled = true`, every user audio segment must be wrapped by an `activityStart` *before* and `activityEnd` *after*. Sending `activityEnd` without an open user activity → server may close with `Precondition check failed.`

---

## 4. Receiving things — the `serverContent` envelope

Server frames arrive on `onmessage`. The shape that matters for half-duplex
audio is:

```js
{
  serverContent: {
    modelTurn: {
      parts: [
        { inlineData: { mimeType: "audio/pcm;rate=24000", data: "<base64>" } },
        // possibly more parts in the same frame, or text parts
      ],
    },
    turnComplete: false,        // becomes true on the *final* frame of the turn
    interrupted: false,         // true if your barge-in caused the model to stop
    generationComplete: false,  // server set internal generation done; usually
                                // followed by turnComplete in the same/next frame
    inputTranscription:  { text: "...", finished: bool },   // optional, if enabled
    outputTranscription: { text: "...", finished: bool },   // optional, if enabled
    groundingMetadata: { ... },  // present when the model used search/tools
  },
}
```

Other top-level union shapes you may see on `onmessage`:

- `setupComplete: {}` — the server-side setup (instructions, tools, compile)
  is done. The SDK also resolves `connect()` around this point.
- `toolCall: { functionCalls: [...] }` — model wants to invoke a tool.
- `toolCallCancellation` — model retracted a tool call.
- `goAway: { timeLeft: "..." }` — server is about to close, often for a
  rolling restart.
- `sessionResumptionUpdate: { newHandle, resumable: bool }` — handle for
  reconnecting without losing state.

---

## 5. The signals you must wire up (and the order they fire)

### 5.1 The model speaking

```
client → sendRealtimeInput({ text: "..." })
        ─────────────────────────────────────────►
                                              server
client ◄────── serverContent.modelTurn.parts[*].inlineData (chunk 1)
client ◄────── serverContent.modelTurn.parts[*].inlineData (chunk 2)
                ...
client ◄────── serverContent.modelTurn.parts[*].inlineData (chunk N)
client ◄────── serverContent.turnComplete = true
```

`turnComplete` is the **only** trustworthy "done speaking" signal. Audio
chunks arrive streaming, so your local "all scheduled `BufferSourceNode`s
have ended" check will go true *between* chunks — the queue is empty for
a few ms while the next chunk is in flight. **If you flip your UI on the
local drain alone, you will enable the Next button mid-paragraph.**

The correct pattern is a two-condition latch:

```js
let turnCompleteReceived = false;

function maybeFireTurnDone() {
  if (!turnCompleteReceived) return;
  if (activeSources.length > 0) return;   // still playing audio
  // …fire SPEECH_COMPLETE state-machine event…
}

// onmessage:
if (msg.serverContent?.turnComplete) {
  turnCompleteReceived = true;
  maybeFireTurnDone();
}

// each BufferSource.onended:
maybeFireTurnDone();

// reset on new turn:
turnCompleteReceived = false;
```

This is what the bug `c209137` ("Fix UI sync") in this repo fixed.

### 5.2 The user speaking (manual VAD, half-duplex)

```
client: stop any active model audio                    (hard-stop, not fade)
client → sendRealtimeInput({ activityStart: {} })
client → sendRealtimeInput({ audio: { ...chunk1 } })
client → sendRealtimeInput({ audio: { ...chunk2 } })
        ...
client → sendRealtimeInput({ activityEnd:   {} })       // commit
                                              server
client ◄────── serverContent.modelTurn.parts[*].inlineData (answer audio)
client ◄────── serverContent.turnComplete = true
```

Important: with manual VAD, the server does **not** start generating the
answer until it sees `activityEnd`. If your end-of-utterance detector
(silence detection, manual button) misses, the user will sit waiting
forever.

### 5.3 Barge-in (raise hand)

```
user clicks "Raise hand"
client: stop all model audio sources, call audioContext.suspend()
client: optionally signal interrupt via SDK if the model supports it
client → automaticActivityDetection ? user audio just begins flowing
                                    : sendRealtimeInput({ activityStart: {} })
                                      then audio chunks
                                      then sendRealtimeInput({ activityEnd: {} })
client ◄────── serverContent.interrupted = true   (if server-side VAD detected it)
client ◄────── new modelTurn (the answer)
```

There is no separate "cancel current generation" call. Stopping audio
locally + starting user activity is the cancellation. The server will
emit `interrupted: true` in a subsequent frame to acknowledge it.

---

## 6. Model-specific gotchas we hit

### 6.1 Gemini 3.1 — `sendClientContent` is for history seeding only

On `gemini-3.1-flash-live-preview` (and likely successors), calling
`sendClientContent` after the session is open closes the session with
`Precondition check failed.`

- **Use `sendRealtimeInput({ text })` for live text input.** It is treated
  as a complete user turn and works on both 2.5 and 3.1.
- The 3.1 docs explicitly call this out under "Capabilities → Send and
  receive": [ai.google.dev/gemini-api/docs/live-api/capabilities](https://ai.google.dev/gemini-api/docs/live-api/capabilities).
- This is the bug `a3139b3` in this repo fixed.

### 6.2 Streaming-drain false-positive (model-agnostic)

See §5.1. Hits any model. Fixed by latching `turnComplete`.

### 6.3 API key vs OAuth token

`new GoogleGenAI({ apiKey })` expects an AI Studio key
(`AIzaSy…`). If you pass an OAuth access token (`AQ.…` or `ya29.…`), the
server returns `Request had invalid authentication credentials.` because
the SDK is sending it as `?key=<token>` rather than as
`Authorization: Bearer <token>`.

For OAuth-based access (Vertex AI / service account / `gcloud auth
application-default print-access-token`), initialize the SDK as
`new GoogleGenAI({ vertexai: true, project, location })` and let it pick
up Application Default Credentials, **not** as `{ apiKey }`.

### 6.4 Audio formats are asymmetric

| Direction          | Encoding                                      |
|--------------------|-----------------------------------------------|
| **Client → server**| `audio/pcm;rate=16000`, 16-bit signed LE PCM. |
| **Server → client**| `audio/pcm;rate=24000`, 16-bit signed LE PCM. |

If you reuse the same `AudioContext` sample rate constant for both
directions, mic capture will be slow-played and the server will reject
your audio. They are different.

### 6.5 `getUserMedia` requires a secure context

`navigator.mediaDevices` is `undefined` on plain HTTP origins that aren't
`localhost`. Either serve the page from `localhost` (SSH-forwarded if you
must), or put it behind HTTPS — Tailscale Serve works well for dev:

```bash
tailscale serve --bg --https=8443 http://localhost:3123
```

This is a browser security policy, not a Gemini issue, but every voice
project has to deal with it.

---

## 7. State-machine contract for half-duplex

```
                      ┌──────┐
            CLICK ───►│ IDLE │◄─── ANSWER_PLAYBACK_COMPLETE
            NEXT  ┌──►└──────┘     CLICK_PAUSE (user pause; stopTTS + gen++)
            CLICK_│      │  │      TTS_PLAYBACK_COMPLETE (natural end)
            PREV  │      │  └─── CLICK_RAISE_HAND (follow-up / between-paragraph)
                  │      │       ──────────────────┐
                  │      ▼                         │
                  │ ┌──────────┐                   │
                  │ │ SPEAKING │                   │
                  │ └──────────┘                   │
                  │       │                        │
                  │       │ CLICK_RAISE_HAND       │
                  │       ▼                        ▼
                  │ ┌─────────────────────────────────┐
                  │ │       LISTENING_QUESTION        │
                  │ └─────────────────────────────────┘
                  │       │
                  │       │ USER_DONE_SPEAKING
                  │       ▼
                  │ ┌──────────────────┐
                  └─┤ ANSWERING_       │
                    │   QUESTION       │
                    └──────────────────┘
```

`CLICK_RAISE_HAND` is legal in **both** `SPEAKING` (interrupt mid-read)
and `IDLE` (ask a follow-up to a prior answer, or use the auto-advance
window between paragraphs to ask a question). The two paths share the
same `LISTENING_QUESTION → ANSWERING_QUESTION → IDLE` chain — no extra
state is needed. The post-Q&A "resume the partly-read paragraph" hook
fires only when the raise-hand was an interruption from `SPEAKING`; for
follow-ups from `IDLE` the hook is suppressed via a one-shot
`raiseHandWasFollowUp` flag in `app.js`, since there is nothing to resume.

`CLICK_PAUSE` from `SPEAKING` lands in `IDLE` just like a natural
`TTS_PLAYBACK_COMPLETE`, with two extra side effects:

1. `stopTTS()` cuts every scheduled audio buffer immediately.
2. The generation counter is bumped, so a `TTS_PLAYBACK_COMPLETE` for the
   audio we just cut becomes stale and is rejected when it eventually
   fires from `BufferSourceNode.onended`.

After the pause transition, the frontend computes the resume slice from
the captured `outputAudioTranscription` (the same path used for the
raise-hand resume) and stores it in `pendingResumeText`. The Pause button
re-labels as **Resume** in `IDLE`; clicking it fires `CLICK_NEXT` without
moving `currentIndex`, and `startTTS` picks up `pendingResumeText`
instead of the paragraph head. Manual `Next` or `Prev` clears the
pending resume and starts a fresh paragraph.

`Prev` is **not** a new event — it decrements `currentIndex` in the app
layer and then fires the existing `CLICK_NEXT`. The state machine never
needs to know which paragraph is being read.

Hard invariants this app enforces (and that the tests verify):

1. The **mic** is hard-stopped (`MediaStreamTrack.stop()`) before any TTS audio plays.
2. The **TTS audio** is hard-stopped (`BufferSource.stop()` on every active source) before `getUserMedia` is called.
3. The **Next button** is enabled iff the state is exactly `IDLE`. It is *never* enabled simultaneously with mic active.
4. **Stale events are rejected** by a generation counter: a `TTS_PLAYBACK_COMPLETE` arriving from a generation older than the current one is dropped. Without this, a slow drain after the user already raised hand could flip you back to `IDLE` and re-enable Next while you are listening.

See `frontend/state-machine.js` for the implementation and
`tests/timing.test.js` / `tests/state-machine.test.js` for the
verification.

---

## 8. UI ↔ voice synchronization in this app

This section is concrete to `live-test` (rather than the abstract protocol).
It documents how the buttons, paragraph text, the per-paragraph SVG
diagram, and the audio playback are kept in lockstep with the model's
turn — and how stale events are rejected so the UI never opens a button
at the wrong moment.

### 8.1 The two clocks we have to merge

The hard problem is that **the UI is driven by two independent clocks**:

1. **Audio clock** — `BufferSourceNode.onended` fires when each scheduled
   chunk finishes playing locally.
2. **Server-turn clock** — `serverContent.turnComplete = true` arrives
   over the WebSocket when Gemini decides the model turn is done.

Either one alone is wrong:

- Trusting only the audio clock → the queue can be momentarily empty
  *between* streamed chunks, so we'd flip the UI to IDLE mid-paragraph
  and re-enable Next while the speaker is still talking.
- Trusting only the server clock → `turnComplete` typically arrives
  *while* the last few chunks are still queued for playback (the SDK
  fires it as soon as the model finishes generating, before any local
  drain), so we'd flip the UI to IDLE while audio is still playing.

The fix is to wait for **both** ([`frontend/app.js:118`](../frontend/app.js)):

```js
let turnCompleteReceived = false;       // latched on serverContent.turnComplete

function maybeFireTurnDone(generation) {
  if (generation !== activeTurnGeneration) return;  // stale-event guard (§8.4)
  if (!turnCompleteReceived) return;                // server isn't done yet
  if (activeSources.length > 0) return;             // still playing audio
  if (sm.state === STATES.SPEAKING) {
    sm.send(EVENTS.TTS_PLAYBACK_COMPLETE, { generation });
  } else if (sm.state === STATES.ANSWERING_QUESTION) {
    sm.send(EVENTS.ANSWER_PLAYBACK_COMPLETE);
  }
}
```

`maybeFireTurnDone` is the **only** code path that flips state out of
`SPEAKING` / `ANSWERING_QUESTION` on a successful read-through. It is
called from two places:

- **`BufferSource.onended`** — fires after each chunk drains. Triggers a
  re-check (will no-op until `turnCompleteReceived` is also true).
- **The Gemini message handler**, when `payload.serverContent.turnComplete
  === true` — sets `turnCompleteReceived = true`, then triggers the same
  re-check (will no-op until audio drains).

Whichever signal lands second is the one that actually fires the event.

### 8.2 Button enablement is a pure function of state

The state machine ([`frontend/state-machine.js`](../frontend/state-machine.js))
exposes four derived flags that the render loop reads directly:

| State                    | `canClickNext` | `canRaiseHand` | `canSignalDoneSpeaking` | `canPause` |
|--------------------------|:--------------:|:--------------:|:-----------------------:|:----------:|
| `IDLE`                   |       ✓       |       ✓       |           ✗            |     ✗     |
| `SPEAKING`               |       ✗       |       ✓       |           ✗            |     ✓     |
| `LISTENING_QUESTION`     |       ✗       |       ✗       |           ✓            |     ✗     |
| `ANSWERING_QUESTION`     |       ✗       |       ✗       |           ✗            |     ✗     |

`canRaiseHand` is true in `IDLE` so the user can ask a follow-up after a
prior answer or use the inter-paragraph auto-advance window to ask a
question. `canClickNext` is still strictly `IDLE`-only — the half-duplex
"Next is never enabled while mic is active" invariant continues to hold.
`canPause` is only true in `SPEAKING` since there's nothing to pause
otherwise; the Pause button is re-purposed as **Resume** in `IDLE` when
`pendingResumeText !== null` (a UI-layer concern outside the state machine).

The Prev button is also a pure UI-layer construct — it's enabled exactly
when `canClickNext` is true *and* `currentIndex > 0`. The state machine
treats the resulting click as an ordinary `CLICK_NEXT`.

`render()` runs after every state-machine `send()` and toggles
`button.disabled`. There is no other place buttons get enabled, which
makes the half-duplex invariants impossible to violate from the UI side
(["Next is enabled iff state == IDLE" is enforced by construction, not by
discipline](../frontend/app.js)). The test suite asserts the table above
([`tests/state-machine.test.js`](../tests/state-machine.test.js)) and the
half-duplex consequence — that "Next is *never* enabled simultaneously
with mic active" — separately
([`tests/timing.test.js`](../tests/timing.test.js)).

### 8.3 What happens on each user gesture (timeline)

#### Click "Next" (transition: `IDLE` → `SPEAKING`)

```
time   user / DOM event                     state-machine effect              audio / UI side-effect
────   ────────────────                     ─────────────────────             ──────────────────────
t+0    nextBtn.click                        —                                 currentIndex += 1
t+0                                         —                                 paragraphText.textContent = ...
t+0                                         —                                 updateVisualForIndex()  ←  <img src> swaps
t+0                                         —                                 audioCtx.resume()       ←  user-gesture autoplay unblock
t+0    sm.send(CLICK_NEXT)                  enter SPEAKING                    —
t+0                                         effect: startTTS                  closeMic() (defensive)
t+0                                         effect: startTTS                  turnCompleteReceived = false
t+0                                         effect: startTTS                  ws → { tts_request, text }
t+0                                         render()                          Next.disabled=true, RaiseHand.disabled=false
t+~50ms                                     ←─────── audio chunk #1
t+~50ms                                     ←─────── audio chunk #2
…                                           ←─────── audio chunks
t+~Xs                                       ←─── serverContent.turnComplete   turnCompleteReceived = true; maybeFireTurnDone()
t+~Xs+δ                                     audio drains                      maybeFireTurnDone() fires
t+~Xs+δ  sm.send(TTS_PLAYBACK_COMPLETE)     enter IDLE                        —
t+~Xs+δ                                     render()                          Next.disabled=false, RaiseHand.disabled=true
```

Note the visual swap happens **before** the state-machine event, on the
DOM click handler. By the time the first audio chunk hits the speakers,
the new diagram is already on screen.

#### Click "Raise hand" (transition: `SPEAKING` → `LISTENING_QUESTION`)

```
time   user event                           sm effect                         audio / UI side-effect
────   ──────────                           ──────────                        ──────────────────────
t+0    raiseHandBtn.click                   —                                 —
t+0    sm.send(CLICK_RAISE_HAND)            exit SPEAKING                     effect: stopTTS → resetPlayback()
                                                                              ↳ stop() every active BufferSource
                                                                              ↳ activeSources = []
                                                                              ↳ activeTurnGeneration = null
                                            enter LISTENING_QUESTION          effect: sendActivityStart → ws { activity_start }
                                            enter LISTENING_QUESTION          effect: startMic → getUserMedia(...)
                                            render()                          RaiseHand.disabled=true, Done.disabled=false
t+~50ms  mic open                           —                                 mic samples flow → sendRealtimeInput({ audio })
```

The audio cut is *synchronous* with the click — `resetPlayback()` runs in
the same task as the SM transition, so `BufferSource.stop()` fires before
the browser yields. This is what the
"raise-hand at t=1s into 3s playback cancels TTS within 50ms" test
verifies: cancellation is bounded by the synchronous code path, not by
wall-clock.

### 8.4 The generation counter (stale-event rejection)

Each time the SM enters a state that owns audio playback (`SPEAKING` or
`ANSWERING_QUESTION`), the effect bumps a generation counter and stores
it in `activeTurnGeneration`. Every audio-related event includes the
generation it was scheduled under, and every check verifies the
generation is current.

Concrete failure this prevents:

```
SPEAKING (gen=N)                     →  audio scheduled, tagged gen=N
user clicks Raise hand               →  enter LISTENING_QUESTION, activeTurnGeneration = null
                                        (audio is stopped, but a leftover onended may still fire)
chunk N's onended fires              →  maybeFireTurnDone(N)
                                        ↳ generation !== activeTurnGeneration → IGNORED ✓
```

Without the guard, the leftover onended would call back into the SM and
attempt a `TTS_PLAYBACK_COMPLETE` transition that is illegal from
`LISTENING_QUESTION` (and would either be silently dropped by the SM's
illegal-transition handling, or — worse, in a buggy version — flip state
back to `IDLE` and re-enable Next while the user is mid-question).
[`tests/timing.test.js`](../tests/timing.test.js) asserts this case
explicitly: "stale TTS-complete arriving AFTER raise-hand does NOT flip
back to IDLE".

### 8.5 What the visual is synced to (and what it isn't)

The per-paragraph SVG is swapped **on the DOM click**, before the
state-machine event is dispatched. This makes the visual feel
instantaneous and keeps it firmly tied to `currentIndex`, *not* to any
audio event. Specifically:

- Visual updates **on Next click**, before the model has even been asked
  for audio. Latency to first paint is dominated by `<img>` decode
  (~10ms for ~3-6 KB SVGs), not the network.
- Visual does **not** revert on raise-hand. The user is still on
  paragraph N — they've just paused to ask a question. The diagram for
  paragraph N stays on screen during `LISTENING_QUESTION` and
  `ANSWERING_QUESTION`.
- Visual does **not** advance on Q&A completion. After
  `ANSWERING_QUESTION → IDLE`, the same paragraph N is still shown; the
  user can press Next to move to N+1.

This decoupling is intentional: the visual is the topical frame for the
paragraph, not a frame of the audio.

### 8.6 The `audioCtx.resume()` dance

Browsers block audio playback until a user gesture has resumed the
`AudioContext`. `nextBtn.click` is the qualifying gesture for the very
first paragraph; we call `await audioCtx.resume()` in the click handler
*before* sending `CLICK_NEXT`. After that the context stays running
across paragraphs unless we explicitly suspend it (we don't).

A subtle consequence: if the page is left idle long enough for the
browser to auto-suspend the context, the *first* paragraph after that
may have a brief silent prelude. Refresh fixes it.

## 9. Python SDK nuances (`google-genai`)

The Python SDK is wire-compatible with the JS SDK — same WebSocket, same
JSON shapes underneath — but the **client surface is meaningfully
different**, and several of those differences will silently break a
straight port if you're not aware. This section documents the ones we
hit while building `python_backend/` to match `backend/server.js`.

For the file-by-file layout of the Python port, see
[`python_backend/README.md`](../python_backend/README.md).

### 9.1 Imports and client construction

```python
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
```

The SDK package on PyPI is `google-genai`; the import is
`from google import genai`. Don't be misled by older `google-generativeai`
tutorials — that is a different, deprecated package.

The Live methods are under `client.aio.live` (the async client). All
calls below are coroutines.

### 9.2 Connecting — typed config, not plain dict

The JS SDK accepts a config dict:

```js
const session = await ai.live.connect({
  model,
  config: {
    responseModalities: [Modality.AUDIO],
    realtimeInputConfig: { automaticActivityDetection: { disabled: true } },
    outputAudioTranscription: {},
  },
});
```

The Python SDK uses **typed Pydantic objects** for the same shape:

```python
config = types.LiveConnectConfig(
    response_modalities=["AUDIO"],
    realtime_input_config=types.RealtimeInputConfig(
        automatic_activity_detection=types.AutomaticActivityDetection(
            disabled=True,
        ),
    ),
    output_audio_transcription=types.AudioTranscriptionConfig(),
)

async with client.aio.live.connect(model=LIVE_MODEL, config=config) as session:
    ...
```

Two consequences:

1. **Field names are snake_case in Python.** `responseModalities` →
   `response_modalities`, `automaticActivityDetection` →
   `automatic_activity_detection`, etc. These are aliased to camelCase on
   the wire automatically — see §9.5.
2. **`connect()` is an async context manager**, not a function returning
   a session you tear down by hand. The `async with` block holds the WS
   open; exiting the block closes it.

### 9.3 The `session.receive()` trap — one turn per iterator

This is the **single biggest behavioral difference** from the JS SDK,
and the cause of the "audio works for paragraph 1 but not 2" bug.

The JS SDK delivers server frames via a long-lived `onmessage` callback
that fires for the entire session lifetime. You handle one `tts_request`,
get audio frames, get `turnComplete`, then you handle the next
`tts_request` on the same session and the callback fires again.

The Python SDK delivers them via an **async iterator**, and that iterator
**explicitly breaks out of its loop after `serverContent.turnComplete`**
(see [`google/genai/live.py:456-460`](https://github.com/googleapis/python-genai/blob/main/google/genai/live.py)):

```python
async def receive(self):
    while result := await self._receive():
        if result.server_content and result.server_content.turn_complete:
            yield result
            break  # ← iterator exits after one turn
        yield result
```

So this innocuous-looking relay loop only works for one paragraph:

```python
# WRONG — exits after the first turnComplete and never resumes.
async for msg in session.receive():
    await client_ws.send_text(json.dumps(msg.model_dump(...)))
```

For multi-turn sessions, you have to **wrap `receive()` in an outer loop**
and re-enter it after each turn:

```python
# RIGHT — re-enter receive() for each subsequent turn.
while True:
    had_any = False
    async for msg in session.receive():
        had_any = True
        await client_ws.send_text(json.dumps(msg.model_dump(
            mode="json", by_alias=True, exclude_none=True
        )))
    # An empty receive() means the underlying WS to Gemini closed.
    # Anything else means a turn just ended; loop and wait for the next.
    if not had_any:
        break
```

This is in [`python_backend/server.py`](../python_backend/server.py) under
`relay_from_gemini()`. Without this the session stays "open" from
`async with`'s perspective but no messages flow after the first turn.

### 9.4 `send_realtime_input` — same union, snake_case keyword args

```python
# Text input (treated as a complete user turn, mirrors JS).
await session.send_realtime_input(text="Read this aloud: ...")

# Manual VAD turn signaling — empty dicts are accepted as the typed shape.
await session.send_realtime_input(activity_start={})
await session.send_realtime_input(activity_end={})

# Streaming user audio. NOTE: `data` wants raw bytes, not base64;
# `mime_type` is snake_case.
await session.send_realtime_input(
    audio={"data": pcm_bytes, "mime_type": "audio/pcm;rate=16000"},
)
```

Subtleties:

- The `audio.data` field wants `bytes`, not a base64 string. If you're
  relaying from a browser that sends base64 (as our frontend does), call
  `base64.b64decode(...)` first.
- `mime_type` is snake_case; the SDK rewrites it to `mimeType` on the wire.
- The `activity_start` / `activity_end` keyword args accept an empty dict
  `{}` — Pydantic upcasts it to `ActivityStart()` / `ActivityEnd()`. You
  do **not** need to import the typed wrappers just to send a no-arg
  signal.

### 9.5 Pydantic snake_case vs the camelCase wire format

Every Live response message is a Pydantic model whose Python attribute
names are snake_case (`server_content`, `model_turn`, `inline_data`,
`mime_type`, `turn_complete`, `output_transcription`). The JS-API
camelCase names that the JSON wire format uses (and that the JS frontend
in this project reads — `serverContent.modelTurn.parts[*].inlineData.data`)
are stored as **field aliases**.

`model_dump()` and `model_dump_json()` default to attribute names
(snake_case). To get the wire-shape JSON the frontend expects, you must
pass `by_alias=True`:

```python
# WRONG — the frontend reads `payload.serverContent.modelTurn.parts[*].
# inlineData.data` and won't find it under snake_case names. Audio
# arrives but plays silently because the decode path never runs.
payload = msg.model_dump(mode="json", exclude_none=True)

# RIGHT
payload = msg.model_dump(mode="json", by_alias=True, exclude_none=True)
```

This applies to **every** Pydantic model coming out of the SDK if you're
forwarding it to a non-Python consumer. See `relay_from_gemini()` in
`python_backend/server.py` for the surface where it matters.

### 9.6 The `bytes`-as-base64 trap — Pydantic emits URL-safe, JS wants standard

The SDK's `Blob` type stores audio data as `bytes`. The SDK's BaseModel
sets `model_config.ser_json_bytes='base64'`, which sounds reassuring but
**Pydantic's `'base64'` mode is URL-safe base64 without padding** — it
emits `-`/`_` instead of `+`/`/` and drops trailing `=`.

The browser's `atob()` strictly accepts standard base64 with padding only.
URL-safe characters and missing padding both throw. If you forward a
Pydantic dump straight to a browser, audio arrives but the decode path
silently throws on every chunk and you hear nothing.

The fix is to walk the dumped payload and re-encode any `inlineData.data`
fields:

```python
def _to_standard_b64(s: str) -> str:
    pad = "=" * (-len(s) % 4)
    raw = base64.urlsafe_b64decode(s + pad)
    return base64.b64encode(raw).decode("ascii")

def _normalize_inline_data(payload):
    """Walk in-place; fix every inlineData.data field's base64 variant."""
    if isinstance(payload, dict):
        for k, v in payload.items():
            if k in ("inlineData", "inline_data") and isinstance(v, dict):
                data = v.get("data")
                if isinstance(data, str) and (
                    "-" in data or "_" in data or len(data) % 4 != 0
                ):
                    v["data"] = _to_standard_b64(data)
            else:
                _normalize_inline_data(v)
    elif isinstance(payload, list):
        for item in payload:
            _normalize_inline_data(item)
```

Apply this *after* `model_dump(by_alias=True)`. The walker is targeted
at `inlineData` so legitimate `-`/`_` characters in text fields aren't
clobbered. Implementation: `python_backend/server.py`.

### 9.7 Symptoms cheat sheet — what each Python pitfall looks like

| Symptom                                                      | Likely cause                                  |
|--------------------------------------------------------------|-----------------------------------------------|
| Frontend connects, no `gemini` messages ever flow            | Forgot to wrap `receive()` in an outer loop and the test never sends a tts_request before the first iteration; OR config object is wrong shape and `connect()` failed silently — check the WS error frame. |
| First paragraph plays, second one is dead silent             | `receive()` exited after the first `turnComplete` (§9.3). |
| Audio chunks arrive in the WS payload but nothing plays      | `model_dump` without `by_alias=True` (§9.5) — frontend reads `serverContent.*` and finds `server_content.*` instead. |
| `payload` looks shape-correct but browser console shows base64 decode errors | URL-safe base64 from Pydantic (§9.6).         |
| `Precondition check failed.` close on the WS                 | Same protocol rule as JS — `sendClientContent`-like history seeding restrictions on 3.1+, or `activityEnd` without an open user activity. |

### 9.8 Diff cheat sheet — JS ↔ Python equivalents

| JS (`@google/genai`)                                           | Python (`google-genai`)                                     |
|----------------------------------------------------------------|-------------------------------------------------------------|
| `new GoogleGenAI({ apiKey })`                                  | `genai.Client(api_key=...)`                                 |
| `await ai.live.connect({ model, config, callbacks })`          | `async with client.aio.live.connect(model=, config=) as session:` |
| `Modality.AUDIO`                                               | `"AUDIO"` (string) or `types.Modality.AUDIO`                |
| `session.sendRealtimeInput({ text })`                          | `await session.send_realtime_input(text=...)`               |
| `session.sendRealtimeInput({ activityStart: {} })`             | `await session.send_realtime_input(activity_start={})`      |
| `session.sendRealtimeInput({ audio: { data, mimeType } })`     | `await session.send_realtime_input(audio={"data": bytes, "mime_type": ...})` |
| `callbacks.onmessage = msg => ...`                             | `async for msg in session.receive():` (per turn — see §9.3) |
| Wire field `serverContent.turnComplete`                        | `msg.server_content.turn_complete` (Python attr) / `serverContent.turnComplete` (alias) |
| `session.close()`                                              | exit the `async with` block                                 |

---

## 10. References

- Gemini Live API capabilities (canonical):
  https://ai.google.dev/gemini-api/docs/live-api/capabilities
- Gemini 3.1 Flash Live preview model card:
  https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-live-preview
- `@google/genai` (JS SDK) source:
  https://github.com/googleapis/js-genai
- `google-genai` (Python SDK) source:
  https://github.com/googleapis/python-genai
- Google's own SDK skill guide (mirrors the protocol rules):
  https://github.com/google-gemini/gemini-skills/blob/main/skills/gemini-live-api-dev/SKILL.md
- Tailscale Serve (for HTTPS dev):
  https://tailscale.com/kb/1242/tailscale-serve
