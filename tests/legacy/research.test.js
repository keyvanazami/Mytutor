// Tests for the dynamic lesson builder. We do NOT hit the live network in
// CI — Wikipedia, arXiv, and Gemini are all mocked. The point is to verify
// the parsing helpers, the synthesize-then-retry control flow, and the
// in-memory cache eviction policy.
//
// Importing `backend/lesson.js` and `backend/research.js` directly (NOT
// `backend/server.js`) ensures express + ws are not loaded by the test
// runner — keeps the test surface small and fast.

import { test } from "node:test";
import assert from "node:assert/strict";

import {
  buildSourcesBlock,
  buildLessonPrompt,
  extractJsonObject,
  extractParagraphs,
  normalizeSources,
  synthesizeLesson,
  normalizeLevel,
  LESSON_LEVELS,
  DEFAULT_LESSON_LEVEL,
} from "../../legacy/backend/lesson.js";
import {
  parseOpenSearchTitles,
  parseWikipediaSummary,
  parseArxivAtom,
  parseOpenAlex,
  reconstructAbstract,
  normalizeSourceIds,
  gatherSources,
  SOURCE_IDS,
  DEFAULT_SOURCES,
} from "../../legacy/backend/research.js";
import {
  visualUrlForLessonIndex,
} from "../../frontend/visual-url.js";

// ---------- research.js parsing helpers ----------

test("parseOpenSearchTitles extracts the title array", () => {
  const json = [
    "photosynthesis",
    ["Photosynthesis", "Photosynthesis (algae)"],
    ["", ""],
    ["https://en.wikipedia.org/wiki/Photosynthesis", "https://..."],
  ];
  assert.deepEqual(parseOpenSearchTitles(json), [
    "Photosynthesis",
    "Photosynthesis (algae)",
  ]);
});

test("parseOpenSearchTitles tolerates wrong shape", () => {
  assert.deepEqual(parseOpenSearchTitles({}), []);
  assert.deepEqual(parseOpenSearchTitles(null), []);
  assert.deepEqual(parseOpenSearchTitles(["q", null, [], []]), []);
});

test("parseWikipediaSummary normalizes title/extract/url", () => {
  const summary = parseWikipediaSummary({
    title: "Photosynthesis",
    extract: "Photosynthesis is a biological process...",
    content_urls: {
      desktop: { page: "https://en.wikipedia.org/wiki/Photosynthesis" },
    },
  });
  assert.equal(summary.title, "Photosynthesis");
  assert.match(summary.extract, /biological process/);
  assert.equal(summary.url, "https://en.wikipedia.org/wiki/Photosynthesis");
});

test("parseWikipediaSummary returns null when extract is missing", () => {
  assert.equal(parseWikipediaSummary({ title: "X" }), null);
  assert.equal(parseWikipediaSummary(null), null);
});

test("parseArxivAtom pulls title/summary/url/authors out of Atom XML", () => {
  const xml = `<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/1706.03762v5</id>
    <title>Attention Is All You Need</title>
    <summary>The dominant sequence transduction models are based on...</summary>
    <link href="http://arxiv.org/abs/1706.03762v5" rel="alternate" type="text/html"/>
    <author><name>Ashish Vaswani</name></author>
    <author><name>Noam Shazeer</name></author>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2104.00001v1</id>
    <title>Some Other Paper</title>
    <summary>A short abstract about something.</summary>
    <link href="http://arxiv.org/abs/2104.00001v1" rel="alternate" type="text/html"/>
    <author><name>Anonymous</name></author>
  </entry>
</feed>`;
  const entries = parseArxivAtom(xml);
  assert.equal(entries.length, 2);
  assert.equal(entries[0].title, "Attention Is All You Need");
  assert.match(entries[0].summary, /sequence transduction/);
  assert.equal(entries[0].url, "http://arxiv.org/abs/1706.03762v5");
  assert.deepEqual(entries[0].authors, ["Ashish Vaswani", "Noam Shazeer"]);
  assert.equal(entries[1].authors[0], "Anonymous");
});

