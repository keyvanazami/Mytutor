// Disk-backed LessonStore round-trip tests. Uses a unique temp directory
// per test so runs don't interfere. The abstract LessonStore interface is
// also exercised — calling any method on the base class should throw.

import { test } from "node:test";
import assert from "node:assert/strict";
import { promises as fs } from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  LessonStore,
  DiskLessonStore,
  createLessonStore,
} from "../../legacy/backend/lesson-store.js";

async function makeTmpDir(label) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), `lesson-store-${label}-`));
  return root;
}

function sampleLesson() {
  // Mirrors the in-memory shape that server.js stores.
  const visuals = new Map();
  visuals.set(0, "export function init(c) { c.textContent='hello-0'; return ()=>{}; }");
  visuals.set(1, "export function init(c) { c.textContent='hello-1'; return ()=>{}; }");
  const visualKinds = new Map();
  visualKinds.set(0, "js");
  visualKinds.set(1, "image");
  return {
    topic: "Photosynthesis",
    paragraphs: [
      { text: "Plants do this.", bullets: ["light", "water", "CO2"] },
      { text: "Then they do that.", bullets: ["sugar", "oxygen"] },
    ],
    sources: { wikipedia: [{ title: "Photosynthesis", url: "https://en.wikipedia.org/wiki/Photosynthesis" }] },
    sourceIds: ["wikipedia"],
    level: "enthusiast",
    visuals,
    visualKinds,
    createdAt: 1700000000000,
  };
}

test("LessonStore abstract methods throw on the base class", async () => {
  const s = new LessonStore();
  await assert.rejects(() => s.save("a", {}), /not implemented/);
  await assert.rejects(() => s.load("a"), /not implemented/);
  await assert.rejects(() => s.list(), /not implemented/);
  await assert.rejects(() => s.delete("a"), /not implemented/);
  await assert.rejects(() => s.has("a"), /not implemented/);
});

test("DiskLessonStore: save → load round-trip preserves all fields", async () => {
  const rootDir = await makeTmpDir("roundtrip");
  const store = new DiskLessonStore({ rootDir });
  const id = "abc123def456";
  const lesson = sampleLesson();
  const manifest = await store.save(id, lesson);

  assert.equal(manifest.id, id);
  assert.equal(manifest.topic, "Photosynthesis");
  assert.equal(manifest.paragraphCount, 2);
  assert.equal(manifest.level, "enthusiast");
  assert.deepEqual(manifest.visualKinds, { "0": "js", "1": "image" });

  // Files were written.
  const dir = path.join(rootDir, id);
  await fs.access(path.join(dir, "manifest.json"));
  await fs.access(path.join(dir, "visuals", "paragraph-0.js"));
  await fs.access(path.join(dir, "visuals", "paragraph-1.js"));

  const loaded = await store.load(id);
  assert.ok(loaded, "load should return non-null");
  assert.equal(loaded.topic, "Photosynthesis");
  assert.equal(loaded.level, "enthusiast");
  assert.deepEqual(loaded.sourceIds, ["wikipedia"]);
  assert.deepEqual(loaded.paragraphs, lesson.paragraphs);
  assert.ok(loaded.visuals instanceof Map);
  assert.equal(loaded.visuals.size, 2);
  assert.match(loaded.visuals.get(0), /hello-0/);
  assert.match(loaded.visuals.get(1), /hello-1/);
  assert.ok(loaded.visualKinds instanceof Map);
  assert.equal(loaded.visualKinds.get(0), "js");
  assert.equal(loaded.visualKinds.get(1), "image");
});

test("DiskLessonStore: load returns null for a missing id", async () => {
  const rootDir = await makeTmpDir("missing");
  const store = new DiskLessonStore({ rootDir });
  const result = await store.load("nonexistent");
  assert.equal(result, null);
});

test("DiskLessonStore: has() returns true/false correctly", async () => {
  const rootDir = await makeTmpDir("has");
  const store = new DiskLessonStore({ rootDir });
  assert.equal(await store.has("abc"), false);
  await store.save("abc", sampleLesson());
  assert.equal(await store.has("abc"), true);
});

