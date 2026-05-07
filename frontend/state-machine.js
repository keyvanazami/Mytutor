// state-machine.js
//
// Pure (no DOM, no Web Audio) state machine for the half-duplex paragraph reader.
//
// This module is deliberately framework-free and side-effect-free so it can be
// imported and exercised by node:test without a browser. Side effects (stopping
// audio, suspending the audio context, opening the mic) are delivered through
// injected callbacks (`effects`) which the tests can mock.
//
// Half-duplex invariant: at any instant, at most one of {playback active,
// mic active} is true. The state machine enforces this by ALWAYS calling the
// appropriate stop-the-other-side effect during its transitions, BEFORE
// signaling the new side to start. See README and inline comments below.

export const STATES = Object.freeze({
  IDLE: "IDLE",
  SPEAKING: "SPEAKING",
  LISTENING_QUESTION: "LISTENING_QUESTION",
  ANSWERING_QUESTION: "ANSWERING_QUESTION",
});

export const EVENTS = Object.freeze({
  CLICK_NEXT: "CLICK_NEXT",
  TTS_PLAYBACK_COMPLETE: "TTS_PLAYBACK_COMPLETE",
  CLICK_RAISE_HAND: "CLICK_RAISE_HAND",
  USER_DONE_SPEAKING: "USER_DONE_SPEAKING",
  ANSWER_PLAYBACK_COMPLETE: "ANSWER_PLAYBACK_COMPLETE",
});

// Defines which events are legal in which state. Any event arriving in a state
// where it is not listed is rejected (returns false from .send()).
const TRANSITIONS = {
  [STATES.IDLE]: {
    [EVENTS.CLICK_NEXT]: STATES.SPEAKING,
  },
  [STATES.SPEAKING]: {
    [EVENTS.TTS_PLAYBACK_COMPLETE]: STATES.IDLE,
    [EVENTS.CLICK_RAISE_HAND]: STATES.LISTENING_QUESTION,
  },
  [STATES.LISTENING_QUESTION]: {
    [EVENTS.USER_DONE_SPEAKING]: STATES.ANSWERING_QUESTION,
  },
  [STATES.ANSWERING_QUESTION]: {
    [EVENTS.ANSWER_PLAYBACK_COMPLETE]: STATES.IDLE,
  },
};

// Effect names the state machine may invoke during transitions. Tests inject
// no-op or recording mocks; the real frontend wires these to Web Audio + WS.
const NOOP_EFFECTS = {
  startTTS: () => {},
  stopTTS: () => {},
  startMic: () => {},
  stopMic: () => {},
  sendActivityStart: () => {},
  sendActivityEnd: () => {},
  startAnswerPlayback: () => {},
  stopAnswerPlayback: () => {},
};

export class StateMachine {
  constructor({ effects = {}, onStateChange = () => {} } = {}) {
    this.state = STATES.IDLE;
    this.effects = { ...NOOP_EFFECTS, ...effects };
    this.onStateChange = onStateChange;
    // Monotonic generation counter used to defeat stale-event races.
    // When entering SPEAKING we capture this; if a TTS_PLAYBACK_COMPLETE event
    // arrives later but the generation has advanced (because the user already
    // raised their hand), we reject it as stale.
    this._generation = 0;
  }

  // Convenience flags: the UI layer reads these to decide button enablement.
  // Tests verify these against every state.
  get canClickNext() {
    return this.state === STATES.IDLE;
  }
  get canRaiseHand() {
    return this.state === STATES.SPEAKING;
  }
  get canSignalDoneSpeaking() {
    return this.state === STATES.LISTENING_QUESTION;
  }
  // Half-duplex invariant the test suite asserts: mic must never be active in
  // a state where playback is active or about to start.
  get isMicActiveAllowed() {
    return this.state === STATES.LISTENING_QUESTION;
  }
  get isPlaybackActiveAllowed() {
    return (
      this.state === STATES.SPEAKING || this.state === STATES.ANSWERING_QUESTION
    );
  }

  // Returns the current generation token. Frontend code that schedules an
  // async TTS-complete callback should capture this and pass it back via
  // .send(EVENTS.TTS_PLAYBACK_COMPLETE, { generation }) so stale completions
  // don't flip a now-LISTENING state back to IDLE.
  get generation() {
    return this._generation;
  }

  send(event, payload = {}) {
    const allowed = TRANSITIONS[this.state]?.[event];
    if (!allowed) {
      return false;
    }

    // Stale-event guard: if the caller passed a generation token that no
    // longer matches the current one, the event is from a previous "turn"
    // and must be ignored. This is the race the test suite calls out:
    // a TTS-complete arriving AFTER raise-hand was clicked.
    if (
      event === EVENTS.TTS_PLAYBACK_COMPLETE &&
      payload.generation !== undefined &&
      payload.generation !== this._generation
    ) {
      return false;
    }

    const from = this.state;
    const to = allowed;

    // Run side-effects in an order that preserves the half-duplex invariant.
    // The rule is: tear down the *other* modality BEFORE bringing up the new
    // one. Each branch documents which side is being torn down and why.
    if (from === STATES.IDLE && to === STATES.SPEAKING) {
      // Mic is not running here, but stopMic() is idempotent and cheap;
      // calling it makes the invariant defensive against weird browser states.
      this.effects.stopMic();
      this.state = to;
      this._generation += 1;
      this.effects.startTTS({ generation: this._generation });
    } else if (from === STATES.SPEAKING && to === STATES.IDLE) {
      // Natural completion: TTS already drained itself. No mic to deal with.
      this.state = to;
    } else if (from === STATES.SPEAKING && to === STATES.LISTENING_QUESTION) {
      // Hard-stop TTS first (no fade), then bump generation so any in-flight
      // TTS-complete event becomes stale, then open the mic.
      this.effects.stopTTS();
      this._generation += 1;
      this.state = to;
      this.effects.sendActivityStart();
      this.effects.startMic();
    } else if (
      from === STATES.LISTENING_QUESTION &&
      to === STATES.ANSWERING_QUESTION
    ) {
      // User finished asking. Close mic FIRST so it cannot bleed into the
      // playback we're about to start (half-duplex). Then signal Gemini that
      // the user turn is over and prepare to play the answer.
      this.effects.stopMic();
      this.effects.sendActivityEnd();
      this._generation += 1;
      this.state = to;
      this.effects.startAnswerPlayback({ generation: this._generation });
    } else if (
      from === STATES.ANSWERING_QUESTION &&
      to === STATES.IDLE
    ) {
      // Answer audio drained naturally. Nothing to tear down.
      this.state = to;
    }

    this.onStateChange({ from, to, event, generation: this._generation });
    return true;
  }
}
