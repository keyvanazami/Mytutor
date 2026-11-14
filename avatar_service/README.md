# Avatar service

A talking avatar made from one photo of a real person (a parent, a
teacher). It lip-syncs to the tutor's voice live and replaces the drawn
character in the tutor bar while a session runs. It is optional: without it
the board works exactly as before.

It runs on a machine with an NVIDIA GPU (built on an RTX 4090 under Windows
WSL2 Ubuntu) and uses [Ditto](https://github.com/antgroup/ditto-talkinghead)
for the lip-sync.

## How it fits together

```
iPad board ── WS /avatar ── tutor backend (Mac) ── ssh tunnel ── avatar service (GPU)
```

1. The board gets the tutor's speech from Gemini / OpenAI as before. With a
   live face picked it does not play it; it sends it to the avatar service.
2. The service renders 25 frames a second and sends each frame back with
   the 40 ms of speech it belongs to. The board plays the sound and shows
   the frame together, so lips and voice cannot drift apart. The price is
   that the voice is heard later, by however long rendering takes.
3. Between turns the service feeds the model silence, so the face keeps
   blinking and moving a little by itself.
4. On barge-in the board drops the frames it has queued and the service
   throws away what it rendered for the old turn.
5. If the service goes quiet for 2.5 s with speech still owed, the board
   plays that speech itself and carries on with the drawn character.

Measured on the RTX 4090 (WSL2), 512 px picture: the service can render
about 50 frames a second, so 25 is comfortable; the voice is heard roughly
0.7 to 1 s later than without the avatar; after a barge-in the face is back
to idling in about half a second. `python -m avatar_service.bench` measures
this against a running service.

Two things made the 4090 fast enough, both applied by `engines/trt_fast.py`
and `setup_ditto.sh`: Ditto's pipeline threads no longer run inference on
the GPU at the same time (27 -> 42 fps), and the TensorRT engines are built
for this GPU instead of the generic shipped ones.

`protocol.py` has the messages, `stream.py` the logic above (no I/O, unit
tested in `tests/python/test_avatar_stream.py`), `engines/` the models
(`ditto`, and `placeholder`: a photo with a mouth blob, no GPU, for testing
the plumbing), `server.py` the web service.

## Set up the GPU machine (once)

```bash
scripts/avatar-deploy.sh          # copy this folder to ~/avatar/service there
ssh o@bigbadboy 'wsl -d Ubuntu -- bash -ls' < avatar_service/setup_ditto.sh
```

`setup_ditto.sh` clones Ditto into `~/avatar/ditto-talkinghead`, makes a
`ditto` conda env, downloads the model weights (about 6 GB) and builds the
GPU-specific engines (about half an hour).

## Faces

A face is one image in `~/avatar/service/avatar_service/faces/` on the GPU
machine: `mom.jpg` shows up in the board's Avatar menu as "Mom, live video".
Use a sharp, front-facing photo with the mouth closed, head and shoulders,
at least 512 px.

Photos are never committed (the folder is git-ignored), never copied by the
deploy script and never leave the GPU machine. Only use a photo of someone
who agreed to it.

## Run

```bash
scripts/avatar-run.sh             # service on the GPU machine + tunnel to 127.0.0.1:8890
```

and in the tutor's `.env`:

```
AVATAR_URL=ws://127.0.0.1:8890/stream
```

Restart the tutor backend. On the board, the Avatar menu now lists the
faces under the drawn characters; pick one and press Start.

Knobs on the GPU machine (environment of `avatar-run.sh` or the service):
`AVATAR_ENGINE` (`ditto` | `placeholder`), `AVATAR_PORT`, `AVATAR_FACES`,
`AVATAR_JPEG_QUALITY`, and for Ditto `DITTO_MAX_SIZE` (picture size, default
512), `DITTO_STEPS`, `DITTO_OVERLAP` (see `engines/ditto.py`), and
`AVATAR_SPEECH_LEAD`, `AVATAR_FLUSH` (see `stream.py`).
