// frontend/avatar-characters.js
//
// The tutor characters the student can pick (Character menu in the top bar,
// avatar.js draws them). Each one is plain data, so a character can be
// added, restyled or swapped for licensed art without touching avatar.js.
//
// These are ORIGINAL characters in the spirit of worlds kids like (a
// straw-hat pirate, a pocket-monster buddy, a wind-up toy cowboy, a caped
// hero, a space knight). They are not, and must not be drawn to look like,
// any franchise's characters; tests/avatar.test.js checks the names.
//
// Fields:
//   id        stable key, saved in localStorage ("mytutor.character")
//   name      shown in the menu
//   kind      a few words after the name in the menu
//   colors    skin (face fill), skinLight (highlight), outline, cheek,
//             pupil, ring (the listening/talking ring)
//   behind    SVG drawn behind the face (ears, cape, hood, sword, ...)
//   overFace  SVG drawn on the face under the eyes (mask, freckles, ...)
//   top       SVG drawn over everything (hat, hair, hood edge, ...)
//   image     OPTIONAL url of licensed art (square, transparent PNG/SVG).
//             When set it replaces the drawn face; `mouth: {cx, cy, w}`
//             (viewBox units, 0-100) puts the talking mouth on the art,
//             leave it out for no mouth. Everything else (ring, sparks,
//             bobbing, labels) still works.
//
// Accessory classes avatar.css animates by mood:
//   acc-sway  gentle side-to-side (capes, tails)
//   acc-perk  lifts when listening (ears)
//   acc-glow  brightens while thinking/speaking (sword, star)
//   acc-tip   little tip while speaking (hats)
// Each needs a transform-origin; give it with style="transform-origin:x y".

export const DEFAULT_CHARACTER = "chalky";

// Each character has a default voice per voice model (ids from
// python_backend/voices.py), used unless the student picked a voice
// in the Voice menu:
//   Chalky        Achird (friendly)   / marin (warm)
//   Captain Sunny Fenrir (excitable)  / ballad (expressive)
//   Puffo         Leda (youthful)     / coral (bright)
//   Dusty         Algenib (gravelly)  / cedar (calm)
//   Mighty Mo     Orus (firm)         / echo (resonant)
//   Astra         Kore (firm)         / sage (gentle)