test("parseArxivAtom returns [] for empty/garbage input", () => {
  assert.deepEqual(parseArxivAtom(""), []);
  assert.deepEqual(parseArxivAtom("<feed></feed>"), []);
  assert.deepEqual(parseArxivAtom(null), []);
});

// ---------- source registry ----------

test("SOURCE_IDS contains the three known providers; default = all", () => {
  assert.deepEqual([...SOURCE_IDS], ["wikipedia", "arxiv", "openalex"]);
  assert.deepEqual([...DEFAULT_SOURCES], ["wikipedia", "arxiv", "openalex"]);
});

test("normalizeSourceIds passes through valid ids and lowercases / trims", () => {
  assert.deepEqual(normalizeSourceIds(["wikipedia", "arxiv"]), [
    "wikipedia",
    "arxiv",
  ]);
  assert.deepEqual(normalizeSourceIds([" Wikipedia ", "ARXIV"]), [
    "wikipedia",
    "arxiv",
  ]);
});

test("normalizeSourceIds dedupes and drops unknown values", () => {
  assert.deepEqual(
    normalizeSourceIds(["wikipedia", "wikipedia", "britannica", "openalex"]),
    ["wikipedia", "openalex"],
  );
});

test("normalizeSourceIds falls back to default on missing / empty / non-array input", () => {
  assert.deepEqual(normalizeSourceIds(undefined), [...DEFAULT_SOURCES]);
  assert.deepEqual(normalizeSourceIds(null), [...DEFAULT_SOURCES]);
  assert.deepEqual(normalizeSourceIds("wikipedia"), [...DEFAULT_SOURCES]);
  assert.deepEqual(normalizeSourceIds([]), [...DEFAULT_SOURCES]);
  // All-junk input also falls back, so the user always gets *some* grounding.
  assert.deepEqual(normalizeSourceIds(["britannica", 42]), [...DEFAULT_SOURCES]);
});

test("gatherSources only calls the requested providers, returns full key set", async () => {
  const calls = [];
  const providers = {
    wikipedia: async (q) => {
      calls.push(["wikipedia", q]);
      return [{ title: "W1", extract: "x", url: "u" }];
    },
    arxiv: async (q) => {
      calls.push(["arxiv", q]);
      return [{ title: "A1", summary: "y", url: "u", authors: [] }];
    },
    openalex: async (q) => {
      calls.push(["openalex", q]);
      return [{ title: "O1", summary: "z", url: "u", authors: [] }];
    },
  };
  const out = await gatherSources("topic", { sources: ["wikipedia"], providers });
  assert.deepEqual(calls, [["wikipedia", "topic"]]);
  // All keys present so downstream code doesn't need to special-case absence.
  assert.equal(out.wikipedia.length, 1);
  assert.equal(out.arxiv.length, 0);
  assert.equal(out.openalex.length, 0);
});

test("gatherSources tolerates one provider throwing without losing the others", async () => {
  const providers = {
    wikipedia: async () => [{ title: "W1", extract: "x", url: "u" }],
    arxiv: async () => {
      throw new Error("arxiv exploded");
    },
    openalex: async () => [{ title: "O1", summary: "z", url: "u", authors: [] }],
  };
  const out = await gatherSources("topic", {
    sources: ["wikipedia", "arxiv", "openalex"],
    providers,
  });
  assert.equal(out.wikipedia.length, 1);
  assert.equal(out.arxiv.length, 0); // failed leg degrades to []
  assert.equal(out.openalex.length, 1);
});

// ---------- OpenAlex parsing ----------

test("reconstructAbstract rebuilds plain text from inverted index", () => {
  // "the quick brown fox" stored as inverted index.
  const inv = { the: [0], quick: [1], brown: [2], fox: [3] };
  assert.equal(reconstructAbstract(inv), "the quick brown fox");
});

