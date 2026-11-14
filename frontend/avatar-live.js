// frontend/avatar-live.js
//
// The optional live avatar: a real person's photo (a parent, a teacher)
// that lip-syncs to the tutor's voice. A GPU machine renders it
// (avatar_service/); the tutor backend relays (WS /avatar). Without that
// machine nothing here runs and the drawn characters are used.
//
// How it stays in sync: while the live avatar is up, the tutor's speech is
// not played when it arrives. It goes to the avatar service, which sends
// back one video frame per 40 ms with that slice of the speech attached;
// the slice is played and the frame is shown at the moment its sound
// starts. Between turns the service sends frames with no sound (the face
// breathing and blinking), shown as they come.
//
// If the service goes quiet with speech still owed, the speech is played
// directly and the session carries on with sound only.
//
// parseFrame / FrameQueue / Pending are pure so they can be unit tested;
// createLiveAvatar touches the DOM and the socket.

export const FRAME_S = 0.04;
// The service renders in bursts (several frames at once, then a pause),
// so a turn starts this late; the frames that follow then arrive in time.
export const JITTER_S = 0.15;
export const STALL_MS = 2500; // speech owed this long with no frame = give up
const HEAD = 9; // u8 kind, u16 gen, u32 seq, u16 audio_len

// One binary message from the service (avatar_service/protocol.py).
export function parseFrame(buf) {
  const v = new DataView(buf);
  if (v.byteLength < HEAD || v.getUint8(0) !== 1) return null;
  const n = v.getUint16(7, true);
  return {
    gen: v.getUint16(1, true),
    seq: v.getUint32(3, true),
    audio: new Uint8Array(buf, HEAD, n),
    jpeg: new Uint8Array(buf, HEAD + n),
  };
}

// Frames waiting for their moment. Times are on the audio clock (seconds).
export class FrameQueue {
  constructor() {
    this.items = [];
    this.last = 0;
  }
  // A talking frame is due when its sound starts; an idle frame one frame
  // after the one before it. Talking takes over from idle frames that
  // were queued for later than its sound.
  push(image, startAt, now) {
    let t;
    if (startAt != null) {
      t = startAt;
      this.items = this.items.filter((f) => f.t < t);
    } else {
      t = Math.max(now, this.last + FRAME_S);
    }
    this.last = t;
    this.items.push({ t, image, talk: startAt != null });
    return t;
  }
  // The newest frame that is due, or null; older ones are discarded.
  take(now) {
    let due = null;
    while (this.items.length && this.items[0].t <= now) due = this.items.shift();
    return due;
  }
  // Barge-in: forget the talking frames not shown yet.
  dropTalk(now) {
    this.items = this.items.filter((f) => !f.talk);
    this.last = Math.min(this.last, now);
  }
}

// The speech sent to the service that has not come back yet, kept so it
// can still be played if the service stalls.
export class Pending {
  constructor() {
    this.chunks = [];
    this.bytes = 0;
  }
  add(u8) {
    this.chunks.push(u8);
    this.bytes += u8.length;
  }
  // `n` bytes came back with a frame.
  returned(n) {
    while (n > 0 && this.chunks.length) {
      const c = this.chunks[0];
      if (c.length <= n) {
        n -= c.length;
        this.bytes -= c.length;
        this.chunks.shift();
      } else {
        this.chunks[0] = c.subarray(n);
        this.bytes -= n;
        n = 0;
      }
    }
  }
  takeAll() {
    const out = this.chunks;
    this.chunks = [];
    this.bytes = 0;
    return out;
  }
}

