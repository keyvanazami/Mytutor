// frontend/avatar.js
//
// The tutor's face, bottom-left of the board page (optional, Avatar button
// in the top bar). A friendly face that shows who has the floor, so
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
// The student picks who the tutor looks like (the face button in the top
// bar); the characters are data in avatar-characters.js.
//
// avatarMood / nextMouth / avatarSvg are pure so they can be unit tested;
// createAvatar touches the DOM.

import { CHARACTERS, DEFAULT_CHARACTER, characterLabel, characterVoice, pickCharacter } from "./avatar-characters.js";

export { CHARACTERS, DEFAULT_CHARACTER, characterLabel, characterVoice, pickCharacter };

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

// The SVG for one character (avatar-characters.js). The face parts keep
// the same class names for every character so avatar.css can animate any
// of them by mood.
// `prefix` keeps the SVG ids unique when one character is drawn twice on
// the page (the avatar itself and its picture in the Avatar menu).
export function avatarSvg(c, prefix = "avatar") {
  const k = c.colors ?? {};
  const grad = `${prefix}-face-${c.id}`;
  const art = c.image
    ? `<image class="avatar-art" href="${c.image}" x="4" y="4" width="92" height="92" preserveAspectRatio="xMidYMid meet" />` +
      (c.mouth
        ? `<ellipse class="avatar-talk" cx="${c.mouth.cx}" cy="${c.mouth.cy}" rx="${c.mouth.w ?? 7}" ry="1" />`
        : "")
    : `${c.behind ?? ""}
    <circle class="avatar-face" cx="50" cy="56" r="34" fill="url(#${grad})" stroke="${k.outline}" />
    <ellipse class="avatar-shine" cx="38" cy="38" rx="9" ry="5" />
    ${c.overFace ?? ""}
    <ellipse class="avatar-cheek" cx="29" cy="65" rx="6" ry="4" fill="${k.cheek}" />
    <ellipse class="avatar-cheek" cx="71" cy="65" rx="6" ry="4" fill="${k.cheek}" />
    <g class="avatar-brows" stroke="${k.pupil}">
      <path class="avatar-brow" d="M32 39 q6 -4 11 -1" />
      <path class="avatar-brow" d="M57 38 q5 -3 11 1" />
    </g>
    <g class="avatar-eyes-open">
      <ellipse class="avatar-eye" cx="39" cy="50" rx="8" ry="9.5" />
      <ellipse class="avatar-eye" cx="61" cy="50" rx="8" ry="9.5" />
      <g class="avatar-pupils">
        <circle class="avatar-pupil" cx="39" cy="51.5" r="5" fill="${k.pupil}" />
        <circle class="avatar-pupil" cx="61" cy="51.5" r="5" fill="${k.pupil}" />
        <circle class="avatar-glint" cx="41" cy="49" r="1.8" />
        <circle class="avatar-glint" cx="63" cy="49" r="1.8" />
        <circle class="avatar-glint" cx="37.5" cy="54" r="0.9" />
        <circle class="avatar-glint" cx="59.5" cy="54" r="0.9" />
      </g>
    </g>
    <g class="avatar-eyes-closed" stroke="${k.pupil}">
      <path d="M31 51 q8 6 16 0" />
      <path d="M53 51 q8 6 16 0" />
    </g>
    <path class="avatar-smile" d="M40 68 q10 9 20 0" stroke="${k.pupil}" />
    <ellipse class="avatar-talk" cx="50" cy="71" rx="7" ry="1" />
    ${c.top ?? ""}`;
  return `
<svg class="avatar-svg" viewBox="0 0 100 100" aria-hidden="true" style="--avatar-ring:${k.ring ?? "#6cb8f0"}">
  <defs>
    <radialGradient id="${grad}" cx="40%" cy="32%" r="75%">
      <stop offset="0%" stop-color="${k.skinLight ?? k.skin}" />
      <stop offset="70%" stop-color="${k.skin}" />
      <stop offset="100%" stop-color="${k.skin}" />
    </radialGradient>
    <filter id="${prefix}-glow" x="-200%" y="-20%" width="500%" height="140%">
      <feGaussianBlur stdDeviation="2.2" />
    </filter>
  </defs>
  <circle class="avatar-ring" cx="50" cy="54" r="46" />
  <g class="avatar-sparks">
    <path class="avatar-spark a1" d="M10 18 l6 5 -5 1 6 6" />
    <path class="avatar-spark a2" d="M90 14 l-6 6 5 1 -6 5" />
    <path class="avatar-spark a3" d="M50 0 l-2 6 4 -1 -2 6" />
  </g>
  <g class="avatar-body">
    ${art}
  </g>
</svg>`.replaceAll("url(#avatar-glow)", `url(#${prefix}-glow)`);
}

// The tutor bar's Start / mic button (board.js): what it shows. Same
// priorities as the avatar's mood, plus "connecting" before the voice
// model's session is open. Works with the avatar hidden too.
export const DOCK_STATES = ["off", "connecting", "idle", "listening", "thinking", "looking", "speaking"];

export function dockState({ live, connected = true, ...rest }) {
  if (!live) return "off";
  if (!connected) return "connecting";
  const m = avatarMood({ live, ...rest });
  return m === "sleep" ? "off" : m;
}

export const DOCK_LABELS = {
  off: { state: "Start", hint: "tap and say hi" },
  connecting: { state: "Connecting…", hint: "tap to cancel" },
  idle: { state: "Your turn", hint: "just talk · tap to stop" },
  listening: { state: "Listening", hint: "tap to stop" },
  thinking: { state: "Thinking…", hint: "tap to stop" },
  looking: { state: "Looking at your page", hint: "tap to stop" },
  speaking: { state: "Talking", hint: "talk to interrupt" },
};

// The Avatar menu: picking a character shows it; picking the one already
// showing again hides the avatar ("unselect to hide").
export function menuPick({ current, visible }, picked) {
  if (visible && picked === current) return { character: current, visible: false };
  return { character: picked, visible: true };
}

// Builds the avatar in `root` and returns { update(state), setCharacter }.
// update() is cheap; call it every animation frame.
export function createAvatar(root, labelEl, characterId = DEFAULT_CHARACTER) {
  let character = null;
  let talk = null;
  let mood = null;
  let mouth = 0;

  function setCharacter(id) {
    character = pickCharacter(id);
    root.innerHTML = avatarSvg(character);
    root.dataset.character = character.id;
    root.title = character.name;
    talk = root.querySelector(".avatar-talk");
    mood = null; // re-apply the mood to the new face on the next update
    return character;
  }

  function update(state) {
    const m = avatarMood(state);
    if (m !== mood) {
      mood = m;
      root.dataset.mood = m;
      if (labelEl) labelEl.textContent = MOOD_LABELS[m];
    }
    mouth = nextMouth(m === "speaking" ? mouth : 0, m === "speaking" ? state.level ?? 0 : 0);
    if (talk) {
      const w = Number(talk.dataset.w ?? (talk.dataset.w = talk.getAttribute("rx")));
      talk.setAttribute("ry", (1 + mouth * 8).toFixed(2));
      talk.setAttribute("rx", (w + mouth * 2).toFixed(2));
    }
  }

  setCharacter(characterId);
  return {
    update,
    setCharacter,
    get character() {
      return character;
    },
    get mood() {
      return mood;
    },
  };
}