test("reconstructAbstract handles repeated words and out-of-order positions", () => {
  // "to be or not to be" — "to" and "be" appear twice.
  const inv = { to: [0, 4], be: [1, 5], or: [2], not: [3] };
  assert.equal(reconstructAbstract(inv), "to be or not to be");
});

test("reconstructAbstract returns empty string for missing / malformed input", () => {
  assert.equal(reconstructAbstract(null), "");
  assert.equal(reconstructAbstract(undefined), "");
  assert.equal(reconstructAbstract("not an object"), "");
  assert.equal(reconstructAbstract({}), "");
});

test("parseOpenAlex pulls title, authors, abstract, and prefers DOI for url", () => {
  const json = {
    results: [
      {
        id: "https://openalex.org/W123",
        doi: "https://doi.org/10.1234/foo",
        display_name: "A Paper About Things",
        abstract_inverted_index: { hello: [0], world: [1] },
        authorships: [
          { author: { display_name: "Alice" } },
          { author: { display_name: "Bob" } },
        ],
      },
    ],
  };
  const out = parseOpenAlex(json);
  assert.equal(out.length, 1);
  assert.equal(out[0].title, "A Paper About Things");
  assert.equal(out[0].summary, "hello world");
  assert.equal(out[0].url, "https://doi.org/10.1234/foo");
  assert.deepEqual(out[0].authors, ["Alice", "Bob"]);
});

test("parseOpenAlex falls back to OpenAlex id when there is no DOI", () => {
  const json = {
    results: [
      {
        id: "https://openalex.org/W42",
        display_name: "No DOI Paper",
        abstract_inverted_index: null,
      },
    ],
  };
  const out = parseOpenAlex(json);
  assert.equal(out[0].url, "https://openalex.org/W42");
  assert.equal(out[0].summary, "");
  assert.deepEqual(out[0].authors, []);
});

test("parseOpenAlex skips entries that have no title", () => {
  const json = {
    results: [
      { id: "x", display_name: "" },
      { id: "y", display_name: "Real Title" },
    ],
  };
  const out = parseOpenAlex(json);
  assert.equal(out.length, 1);
  assert.equal(out[0].title, "Real Title");
});

test("parseOpenAlex returns [] on missing or malformed payloads", () => {
  assert.deepEqual(parseOpenAlex(null), []);
  assert.deepEqual(parseOpenAlex({}), []);
  assert.deepEqual(parseOpenAlex({ results: "not an array" }), []);
});

// ---------- lesson.js prompt building ----------

test("buildSourcesBlock formats wiki + arxiv blocks with truncation", () => {
  const longExtract = "x".repeat(2000);
  const block = buildSourcesBlock({
    wikipedia: [{ title: "Photosynthesis", extract: longExtract, url: "u" }],
    arxiv: [
      {
        title: "T",
        summary: "y".repeat(2000),
        url: "u",
        authors: ["A"],
      },
    ],
  });
  assert.match(block, /WIKIPEDIA EXTRACTS:/);
  assert.match(block, /ARXIV ABSTRACTS:/);
  // Both extracts must have been truncated.
  const wikiLine = block.split("\n").find((l) => l.startsWith("[W1]"));
  const arxivLine = block.split("\n").find((l) => l.startsWith("[A1]"));
  assert.ok(wikiLine.length < 1000, "wiki extract should be truncated");
  assert.ok(arxivLine.length < 1000, "arxiv summary should be truncated");
});

test("buildSourcesBlock renders an OPENALEX block when openalex results are present", () => {
  const block = buildSourcesBlock({
    wikipedia: [],
    arxiv: [],
    openalex: [
      { title: "X", summary: "abstract here", url: "u", authors: ["Alice"] },
    ],
  });
  assert.match(block, /OPENALEX \(peer-reviewed\) ABSTRACTS:/);
  assert.match(block, /\[O1\] X \(Alice\) — abstract here/);
});