// canvas: where the face is drawn. speaker: createSpeaker() from
// audio-io.js. onState("off" | "connecting" | "live" | "failed", detail).
export function createLiveAvatar({ canvas, speaker, base64ToUint8, onState = () => {}, log = () => {} }) {
  const g = canvas.getContext("2d");
  let ws = null;
  let state = "off";
  let gen = 0;
  let queue = new FrameQueue();
  let pending = new Pending();
  let lastFrameAt = 0;
  let decode = Promise.resolve(); // keeps frames in order through async decode
  let raf = null;

  function setState(s, detail) {
    if (s === state) return;
    state = s;
    onState(s, detail);
  }

  function draw() {
    raf = requestAnimationFrame(draw);
    const now = speaker.context().currentTime;
    const f = queue.take(now);
    if (f) {
      if (canvas.width !== f.image.width) {
        canvas.width = f.image.width;
        canvas.height = f.image.height;
      }
      g.drawImage(f.image, 0, 0);
      f.image.close?.();
    }
    // The service owes speech and has gone quiet: play it ourselves.
    if (state === "live" && pending.bytes > 0 && performance.now() - lastFrameAt > STALL_MS) {
      log("live avatar stalled; playing the voice directly");
      fail("stalled");
    }
  }

  function onFrame(buf) {
    const f = parseFrame(buf);
    if (!f) return;
    lastFrameAt = performance.now();
    const talk = f.audio.length > 0;
    if (talk && f.gen !== gen) return; // from before a barge-in
    let startAt = null;
    if (talk) {
      pending.returned(f.audio.length);
      startAt = speaker.play(f.audio, speaker.playing ? 0 : JITTER_S);
    }
    const myGen = gen;
    decode = decode
      .then(() => createImageBitmap(new Blob([f.jpeg], { type: "image/jpeg" })))
      .then((image) => {
        if (talk && myGen !== gen) return image.close?.();
        queue.push(image, startAt, speaker.context().currentTime);
        setState("live");
      })
      .catch(() => {});
  }

  function fail(why) {
    const owed = pending.takeAll();
    close();
    for (const c of owed) speaker.play(c);
    setState("failed", why);
  }

  function connect(face) {
    close();
    setState("connecting");
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const sock = new WebSocket(`${proto}//${location.host}/avatar`);
    sock.binaryType = "arraybuffer";
    ws = sock;
    sock.onopen = () => sock.send(JSON.stringify({ type: "hello", face }));
    sock.onmessage = (ev) => {
      if (sock !== ws) return;
      if (typeof ev.data !== "string") return onFrame(ev.data);
      const msg = JSON.parse(ev.data);
      if (msg.type === "error") {
        log(`live avatar: ${msg.message}`);
        fail(msg.message);
      }
    };
    sock.onclose = () => {
      if (sock === ws) fail("closed");
    };
    if (raf === null) raf = requestAnimationFrame(draw);
  }

  function close() {
    const sock = ws;
    ws = null;
    if (sock) {
      sock.onclose = null;
      try {
        sock.close();
      } catch {}
    }
    if (raf !== null) cancelAnimationFrame(raf);
    raf = null;
    queue = new FrameQueue();
    pending = new Pending();
    setState("off");
  }

  return {
    connect,
    close,
    get state() {
      return state;
    },
    // The tutor's speech (base64 PCM16 24 kHz). Through the avatar when it
    // is live, straight to the speaker otherwise.
    play(b64) {
      if (state !== "live" || ws?.readyState !== 1) return speaker.play(b64);
      if (pending.bytes === 0) lastFrameAt = performance.now();
      pending.add(base64ToUint8(b64));
      ws.send(JSON.stringify({ type: "audio", data: b64 }));
    },
    // The tutor finished its turn: render the last bit now.
    endTurn() {
      if (ws?.readyState === 1) ws.send(JSON.stringify({ type: "end" }));
    },
    // Barge-in: cut the picture with the sound.
    interrupt() {
      gen = (gen + 1) & 0xffff;
      pending.takeAll();
      queue.dropTalk(speaker.context().currentTime);
      if (ws?.readyState === 1) ws.send(JSON.stringify({ type: "interrupt", gen }));
    },
  };
}
