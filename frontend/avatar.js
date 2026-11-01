// frontend/avatar.js
//
// The tutor's face, bottom-left of the board page (optional, Avatar button
// in the top bar). A round chalk-buddy that shows who has the floor, so
// the pauses in a voice conversation read as "it's listening" or "it's
// thinking" instead of dead air:
//   sleep     not connected (eyes closed)
//   idle      connected, nobody talking (blinks, breathes)
//   listening the student is talking (eyes wide, ring pulses)
//   thinking  student finished, no answer yet (looks up, sparks, like the
//             thinking brain)
//   looking   the tutor is reading the student's page (looks down)
//   speaking  tutor audio playing (mouth follows the voice)
//
// avatarMood / nextMouth are pure so they can be unit tested; the rest
// touches the DOM.

export const MOODS = ["sleep", "idle", "listening", "thinking", "looking", "speaking"];

// What the avatar shows, highest priority first. The tutor's own voice
// wins over the student's mic (that is mostly echo while it talks).
export function avatarMood({ live, speaking, listening, thinking, looking }) {
  if (!live) return "sleep";
  if (speaking) return "speaking";
  if (thinking) return looking ? "looking" : "thinking";
  if (listening) return "listening";
  return "idle";
}

export const MOUTH = {
  gain: 9, // playback RMS ~0.1 opens the mouth fully
  attack: 0.6, // opens fast...
  release: 0.25, // ...closes a little slower, so it doesn't flicker
};

// Mouth opening in [0, 1] for this frame from the playback level.
export function nextMouth(prev, rms, cfg = MOUTH) {
  const target = Math.min(1, Math.max(0, rms * cfg.gain));
  const k = target > prev ? cfg.attack : cfg.release;
  return prev + (target - prev) * k;
}

export const MOOD_LABELS = {
  sleep: "",
  idle: "",
  listening: "Listening",
  thinking: "Thinking…",
  looking: "Looking at your page…",
  speaking: "",
};

const SVG = `
<svg class="avatar-svg" viewBox="0 0 100 100" aria-hidden="true">
  <defs>
    <radialGradient id="avatar-face" cx="40%" cy="35%" r="70%">
      <stop offset="0%" stop-color="#bfe7ff" />
      <stop offset="60%" stop-color="#6cb8f0" />
      <stop offset="100%" stop-color="#3d86c6" />
    </radialGradient>
  </defs>
  <circle class="avatar-ring" cx="50" cy="52" r="45" />
  <g class="avatar-sparks">
    <path class="avatar-spark a1" d="M18 18 l6 5 -5 1 6 6" />
    <path class="avatar-spark a2" d="M82 16 l-6 6 5 1 -6 5" />
    <path class="avatar-spark a3" d="M50 2 l-2 6 4 -1 -2 6" />
  </g>
  <g class="avatar-body">
    <circle class="avatar-face" cx="50" cy="52" r="38" fill="url(#avatar-face)" />
    <circle class="avatar-cheek" cx="27" cy="62" r="5" />
    <circle class="avatar-cheek" cx="73" cy="62" r="5" />
    <g class="avatar-eyes-open">
      <ellipse class="avatar-eye" cx="37" cy="46" rx="7.5" ry="9" />
      <ellipse class="avatar-eye" cx="63" cy="46" rx="7.5" ry="9" />
      <g class="avatar-pupils">
        <circle class="avatar-pupil" cx="37" cy="47" r="4" />
        <circle class="avatar-pupil" cx="63" cy="47" r="4" />
        <circle class="avatar-glint" cx="38.5" cy="45" r="1.3" />
        <circle class="avatar-glint" cx="64.5" cy="45" r="1.3" />
      </g>
    </g>
    <g class="avatar-eyes-closed">
      <path d="M30 47 q7 5 14 0" />
      <path d="M56 47 q7 5 14 0" />
    </g>
    <path class="avatar-smile" d="M40 66 q10 8 20 0" />
    <ellipse class="avatar-talk" cx="50" cy="68" rx="7" ry="1" />
  </g>
</svg>`;

// Builds the avatar in `root` and returns { update(state), setVisible }.
// update() is cheap; call it every animation frame.
export function createAvatar(root, labelEl) {
  root.innerHTML = SVG;
  const talk = root.querySelector(".avatar-talk");
  let mood = null;
  let mouth = 0;

  function update(state) {
    const m = avatarMood(state);
    if (m !== mood) {
      mood = m;
      root.dataset.mood = m;
      if (labelEl) labelEl.textContent = MOOD_LABELS[m];
    }
    mouth = nextMouth(m === "speaking" ? mouth : 0, m === "speaking" ? state.level ?? 0 : 0);
    talk.setAttribute("ry", (1 + mouth * 8).toFixed(2));
    talk.setAttribute("rx", (7 + mouth * 2).toFixed(2));
  }

  return {
    update,
    get mood() {
      return mood;
    },
  };
}