test("buildSourcesBlock renders blocks only for sources that have results", () => {
  const block = buildSourcesBlock({
    wikipedia: [{ title: "W", extract: "e", url: "u" }],
    arxiv: [],
    openalex: [],
  });
  assert.match(block, /WIKIPEDIA EXTRACTS:/);
  assert.ok(!/ARXIV/.test(block));
  assert.ok(!/OPENALEX/.test(block));
});

test("buildSourcesBlock falls back to a 'no sources' note when all are empty", () => {
  const block = buildSourcesBlock({ wikipedia: [], arxiv: [], openalex: [] });
  assert.match(block, /no external sources available/);
});

test("buildLessonPrompt asks for exactly 5 paragraphs in JSON shape", () => {
  const prompt = buildLessonPrompt("photosynthesis", { wikipedia: [], arxiv: [] });
  assert.match(prompt, /exactly 5 paragraphs/);
  assert.match(prompt, /\{"paragraphs":/);
});

test("buildLessonPrompt strict mode prepends 'JSON only' instruction", () => {
  const strict = buildLessonPrompt("topic", { wikipedia: [], arxiv: [] }, { strict: true });
  assert.match(strict, /Output ONLY a single JSON object/);
});

// ---------- level parameter ----------

test("LESSON_LEVELS exposes the three known levels and default is enthusiast", () => {
  assert.deepEqual([...LESSON_LEVELS], ["beginner", "enthusiast", "advanced"]);
  assert.equal(DEFAULT_LESSON_LEVEL, "enthusiast");
});

test("normalizeLevel passes through the three valid levels (case-insensitive)", () => {
  assert.equal(normalizeLevel("beginner"), "beginner");
  assert.equal(normalizeLevel("ENTHUSIAST"), "enthusiast");
  assert.equal(normalizeLevel(" Advanced "), "advanced");
});

test("normalizeLevel falls back to default on missing / unknown / non-string input", () => {
  assert.equal(normalizeLevel(undefined), "enthusiast");
  assert.equal(normalizeLevel(null), "enthusiast");
  assert.equal(normalizeLevel(""), "enthusiast");
  assert.equal(normalizeLevel("expert"), "enthusiast");
  assert.equal(normalizeLevel(42), "enthusiast");
});

test("buildLessonPrompt injects level-specific audience guidance", () => {
  const beginner = buildLessonPrompt("x", { wikipedia: [], arxiv: [] }, { level: "beginner" });
  const enthusiast = buildLessonPrompt("x", { wikipedia: [], arxiv: [] }, { level: "enthusiast" });
  const advanced = buildLessonPrompt("x", { wikipedia: [], arxiv: [] }, { level: "advanced" });
  assert.match(beginner, /Audience: BEGINNER/);
  assert.match(enthusiast, /Audience: ENTHUSIAST/);
  assert.match(advanced, /Audience: ADVANCED/);
  // Level guidance should not bleed across levels.
  assert.ok(!beginner.includes("Audience: ADVANCED"));
  assert.ok(!advanced.includes("Audience: BEGINNER"));
});

test("buildLessonPrompt defaults to enthusiast guidance when no level is passed", () => {
  const def = buildLessonPrompt("x", { wikipedia: [], arxiv: [] });
  assert.match(def, /Audience: ENTHUSIAST/);
});

test("buildLessonPrompt normalizes a junk level to the default", () => {
  const p = buildLessonPrompt("x", { wikipedia: [], arxiv: [] }, { level: "guru" });
  assert.match(p, /Audience: ENTHUSIAST/);
});

// ---------- lesson.js parsing ----------

test("extractJsonObject pulls a JSON blob out of fenced markdown", () => {
  const raw = '```json\n{"paragraphs":["a","b","c","d","e"]}\n```';
  const obj = extractJsonObject(raw);
  assert.deepEqual(obj.paragraphs, ["a", "b", "c", "d", "e"]);
});

test("extractJsonObject pulls a JSON blob out of stray prose", () => {
  const raw = `Sure, here is the lesson:\n{"paragraphs":["1","2","3","4","5"]}\nHope that helps!`;
  const obj = extractJsonObject(raw);
  assert.equal(obj.paragraphs.length, 5);
});

test("extractJsonObject returns null on garbage", () => {
  assert.equal(extractJsonObject("no json here"), null);
  assert.equal(extractJsonObject(""), null);
  assert.equal(extractJsonObject(null), null);
});

test("extractParagraphs accepts legacy bare-string shape and wraps to {text, bullets:[]}", () => {
  assert.deepEqual(extractParagraphs({ paragraphs: ["a", "b", "c", "d", "e"] }), [
    { text: "a", bullets: [] },
    { text: "b", bullets: [] },
    { text: "c", bullets: [] },
    { text: "d", bullets: [] },
    { text: "e", bullets: [] },
  ]);
  assert.equal(extractParagraphs({ paragraphs: ["a", "b", "c", "d"] }), null);
  assert.equal(extractParagraphs({ paragraphs: ["a", "b", "c", "d", "e", "f"] }), null);
  assert.equal(extractParagraphs(null), null);
  // Bare array form (some models drop the wrapper).
  assert.deepEqual(extractParagraphs(["a", "b", "c", "d", "e"]), [
    { text: "a", bullets: [] },
    { text: "b", bullets: [] },
    { text: "c", bullets: [] },
    { text: "d", bullets: [] },
    { text: "e", bullets: [] },
  ]);
});

test("extractParagraphs accepts new {text, bullets} shape", () => {
  const out = extractParagraphs({
    paragraphs: [
      { text: "P1", bullets: ["b1a", "b1b"] },
      { text: "P2", bullets: ["b2a"] },
      { text: "P3", bullets: [] },
      { text: "P4", bullets: ["b4a", "b4b", "b4c"] },
      { text: "P5", bullets: ["b5"] },
    ],
  });
  assert.deepEqual(out, [
    { text: "P1", bullets: ["b1a", "b1b"] },
    { text: "P2", bullets: ["b2a"] },
    { text: "P3", bullets: [] },
    { text: "P4", bullets: ["b4a", "b4b", "b4c"] },
    { text: "P5", bullets: ["b5"] },
  ]);
});

test("extractParagraphs filters non-string bullets and trims", () => {
  const out = extractParagraphs({
    paragraphs: [
      { text: "P1", bullets: ["  b1a  ", null, undefined, "b1b"] },
      { text: "P2", bullets: ["b2"] },
      { text: "P3", bullets: ["b3"] },
      { text: "P4", bullets: ["b4"] },
      { text: "P5", bullets: ["b5"] },
    ],
  });
  assert.deepEqual(out[0].bullets, ["b1a", "b1b"]);
});

test("extractParagraphs rejects entries missing text", () => {
  assert.equal(
    extractParagraphs({
      paragraphs: [
        { text: "P1", bullets: [] },
        { bullets: ["no text"] },
        { text: "P3", bullets: [] },
        { text: "P4", bullets: [] },
        { text: "P5", bullets: [] },
      ],
    }),
    null,
  );
});

// ---------- synthesizeLesson control flow ----------

function makeMockGenai(responses) {
  let i = 0;
  return {
    models: {
      generateContent: async () => {
        const r = responses[i++];
        if (r === undefined) {
          throw new Error("mock genai: ran out of responses");
        }
        if (r instanceof Error) throw r;
        return { text: r };
      },
    },
  };
}

// Mock that records every prompt sent to generateContent so a test can
// assert what the synthesizer asked the model. Returns canned text in turn.
function makeCapturingGenai(responses) {
  const calls = [];
  let i = 0;
  return {
    calls,
    genai: {
      models: {
        generateContent: async ({ contents }) => {
          calls.push(contents);
          const r = responses[i++];
          if (r === undefined) throw new Error("mock genai: ran out of responses");
          if (r instanceof Error) throw r;
          return { text: r };
        },
      },
    },
  };
}

test("synthesizeLesson parses 5 paragraphs from a clean first response", async () => {
  const genai = makeMockGenai([
    JSON.stringify({
      paragraphs: ["P1", "P2", "P3", "P4", "P5"],
    }),
  ]);
  const lesson = await synthesizeLesson(genai, "photosynthesis", {
    wikipedia: [
      { title: "Photosynthesis", extract: "intro", url: "https://wiki" },
    ],
    arxiv: [],
  });
  assert.equal(lesson.topic, "photosynthesis");
  // Paragraphs are normalized to {text, bullets} objects (legacy bare-string
  // shape from the model is wrapped on the way out).
  assert.deepEqual(lesson.paragraphs, [
    { text: "P1", bullets: [] },
    { text: "P2", bullets: [] },
    { text: "P3", bullets: [] },
    { text: "P4", bullets: [] },
    { text: "P5", bullets: [] },
  ]);
  // Sources are normalized title/url, the original Wikipedia entry kept.
  assert.equal(lesson.sources.wikipedia[0].title, "Photosynthesis");
  assert.equal(lesson.sources.wikipedia[0].url, "https://wiki");
});

test("synthesizeLesson retries once on bad first response, then succeeds", async () => {
  const genai = makeMockGenai([
    "totally not JSON, sorry I forgot",
    JSON.stringify({ paragraphs: ["a", "b", "c", "d", "e"] }),
  ]);
  const lesson = await synthesizeLesson(genai, "topic", { wikipedia: [], arxiv: [] });
  assert.equal(lesson.paragraphs.length, 5);
});

test("synthesizeLesson throws after both attempts fail to produce 5 paragraphs", async () => {
  const genai = makeMockGenai([
    "garbage",
    JSON.stringify({ paragraphs: ["only", "three", "here"] }),
  ]);
  await assert.rejects(
    () => synthesizeLesson(genai, "topic", { wikipedia: [], arxiv: [] }),
    /did not return 5 paragraphs/,
  );
});

test("synthesizeLesson throws if topic is empty", async () => {
  const genai = makeMockGenai([]);
  await assert.rejects(
    () => synthesizeLesson(genai, "  ", { wikipedia: [], arxiv: [] }),
    /non-empty/,
  );
});

test("synthesizeLesson handles markdown-fenced JSON output (Gemini's common quirk)", async () => {
  const genai = makeMockGenai([
    '```json\n{"paragraphs": ["p1", "p2", "p3", "p4", "p5"]}\n```',
  ]);
  const lesson = await synthesizeLesson(genai, "topic", { wikipedia: [], arxiv: [] });
  assert.deepEqual(lesson.paragraphs[0], { text: "p1", bullets: [] });
});

test("synthesizeLesson threads `level` into the prompt and returned lesson", async () => {
  const { genai, calls } = makeCapturingGenai([
    JSON.stringify({ paragraphs: ["a", "b", "c", "d", "e"] }),
  ]);
  const lesson = await synthesizeLesson(
    genai,
    "topic",
    { wikipedia: [], arxiv: [] },
    { level: "advanced" },
  );
  assert.equal(lesson.level, "advanced");
  assert.equal(calls.length, 1);
  assert.match(calls[0], /Audience: ADVANCED/);
});

test("synthesizeLesson defaults level to enthusiast and tags the result", async () => {
  const { genai, calls } = makeCapturingGenai([
    JSON.stringify({ paragraphs: ["a", "b", "c", "d", "e"] }),
  ]);
  const lesson = await synthesizeLesson(genai, "topic", { wikipedia: [], arxiv: [] });
  assert.equal(lesson.level, "enthusiast");
  assert.match(calls[0], /Audience: ENTHUSIAST/);
});

test("synthesizeLesson normalizes junk level values silently to the default", async () => {
  const { genai, calls } = makeCapturingGenai([
    JSON.stringify({ paragraphs: ["a", "b", "c", "d", "e"] }),
  ]);
  const lesson = await synthesizeLesson(
    genai,
    "topic",
    { wikipedia: [], arxiv: [] },
    { level: "wizard" },
  );
  assert.equal(lesson.level, "enthusiast");
  assert.match(calls[0], /Audience: ENTHUSIAST/);
});

// ---------- normalizeSources contract ----------

test("normalizeSources strips extracts, keeps title+url+authors", () => {
  const out = normalizeSources({
    wikipedia: [{ title: "T", extract: "long body", url: "u" }],
    arxiv: [
      {
        title: "P",
        summary: "abs",
        url: "u2",
        authors: ["A", "B"],
      },
    ],
    openalex: [
      {
        title: "Q",
        summary: "abs2",
        url: "u3",
        authors: ["C"],
      },
    ],
  });
  assert.deepEqual(out.wikipedia, [{ title: "T", url: "u" }]);
  assert.deepEqual(out.arxiv, [{ title: "P", url: "u2", authors: ["A", "B"] }]);
  assert.deepEqual(out.openalex, [{ title: "Q", url: "u3", authors: ["C"] }]);
});

test("normalizeSources defaults missing source keys to []", () => {
  const out = normalizeSources({});
  assert.deepEqual(out.wikipedia, []);
  assert.deepEqual(out.arxiv, []);
  assert.deepEqual(out.openalex, []);
});

// ---------- in-memory cache key behavior ----------
//
// The server keeps a `Map<lessonId, { ... visuals: Map<idx, jsCode> ... }>`
// with an LRU-like eviction (oldest first when size > MAX). We test the
// behavior in isolation here with a tiny re-implementation matching the
// shape; importing server.js would boot express which we don't want from a
// unit test.

test("lesson cache evicts oldest entries when capped", () => {
  const cap = 3;
  const cache = new Map();
  const evict = () => {
    while (cache.size > cap) {
      const oldest = cache.keys().next().value;
      if (oldest === undefined) break;
      cache.delete(oldest);
    }
  };
  cache.set("a", { topic: "A" });
  cache.set("b", { topic: "B" });
  cache.set("c", { topic: "C" });
  evict();
  assert.equal(cache.size, 3);
  cache.set("d", { topic: "D" });
  evict();
  assert.equal(cache.size, 3);
  assert.equal(cache.has("a"), false, "oldest should have been evicted");
  assert.deepEqual([...cache.keys()], ["b", "c", "d"]);
});

test("cache stores per-paragraph visuals keyed by integer index", () => {
  const lesson = {
    topic: "x",
    paragraphs: ["a", "b", "c", "d", "e"],
    visuals: new Map(),
  };
  for (let i = 0; i < 5; i++) lesson.visuals.set(i, `// visual ${i}`);
  assert.equal(lesson.visuals.get(0), "// visual 0");
  assert.equal(lesson.visuals.get(4), "// visual 4");
  assert.equal(lesson.visuals.has(5), false);
});

// ---------- visualUrlForLessonIndex contract ----------

test("visualUrlForLessonIndex namespaces under /lessons/<id>/visuals/", () => {
  assert.equal(
    visualUrlForLessonIndex("abc123", 0),
    "lessons/abc123/visuals/paragraph-00.js",
  );
  assert.equal(
    visualUrlForLessonIndex("abc123", 4),
    "lessons/abc123/visuals/paragraph-04.js",
  );
});

test("visualUrlForLessonIndex rejects bad inputs", () => {
  assert.throws(() => visualUrlForLessonIndex("", 0), TypeError);
  assert.throws(() => visualUrlForLessonIndex(null, 0), TypeError);
  assert.throws(() => visualUrlForLessonIndex("ok", -1), RangeError);
  assert.throws(() => visualUrlForLessonIndex("ok", "0"), RangeError);
});
