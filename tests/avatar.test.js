// Tests for frontend/avatar.js: which face the tutor shows, and the mouth.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  CHARACTERS,
  DEFAULT_CHARACTER,
  DOCK_LABELS,
  DOCK_STATES,
  MOOD_LABELS,
  MOODS,
  avatarMood,
  avatarSvg,
  characterLabel,
  characterVoice,
  dockState,
  menuPick,
  nextMouth,
  pickCharacter,
} from "../frontend/avatar.js";

const base = { live: true, speaking: false, listening: false, thinking: false, looking: false };

test("asleep until a session is live", () => {
  assert.equal(avatarMood({ ...base, live: false, speaking: true }), "sleep");
  assert.equal(avatarMood(base), "idle");
});

test("the tutor's own voice wins over the mic (echo while it talks)", () => {
  assert.equal(avatarMood({ ...base, speaking: true, listening: true }), "speaking");
});

test("thinking, or looking at the page after lookAtPaper", () => {
  assert.equal(avatarMood({ ...base, thinking: true }), "thinking");
  assert.equal(avatarMood({ ...base, thinking: true, looking: true }), "looking");
  // A stale looking flag alone doesn't change the face.
  assert.equal(avatarMood({ ...base, looking: true }), "idle");
});

test("listening while the student talks", () => {
  assert.equal(avatarMood({ ...base, listening: true }), "listening");
});

test("every mood has a label entry", () => {
  for (const m of MOODS) assert.ok(m in MOOD_LABELS, m);
});

test("mouth opens fast, closes slower, stays in [0, 1]", () => {
  const open = nextMouth(0, 0.2);
  assert.ok(open > 0.5 && open <= 1);
  const closing = nextMouth(1, 0);
  assert.ok(closing > 0.5 && closing < 1);
  assert.equal(nextMouth(0, 0), 0);
  let m = 0;
  for (let i = 0; i < 50; i++) m = nextMouth(m, 5);
  assert.ok(m <= 1);
});

test("characters have unique ids, colours and a default", () => {
  const ids = CHARACTERS.map((c) => c.id);
  assert.equal(new Set(ids).size, ids.length);
  assert.ok(ids.includes(DEFAULT_CHARACTER));
  assert.ok(CHARACTERS.length >= 6);
  for (const c of CHARACTERS) {
    assert.match(c.id, /^[a-z0-9-]+$/, c.id);
    assert.ok(c.name, c.id);
    for (const k of ["skin", "outline", "cheek", "pupil", "ring"]) assert.ok(c.colors?.[k], `${c.id}.${k}`);
  }
});

test("characters are original: no franchise names or characters", () => {
  const banned = /one ?piece|luffy|pok[eé]mon|pikachu|toy ?story|woody|buzz|lightyear|marvel|avenger|spider|iron ?man|star ?wars|jedi|sith|light ?saber|skywalker|vader|yoda/i;
  for (const c of CHARACTERS) assert.doesNotMatch(`${c.id} ${c.name} ${c.kind}`, banned, c.id);
});

test("unknown or missing character falls back to the default", () => {
  assert.equal(pickCharacter("pirate").id, "pirate");
  assert.equal(pickCharacter(" PIRATE ").id, "pirate");
  assert.equal(pickCharacter("nope").id, DEFAULT_CHARACTER);
  assert.equal(pickCharacter(null).id, DEFAULT_CHARACTER);
});

test("every drawn character has the face parts the moods animate", () => {
  for (const c of CHARACTERS) {
    const svg = avatarSvg(c);
    for (const part of ["avatar-ring", "avatar-eyes-open", "avatar-eyes-closed", "avatar-pupils", "avatar-smile", "avatar-talk", "avatar-spark"]) {
      assert.ok(svg.includes(`class="${part}`), `${c.id} ${part}`);
    }
    assert.equal(svg.split("<svg").length, 2, c.id); // one well-formed root
  }
});

test("licensed art replaces the face and keeps the talking mouth if placed", () => {
  const art = { id: "art", name: "Art", colors: { ring: "#fff" }, image: "/avatars/x.png", mouth: { cx: 50, cy: 70 } };
  const svg = avatarSvg(art);
  assert.ok(svg.includes('href="/avatars/x.png"'));
  assert.ok(svg.includes('class="avatar-talk"'));
  assert.ok(!svg.includes("avatar-eyes-open"));
  assert.ok(!avatarSvg({ ...art, mouth: undefined }).includes("avatar-talk"));
});

test("menu label names the kind of character", () => {
  assert.equal(characterLabel({ name: "Captain Sunny", kind: "straw-hat pirate" }), "Captain Sunny · straw-hat pirate");
  assert.equal(characterLabel({ name: "Solo" }), "Solo");
});

test("Avatar menu: pick shows a character, picking it again hides the avatar", () => {
  assert.deepEqual(menuPick({ current: "chalky", visible: true }, "pirate"), { character: "pirate", visible: true });
  assert.deepEqual(menuPick({ current: "pirate", visible: true }, "pirate"), { character: "pirate", visible: false });
  // Hidden: any pick, even the same one, shows it again.
  assert.deepEqual(menuPick({ current: "pirate", visible: false }, "pirate"), { character: "pirate", visible: true });
});

test("menu pictures get their own SVG ids", () => {
  const knight = CHARACTERS.find((c) => c.id === "knight");
  const svg = avatarSvg(knight, "avmenu-knight");
  assert.ok(svg.includes('id="avmenu-knight-glow"') && svg.includes("url(#avmenu-knight-glow)"));
  assert.ok(!svg.includes("#avatar-glow"));
});

test("the mic button: off, connecting, then who has the floor", () => {
  assert.equal(dockState({ ...base, live: false, speaking: true }), "off");
  assert.equal(dockState({ ...base, connected: false, listening: true }), "connecting");
  assert.equal(dockState({ ...base, connected: true }), "idle");
  assert.equal(dockState({ ...base, connected: true, listening: true }), "listening");
  assert.equal(dockState({ ...base, connected: true, speaking: true, listening: true }), "speaking");
  assert.equal(dockState({ ...base, connected: true, thinking: true, looking: true }), "looking");
});

test("every mic state has a label and a hint", () => {
  for (const s of DOCK_STATES) {
    assert.ok(DOCK_LABELS[s]?.state, s);
    assert.equal(typeof DOCK_LABELS[s].hint, "string");
  }
});

test("each character has its own default voice, from the server's voice list", () => {
  const py = readFileSync(new URL("../python_backend/voices.py", import.meta.url), "utf8");
  const list = (name) => {
    const block = py.slice(py.indexOf(`${name}:`), py.indexOf("\n]", py.indexOf(`${name}:`)));
    return new Set([...block.matchAll(/"id": "([^"]+)"/g)].map((m) => m[1]));
  };
  const known = { gemini: list("GEMINI_VOICES"), openai: list("OPENAI_VOICES") };
  for (const provider of ["gemini", "openai"]) {
    assert.ok(known[provider].size >= 10, provider);
    const used = CHARACTERS.map((c) => characterVoice(c, provider));
    for (const [i, v] of used.entries()) assert.ok(known[provider].has(v), `${CHARACTERS[i].id} ${provider} voice ${v}`);
    assert.equal(new Set(used).size, used.length, `${provider} voices differ per character`);
  }
  assert.equal(characterVoice(null, "gemini"), "");
  assert.equal(characterVoice(CHARACTERS[0], "nope"), "");
});