test("DiskLessonStore: list returns metadata sorted by savedAt descending", async () => {
  const rootDir = await makeTmpDir("list");
  const store = new DiskLessonStore({ rootDir });
  // Save three lessons with a small gap so savedAt differs.
  await store.save("aaa", { ...sampleLesson(), topic: "first" });
  await new Promise((r) => setTimeout(r, 5));
  await store.save("bbb", { ...sampleLesson(), topic: "second" });
  await new Promise((r) => setTimeout(r, 5));
  await store.save("ccc", { ...sampleLesson(), topic: "third" });

  const items = await store.list();
  assert.equal(items.length, 3);
  // Newest first.
  assert.equal(items[0].topic, "third");
  assert.equal(items[1].topic, "second");
  assert.equal(items[2].topic, "first");
  // Each entry has the lightweight metadata only.
  for (const it of items) {
    assert.ok(typeof it.id === "string");
    assert.ok(typeof it.paragraphCount === "number");
    assert.ok(typeof it.savedAt === "number");
    assert.equal(it.paragraphs, undefined);
    assert.equal(it.visuals, undefined);
  }
});

test("DiskLessonStore: list returns [] when the dir doesn't exist", async () => {
  const rootDir = path.join(os.tmpdir(), `lesson-store-noexist-${Date.now()}`);
  const store = new DiskLessonStore({ rootDir });
  const items = await store.list();
  assert.deepEqual(items, []);
});

test("DiskLessonStore: delete removes the lesson on disk and reports success", async () => {
  const rootDir = await makeTmpDir("delete");
  const store = new DiskLessonStore({ rootDir });
  await store.save("xyz", sampleLesson());
  assert.equal(await store.has("xyz"), true);

  const ok = await store.delete("xyz");
  assert.equal(ok, true);
  assert.equal(await store.has("xyz"), false);
  // Deleting again returns false (no error).
  const ok2 = await store.delete("xyz");
  assert.equal(ok2, false);
});

test("DiskLessonStore: rejects path-traversal-style ids", async () => {
  const rootDir = await makeTmpDir("traversal");
  const store = new DiskLessonStore({ rootDir });
  await assert.rejects(() => store.save("../escape", sampleLesson()), /invalid lesson id/);
  await assert.rejects(() => store.load("../escape"), /invalid lesson id/);
  await assert.rejects(() => store.save("with/slash", sampleLesson()), /invalid lesson id/);
  await assert.rejects(() => store.save("with\\slash", sampleLesson()), /invalid lesson id/);
  await assert.rejects(() => store.save("", sampleLesson()), /invalid lesson id/);
});

test("createLessonStore: returns a DiskLessonStore by default", async () => {
  const rootDir = await makeTmpDir("factory");
  const store = createLessonStore({ kind: "disk", rootDir });
  assert.ok(store instanceof DiskLessonStore);
  assert.ok(store instanceof LessonStore);
});

test("createLessonStore: passes through a custom impl", async () => {
  class StubStore extends LessonStore {
    async save() { return { stub: true }; }
    async load() { return { stub: true }; }
    async list() { return []; }
    async delete() { return false; }
    async has() { return false; }
  }
  const stub = new StubStore();
  const store = createLessonStore({ impl: stub });
  assert.equal(store, stub);
});

test("createLessonStore: throws on an unknown kind", () => {
  assert.throws(() => createLessonStore({ kind: "redis" }), /unknown LESSON_STORE kind/);
});

test("DiskLessonStore: list skips non-directory entries and invalid manifest dirs", async () => {
  const rootDir = await makeTmpDir("mixed");
  // A valid lesson.
  const store = new DiskLessonStore({ rootDir });
  await store.save("valid1", sampleLesson());
  // A directory with an unparseable manifest.
  await fs.mkdir(path.join(rootDir, "broken"), { recursive: true });
  await fs.writeFile(path.join(rootDir, "broken", "manifest.json"), "not-json", "utf-8");
  // A directory with no manifest at all.
  await fs.mkdir(path.join(rootDir, "empty"), { recursive: true });
  // A loose file at the root (should be skipped).
  await fs.writeFile(path.join(rootDir, "stray.txt"), "noise", "utf-8");

  const items = await store.list();
  assert.equal(items.length, 1);
  assert.equal(items[0].id, "valid1");
});
