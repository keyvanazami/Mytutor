// backend/lesson-store.js
//
// Persistence abstraction for lessons. Decouples the "save this lesson"
// operation from the disk format so the storage backend can be swapped
// for something else (S3, a database, a remote cache) without touching
// the server routes.
//
// Why this lives here and not in `lessons.set(...)`:
//   - In-memory `lessons` Map = volatile runtime cache, LRU-bounded.
//   - LessonStore = durable persistence, owned by the user.
// The server copies cache → store on Save, and store → cache on Load.
// The visual route reads from the in-memory cache only — Load warms the
// cache so subsequent /lessons/:id/visuals/... requests stay O(1).
//
// To plug in a different backend, implement the LessonStore interface
// and either pass an instance into createLessonStore({ kind: 'custom', impl })
// or extend the factory below.

import { promises as fs } from "node:fs";
import path from "node:path";

// ---------- The interface ----------
//
// All methods are async. `lesson` is the in-memory shape used by
// backend/server.js: { topic, paragraphs, sources, sourceIds, level,
//                      visuals: Map<idx, jsCode>,
//                      visualKinds: Map<idx, 'image'|'js'>,
//                      createdAt }.
// `manifest` is the persistent shape returned by save() and the entries
// in list() — same fields but with `visualKinds` as a plain object and
// the visual JS modules elided (they live in `visuals/paragraph-NN.js`
// inside the lesson's directory).
export class LessonStore {
  async save(_id, _lesson) {
    throw new Error("LessonStore.save not implemented");
  }
  async load(_id) {
    throw new Error("LessonStore.load not implemented");
  }
  async list() {
    throw new Error("LessonStore.list not implemented");
  }
  async delete(_id) {
    throw new Error("LessonStore.delete not implemented");
  }
  async has(_id) {
    throw new Error("LessonStore.has not implemented");
  }
}

// ---------- Disk-backed implementation ----------
//
// Layout (under rootDir):
//   <id>/manifest.json
//   <id>/visuals/paragraph-<N>.js
//
// manifest.json fields:
//   id, topic, paragraphs, sources, sourceIds, level,
//   visualKinds: { "0": "image"|"js", "1": ... },
//   createdAt, savedAt, paragraphCount
const VALID_ID = /^[A-Za-z0-9_-]{1,64}$/;

export class DiskLessonStore extends LessonStore {
  constructor({ rootDir }) {
    super();
    if (!rootDir) throw new Error("DiskLessonStore requires { rootDir }");
    this.rootDir = path.resolve(rootDir);
  }

  // Guard against path traversal — any id with `..`, `/`, `\`, etc. is
  // rejected. lessonIds in this app are 12-char hex but we don't rely on
  // that; the regex is the only thing that decides what's safe.
  _lessonDir(id) {
    if (typeof id !== "string" || !VALID_ID.test(id)) {
      throw new Error(`invalid lesson id: ${JSON.stringify(id)}`);
    }
    return path.join(this.rootDir, id);
  }

  async save(id, lesson) {
    const dir = this._lessonDir(id);
    const visualsDir = path.join(dir, "visuals");
    await fs.mkdir(visualsDir, { recursive: true });

    const visualKinds = {};
    const entries = lesson.visuals
      ? Array.from(lesson.visuals.entries())
      : [];
    await Promise.all(
      entries.map(async ([i, code]) => {
        const idx = Number(i);
        if (!Number.isInteger(idx) || idx < 0) return;
        visualKinds[String(idx)] =
          lesson.visualKinds?.get?.(idx) ??
          lesson.visualKinds?.[idx] ??
          "js";
        await fs.writeFile(
          path.join(visualsDir, `paragraph-${idx}.js`),
          String(code ?? ""),
          "utf-8",
        );
      }),
    );

    const paragraphs = Array.isArray(lesson.paragraphs)
      ? lesson.paragraphs
      : [];
    const manifest = {
      id,
      topic: lesson.topic ?? null,
      paragraphs,
      sources: lesson.sources ?? null,
      sourceIds: lesson.sourceIds ?? null,
      level: lesson.level ?? null,
      visualKinds,
      quiz: Array.isArray(lesson.quiz) ? lesson.quiz : null,
      createdAt: lesson.createdAt ?? Date.now(),
      savedAt: Date.now(),
      paragraphCount: paragraphs.length,
    };
    await fs.writeFile(
      path.join(dir, "manifest.json"),
      JSON.stringify(manifest, null, 2),
      "utf-8",
    );
    return manifest;
  }