export const CHARACTERS = [
  {
    id: "chalky",
    name: "Chalky",
    kind: "chalk buddy",
    voices: { gemini: "Achird", openai: "marin" },
    colors: { skin: "#6cb8f0", skinLight: "#cdeeff", outline: "#2a6aa3", cheek: "#ff9cc2", pupil: "#1d2b3a", ring: "#6cb8f0" },
    behind: "",
    overFace: "",
    top: `
      <g class="acc-tip" style="transform-origin:50px 22px">
        <path d="M38 24 q-2 -10 7 -9 q2 -8 9 -3 q7 -5 9 3 q8 1 4 9" fill="#cdeeff" stroke="#2a6aa3" stroke-width="2" stroke-linejoin="round" />
      </g>`,
  },
  {
    id: "pirate",
    name: "Captain Sunny",
    kind: "straw-hat pirate",
    voices: { gemini: "Fenrir", openai: "ballad" },
    colors: { skin: "#f5c6a0", skinLight: "#ffe6d2", outline: "#a8683f", cheek: "#ff8f8f", pupil: "#2a1d14", ring: "#f2c94c" },
    behind: "",
    overFace: `
      <path d="M19 50 q2 -12 9 -9 q2 -8 9 -4 q4 -6 9 -2 q5 -5 9 0 q5 -4 9 2 q7 -3 9 4 q7 -2 8 9 q-6 -5 -11 -3 q-2 -5 -9 -3 q-5 -4 -10 0 q-6 -4 -11 0 q-6 -3 -9 3 q-6 -2 -11 3 z" fill="#2b2420" />`,
    top: `
      <g class="acc-tip" style="transform-origin:50px 34px">
        <path d="M30 34 q0 -22 20 -22 q20 0 20 22 z" fill="#f4d36b" stroke="#b58b2e" stroke-width="2" stroke-linejoin="round" />
        <path d="M30.5 28 h39 v6 h-39 z" fill="#e0453a" />
        <path d="M37 18 l3 3 M45 14 l2 4 M56 14 l-2 4 M63 18 l-3 3" stroke="#c9a23f" stroke-width="1.4" stroke-linecap="round" />
        <ellipse cx="50" cy="35" rx="41" ry="7.5" fill="#f4d36b" stroke="#b58b2e" stroke-width="2" />
        <path d="M14 36 q36 7 72 0" fill="none" stroke="#c9a23f" stroke-width="1.2" stroke-dasharray="2 3" />
      </g>`,
  },
  {
    id: "critter",
    name: "Puffo",
    kind: "pocket-monster buddy",
    voices: { gemini: "Leda", openai: "coral" },
    colors: { skin: "#86dcc6", skinLight: "#d9fff3", outline: "#2f8c78", cheek: "#ff9fb8", pupil: "#203a34", ring: "#7fe3c9" },
    behind: `
      <g class="acc-sway" style="transform-origin:78px 80px">
        <path d="M76 80 q22 2 16 -18 q-4 -10 -12 -4 q8 2 4 10 q-4 6 -12 4 z" fill="#b48cff" stroke="#6b4bc2" stroke-width="2" stroke-linejoin="round" />
      </g>
      <g class="acc-perk" style="transform-origin:30px 34px">
        <circle cx="25" cy="27" r="13" fill="#86dcc6" stroke="#2f8c78" stroke-width="2" />
        <circle cx="25" cy="27" r="7" fill="#ffc4d4" />
      </g>
      <g class="acc-perk" style="transform-origin:70px 34px">
        <circle cx="75" cy="27" r="13" fill="#86dcc6" stroke="#2f8c78" stroke-width="2" />
        <circle cx="75" cy="27" r="7" fill="#ffc4d4" />
      </g>`,
    overFace: `
      <path class="acc-glow" style="transform-origin:50px 31px" d="M50 25 l1.9 4 4.3 .5 -3.2 3 .9 4.3 -3.9 -2.2 -3.9 2.2 .9 -4.3 -3.2 -3 4.3 -.5 z" fill="#ffe066" stroke="#d9a400" stroke-width="1" stroke-linejoin="round" />`,
    top: "",
  },
  {
    id: "toy",
    name: "Dusty",
    kind: "wind-up toy cowboy",
    voices: { gemini: "Algenib", openai: "cedar" },
    colors: { skin: "#f6d2ae", skinLight: "#fff1e2", outline: "#b07a4f", cheek: "#ff8a80", pupil: "#3a2414", ring: "#ffb74d" },
    behind: `
      <g class="acc-sway" style="transform-origin:86px 60px">
        <rect x="84" y="57" width="9" height="5" rx="2" fill="#9aa5b1" stroke="#5f6b78" stroke-width="1.5" />
        <path d="M92 50 q8 0 8 9.5 q0 9.5 -8 9.5 z" fill="#c7d0d9" stroke="#5f6b78" stroke-width="1.5" />
      </g>`,
    overFace: `
      <path d="M17 54 h3 M80 54 h3" stroke="#b07a4f" stroke-width="1.4" stroke-linecap="round" />
      <path d="M30 84 q20 10 40 0 l-6 9 q-14 5 -28 0 z" fill="#ffd54f" stroke="#c99a00" stroke-width="1.5" stroke-linejoin="round" />
      <circle cx="40" cy="88" r="1.2" fill="#c99a00" /><circle cx="50" cy="90" r="1.2" fill="#c99a00" /><circle cx="60" cy="88" r="1.2" fill="#c99a00" />`,
    top: `
      <g class="acc-tip" style="transform-origin:50px 32px">
        <path d="M33 31 q-1 -18 8 -19 q5 0 9 4 q4 -4 9 -4 q9 1 8 19 z" fill="#2f9aa8" stroke="#1d6670" stroke-width="2" stroke-linejoin="round" />
        <path d="M33.5 26 h33 v5 h-33 z" fill="#1d6670" />
        <path d="M10 30 q8 9 40 8 q32 1 40 -8 q-6 10 -40 12 q-34 -2 -40 -12 z" fill="#2f9aa8" stroke="#1d6670" stroke-width="2" stroke-linejoin="round" />
        <path d="M18 34 q32 8 64 0" fill="none" stroke="#bfeef3" stroke-width="1.1" stroke-dasharray="2.5 2.5" />
      </g>`,
  },
  {
    id: "hero",
    name: "Mighty Mo",
    kind: "caped hero",
    voices: { gemini: "Orus", openai: "echo" },
    colors: { skin: "#eab48b", skinLight: "#ffdcc0", outline: "#9a5f3a", cheek: "#ff8d8d", pupil: "#22172e", ring: "#ff6b6b" },
    behind: `
      <g class="acc-sway" style="transform-origin:50px 70px">
        <path d="M24 70 q-18 14 -14 28 h80 q4 -14 -14 -28 z" fill="#e53e4f" stroke="#a51f2f" stroke-width="2" stroke-linejoin="round" />
        <path d="M30 76 q-8 10 -6 22 M70 76 q8 10 6 22" fill="none" stroke="#a51f2f" stroke-width="1.4" />
      </g>`,
    overFace: `
      <path d="M22 47 q2 -10 14 -10 q9 0 14 5 q5 -5 14 -5 q12 0 14 10 q-1 10 -14 10 q-9 0 -14 -6 q-5 6 -14 6 q-13 0 -14 -10 z" fill="#6f4bd8" stroke="#43298f" stroke-width="1.6" />`,
    top: `
      <path d="M24 38 q2 -20 26 -21 q24 1 26 21 q-6 -8 -14 -9 q-4 6 -12 5 q4 -3 3 -7 q-14 2 -29 11 z" fill="#3b2a20" />
      <path class="acc-glow" style="transform-origin:50px 22px" d="M52 13 l-6 10 h5 l-3 8 8 -11 h-5 l3 -7 z" fill="#ffd54f" stroke="#c99a00" stroke-width="1" stroke-linejoin="round" />`,
  },
  {
    id: "knight",
    name: "Astra",
    kind: "space knight",
    voices: { gemini: "Kore", openai: "sage" },
    colors: { skin: "#f2c8a4", skinLight: "#ffe8d6", outline: "#9b6a45", cheek: "#ff9a9a", pupil: "#1f2a3a", ring: "#7df3ff" },
    behind: `
      <g class="acc-glow" style="transform-origin:91px 50px">
        <rect x="88" y="8" width="6" height="66" rx="3" fill="#7df3ff" filter="url(#avatar-glow)" />
        <rect x="89.5" y="10" width="3" height="62" rx="1.5" fill="#f1ffff" />
      </g>
      <rect x="87" y="74" width="8" height="18" rx="2" fill="#aab4bf" stroke="#596472" stroke-width="1.5" />
      <path d="M87 79 h8 M87 84 h8" stroke="#596472" stroke-width="1.2" />
      <path d="M50 10 q-40 2 -40 46 q0 30 14 40 h52 q14 -10 14 -40 q0 -44 -40 -46 z" fill="#7a5a3c" stroke="#4e3824" stroke-width="2" />`,
    overFace: "",
    top: `
      <path d="M50 14 q-34 2 -36 40 q-1 18 6 30 q2 -26 6 -40 q8 -18 24 -19 q16 1 24 19 q4 14 6 40 q7 -12 6 -30 q-2 -38 -36 -40 z" fill="#8c6a48" stroke="#4e3824" stroke-width="1.6" stroke-linejoin="round" />`,
  },
];

// The character for a saved/URL id; unknown ids fall back to the default.
export function pickCharacter(id, list = CHARACTERS) {
  const want = String(id ?? "").trim().toLowerCase();
  return list.find((c) => c.id === want) ?? list.find((c) => c.id === DEFAULT_CHARACTER) ?? list[0];
}

// "Captain Sunny · straw-hat pirate" for the menu.
// The voice a character speaks with on `provider` ("gemini" / "openai"),
// or "" when it has none (the server then uses its own default).
export function characterVoice(c, provider) {
  return c?.voices?.[provider] || "";
}

export function characterLabel(c) {
  return c.kind ? `${c.name} · ${c.kind}` : c.name;
}