  async load(id) {
    const dir = this._lessonDir(id);
    let raw;
    try {
      raw = await fs.readFile(path.join(dir, "manifest.json"), "utf-8");
    } catch (err) {
      if (err && err.code === "ENOENT") return null;
      throw err;
    }
    const manifest = JSON.parse(raw);

    const visuals = new Map();
    const visualKinds = new Map();
    for (const k of Object.keys(manifest.visualKinds || {})) {
      const idx = Number.parseInt(k, 10);
      if (!Number.isInteger(idx) || idx < 0) continue;
      const code = await fs.readFile(
        path.join(dir, "visuals", `paragraph-${idx}.js`),
        "utf-8",
      );
      visuals.set(idx, code);
      visualKinds.set(idx, manifest.visualKinds[k]);
    }
    return {
      id,
      topic: manifest.topic,
      paragraphs: manifest.paragraphs,
      sources: manifest.sources,
      sourceIds: manifest.sourceIds,
      level: manifest.level,
      visuals,
      visualKinds,
      quiz: Array.isArray(manifest.quiz) ? manifest.quiz : null,
      createdAt: manifest.createdAt,
      savedAt: manifest.savedAt,
    };
  }

  async has(id) {
    try {
      await fs.access(path.join(this._lessonDir(id), "manifest.json"));
      return true;
    } catch {
      return false;
    }
  }

  async list() {
    let entries;
    try {
      entries = await fs.readdir(this.rootDir, { withFileTypes: true });
    } catch (err) {
      if (err && err.code === "ENOENT") return [];
      throw err;
    }
    const out = [];
    for (const ent of entries) {
      if (!ent.isDirectory()) continue;
      if (!VALID_ID.test(ent.name)) continue;
      try {
        const raw = await fs.readFile(
          path.join(this.rootDir, ent.name, "manifest.json"),
          "utf-8",
        );
        const m = JSON.parse(raw);
        out.push({
          id: m.id ?? ent.name,
          topic: m.topic ?? null,
          level: m.level ?? null,
          sourceIds: m.sourceIds ?? null,
          paragraphCount:
            m.paragraphCount ??
            (Array.isArray(m.paragraphs) ? m.paragraphs.length : 0),
          createdAt: m.createdAt ?? null,
          savedAt: m.savedAt ?? null,
        });
      } catch {
        // Skip directories without a readable manifest — they're either
        // partial writes or unrelated garbage.
      }
    }
    out.sort((a, b) => (b.savedAt ?? 0) - (a.savedAt ?? 0));
    return out;
  }

  async delete(id) {
    const dir = this._lessonDir(id);
    try {
      await fs.access(path.join(dir, "manifest.json"));
    } catch {
      return false;
    }
    await fs.rm(dir, { recursive: true, force: true });
    return true;
  }
}

// ---------- Factory ----------
//
// Configurable via env:
//   LESSON_STORE       = 'disk' (default) | <any registered kind>
//   LESSON_STORE_DIR   = where DiskLessonStore writes (default ./saved-lessons)
//
// Programmatic override:
//   createLessonStore({ kind: 'disk', rootDir: '/tmp/abc' })
//   createLessonStore({ impl: myCustomStoreInstance })
export function createLessonStore(opts = {}) {
  if (opts.impl instanceof LessonStore) return opts.impl;
  const kind = opts.kind || process.env.LESSON_STORE || "disk";
  if (kind === "disk") {
    const rootDir =
      opts.rootDir ||
      process.env.LESSON_STORE_DIR ||
      path.resolve(process.cwd(), "saved-lessons");
    return new DiskLessonStore({ rootDir });
  }
  throw new Error(`unknown LESSON_STORE kind: ${kind}`);
}
