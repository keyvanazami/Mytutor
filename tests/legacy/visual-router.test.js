// Tests for the visual router and the Wikimedia Commons image search
// wrapper. No network calls — Wikimedia and Gemini are both mocked. The
// point is to verify the routing logic (image vs JS), the MediaWiki
// response parser, and the JS-module wrapping for image results.

import { test } from "node:test";
import assert from "node:assert/strict";

import {
  parseWikimediaResponse,
  searchWikimediaImages,
  cleanTitle,
} from "../../legacy/backend/image-search.js";
import {
  routeVisual,
  buildRouterPrompt,
  extractToolCall,
  extractResponseText,
  imageToJsModule,
  SEARCH_WIKIMEDIA_DECL,
} from "../../legacy/backend/visual-router.js";

// ---------- parseWikimediaResponse ----------

const WIKIMEDIA_FIXTURE = {
  query: {
    pages: {
      "12345": {
        pageid: 12345,
        ns: 6,
        title: "File:Tardigrade_close_up.jpg",
        index: 1,
        imageinfo: [
          {
            url: "https://upload.wikimedia.org/wikipedia/commons/full/tardigrade.jpg",
            descriptionurl: "https://commons.wikimedia.org/wiki/File:Tardigrade_close_up.jpg",
            thumburl: "https://upload.wikimedia.org/wikipedia/commons/thumb/480px-tardigrade.jpg",
            thumbwidth: 480,
            thumbheight: 320,
            width: 4000,
            height: 3000,
            mime: "image/jpeg",
            extmetadata: {
              LicenseShortName: { value: "CC BY-SA 4.0" },
              Artist: { value: "<a href='...'>Some Photographer</a>" },
            },
          },
        ],
      },
      "67890": {
        pageid: 67890,
        ns: 6,
        title: "File:Tardigrade_audio.ogg",
        index: 2,
        imageinfo: [
          {
            url: "https://upload.wikimedia.org/wikipedia/commons/full/tardigrade.ogg",
            descriptionurl: "https://commons.wikimedia.org/wiki/File:Tardigrade_audio.ogg",
            mime: "audio/ogg",
          },
        ],
      },
    },
  },
};

test("parseWikimediaResponse extracts title, urls, dimensions, license", () => {
  const out = parseWikimediaResponse(WIKIMEDIA_FIXTURE);
  // Audio file (mime audio/ogg) should be filtered out.
  assert.equal(out.length, 1);
  assert.equal(out[0].title, "Tardigrade close up");
  // url prefers the thumbnail (better fit for the 480px visual slot).
  assert.equal(
    out[0].url,
    "https://upload.wikimedia.org/wikipedia/commons/thumb/480px-tardigrade.jpg",
  );
  assert.equal(
    out[0].contextUrl,
    "https://commons.wikimedia.org/wiki/File:Tardigrade_close_up.jpg",
  );
  assert.equal(out[0].width, 480);
  assert.equal(out[0].height, 320);
  assert.equal(out[0].mime, "image/jpeg");
  assert.equal(out[0].license, "CC BY-SA 4.0");
});

test("parseWikimediaResponse falls back to full-size url when thumb is missing", () => {
  const json = {
    query: {
      pages: {
        "1": {
          title: "File:Big.png",
          imageinfo: [
            {
              url: "https://upload.wikimedia.org/full.png",
              descriptionurl: "https://commons.wikimedia.org/wiki/File:Big.png",
              width: 200,
              height: 100,
              mime: "image/png",
            },
          ],
        },
      },
    },
  };
  const out = parseWikimediaResponse(json);
  assert.equal(out[0].url, "https://upload.wikimedia.org/full.png");
  assert.equal(out[0].width, 200);
  assert.equal(out[0].height, 100);
});

test("parseWikimediaResponse sorts by Wikimedia's `index` (search-rank order)", () => {
  const json = {
    query: {
      pages: {
        "9": {
          title: "File:Second.jpg",
          index: 2,
          imageinfo: [{ url: "u2", mime: "image/jpeg" }],
        },
        "8": {
          title: "File:First.jpg",
          index: 1,
          imageinfo: [{ url: "u1", mime: "image/jpeg" }],
        },
      },
    },
  };
  const out = parseWikimediaResponse(json);
  assert.equal(out.length, 2);
  assert.equal(out[0].title, "First");
  assert.equal(out[1].title, "Second");
});

test("parseWikimediaResponse skips pages without imageinfo or with non-image mime", () => {
  const json = {
    query: {
      pages: {
        "1": { title: "File:Empty.jpg" }, // no imageinfo
        "2": {
          title: "File:Audio.ogg",
          imageinfo: [{ url: "u", mime: "audio/ogg" }],
        },
        "3": {
          title: "File:Doc.pdf",
          imageinfo: [{ url: "u", mime: "application/pdf" }],
        },
        "4": {
          title: "File:Real.jpg",
          imageinfo: [{ url: "u", mime: "image/jpeg" }],
        },
      },
    },
  };
  const out = parseWikimediaResponse(json);
  assert.equal(out.length, 1);
  assert.equal(out[0].title, "Real");
});

test("parseWikimediaResponse returns [] on missing / malformed payloads", () => {
  assert.deepEqual(parseWikimediaResponse(null), []);
  assert.deepEqual(parseWikimediaResponse({}), []);
  assert.deepEqual(parseWikimediaResponse({ query: {} }), []);
  assert.deepEqual(parseWikimediaResponse({ query: { pages: "not an object" } }), []);
});

// ---------- cleanTitle ----------

test("cleanTitle strips File: prefix and image extension, restores spaces", () => {
  assert.equal(cleanTitle("File:Apollo_11_lunar_module.jpg"), "Apollo 11 lunar module");
  assert.equal(cleanTitle("File:Eclipse.PNG"), "Eclipse");
  assert.equal(cleanTitle("File:diagram.svg"), "diagram");
  // Already-clean title (no prefix, no extension) passes through.
  assert.equal(cleanTitle("Plain Title"), "Plain Title");
});

test("cleanTitle handles empty / non-string input", () => {
  assert.equal(cleanTitle(""), "");
  assert.equal(cleanTitle(null), "");
  assert.equal(cleanTitle(undefined), "");
});

// ---------- searchWikimediaImages safety net ----------

test("searchWikimediaImages returns [] for empty / non-string query without hitting the network", async () => {
  // No fetch mock here — if the function tries to network, the test would
  // either time out or hit Wikimedia for real. An empty string MUST short
  // circuit before any HTTP call.
  assert.deepEqual(await searchWikimediaImages(""), []);
  assert.deepEqual(await searchWikimediaImages("   "), []);
  assert.deepEqual(await searchWikimediaImages(null), []);
  assert.deepEqual(await searchWikimediaImages(undefined), []);
});

// ---------- router prompt + tool declaration ----------

test("SEARCH_WIKIMEDIA_DECL has the shape Gemini expects", () => {
  assert.equal(SEARCH_WIKIMEDIA_DECL.name, "searchWikimediaCommons");
  assert.ok(typeof SEARCH_WIKIMEDIA_DECL.description === "string");
  assert.ok(SEARCH_WIKIMEDIA_DECL.parameters);
  assert.ok(SEARCH_WIKIMEDIA_DECL.parameters.properties.query);
  assert.deepEqual(SEARCH_WIKIMEDIA_DECL.parameters.required, ["query"]);
});

test("buildRouterPrompt embeds the paragraph and names the tool", () => {
  const p = "The Apollo 11 mission landed humans on the Moon in July 1969.";
  const prompt = buildRouterPrompt(p);
  assert.match(prompt, /searchWikimediaCommons/);
  assert.match(prompt, /Paragraph: The Apollo 11/);
  // Mentions both branches so the model has clear guidance. The prompt
  // wraps lines, so collapse whitespace before matching the JS-branch hint.
  const flat = prompt.replace(/\s+/g, " ");
  assert.match(flat, /interactive vanilla-JS\+DOM\/SVG visualization/);
});

// ---------- extractToolCall / extractResponseText ----------

test("extractToolCall reads the SDK's `functionCalls` accessor", () => {
  const response = {
    functionCalls: [
      { name: "searchWikimediaCommons", args: { query: "saturn rings" } },
    ],
  };
  const fc = extractToolCall(response);
  assert.equal(fc.name, "searchWikimediaCommons");
  assert.equal(fc.args.query, "saturn rings");
});

test("extractToolCall falls back to candidates[].content.parts[]", () => {
  const response = {
    candidates: [
      {
        content: {
          parts: [
            { text: "ignored" },
            {
              functionCall: {
                name: "searchWikimediaCommons",
                args: { query: "tardigrade" },
              },
            },
          ],
        },
      },
    ],
  };
  const fc = extractToolCall(response);
  assert.equal(fc.args.query, "tardigrade");
});

test("extractToolCall returns null when no tool call is present", () => {
  assert.equal(extractToolCall(null), null);
  assert.equal(extractToolCall({}), null);
  assert.equal(extractToolCall({ text: "just text", functionCalls: [] }), null);
  // Wrong tool name (model hallucinated a different function).
  assert.equal(
    extractToolCall({
      functionCalls: [{ name: "drawDiagram", args: { spec: "x" } }],
    }),
    null,
  );
});

test("extractResponseText prefers the SDK's .text accessor", () => {
  assert.equal(extractResponseText({ text: "hello" }), "hello");
});

test("extractResponseText falls back to joined parts[].text", () => {
  const response = {
    candidates: [
      {
        content: {
          parts: [{ text: "export function init" }, { text: "(c) {}" }],
        },
      },
    ],
  };
  assert.equal(extractResponseText(response), "export function init(c) {}");
});

// ---------- imageToJsModule ----------

test("imageToJsModule returns a module that exports init() and embeds the URL", () => {
  const code = imageToJsModule({
    title: "Tardigrade microscopy",
    url: "https://upload.wikimedia.org/wikipedia/commons/thumb/x.jpg",
    contextUrl: "https://commons.wikimedia.org/wiki/File:x.jpg",
  });
  assert.match(code, /export function init\(container\)/);
  assert.ok(code.includes("https://upload.wikimedia.org/wikipedia/commons/thumb/x.jpg"));
  // Cleanup function should be returned from init.
  assert.match(code, /return function cleanup/);
  // No `import`, no fetch — same offline rules as JS visuals.
  assert.ok(!code.includes("import "));
  assert.ok(!code.includes("fetch("));
});

test("imageToJsModule escapes URLs/titles safely (JSON.stringify)", () => {
  // Title with quotes and a backslash; URL with a quote.
  const code = imageToJsModule({
    title: 'My "weird" name \\with backslash',
    url: 'https://example.com/path?q="x"',
  });
  // Embedded as JSON, so quotes are escaped — module should still parse.
  // Easiest sanity check: `new Function` over the cleaned source.
  // Strip the export and run it.
  const stripped = code.replace("export function init", "function init");
  assert.doesNotThrow(() => new Function(stripped));
});

test("imageToJsModule throws when given a result without a url", () => {
  assert.throws(() => imageToJsModule({ title: "no url" }), /string `url`/);
  assert.throws(() => imageToJsModule(null), /string `url`/);
});

// ---------- routeVisual ----------

function makeMockGenai(responses) {
  let i = 0;
  const calls = [];
  return {
    calls,
    genai: {
      models: {
        generateContent: async (req) => {
          calls.push(req);
          const r = responses[i++];
          if (r === undefined) throw new Error("mock genai: ran out of responses");
          if (r instanceof Error) throw r;
          return r;
        },
      },
    },
  };
}

const VALID_JS = `export function init(container) {
  const el = document.createElement("div");
  el.textContent = "hi";
  container.appendChild(el);
  return () => {};
}`;

test("routeVisual: model calls searchWikimediaCommons → image kind with wrapped <img>", async () => {
  const { genai, calls } = makeMockGenai([
    {
      functionCalls: [
        { name: "searchWikimediaCommons", args: { query: "monarch butterfly" } },
      ],
    },
  ]);
  const imageSearch = async (q) => {
    assert.equal(q, "monarch butterfly");
    return [
      {
        title: "Monarch on milkweed",
        url: "https://upload.wikimedia.org/wikipedia/commons/thumb/m.jpg",
        contextUrl: "https://commons.wikimedia.org/wiki/File:m.jpg",
      },
    ];
  };
  const out = await routeVisual(genai, "Monarch butterflies migrate to Mexico.", {
    imageSearch,
  });
  assert.equal(out.kind, "image");
  assert.match(out.code, /export function init/);
  assert.ok(out.code.includes("https://upload.wikimedia.org/wikipedia/commons/thumb/m.jpg"));
  assert.equal(out.meta.query, "monarch butterfly");
  // The Gemini call must have declared the tool.
  assert.equal(calls.length, 1);
  const decl = calls[0].config?.tools?.[0]?.functionDeclarations?.[0];
  assert.equal(decl?.name, "searchWikimediaCommons");
});

test("routeVisual: model emits JS inline → js kind, no second Gemini call", async () => {
  const { genai, calls } = makeMockGenai([{ text: VALID_JS }]);
  let imageSearchCalled = false;
  const out = await routeVisual(genai, "How dot products work.", {
    imageSearch: async () => {
      imageSearchCalled = true;
      return [];
    },
  });
  assert.equal(out.kind, "js");
  assert.match(out.code, /export function init/);
  assert.equal(imageSearchCalled, false);
  assert.equal(calls.length, 1, "should only need one Gemini call when JS comes inline");
});

test("routeVisual: model called the tool but search returned no images → falls back to JS", async () => {
  // 1st call: routing, model picks image. 2nd call: dedicated JS-only retry.
  const { genai } = makeMockGenai([
    { functionCalls: [{ name: "searchWikimediaCommons", args: { query: "x" } }] },
    { text: VALID_JS },
  ]);
  const out = await routeVisual(genai, "Some abstract topic.", {
    imageSearch: async () => [], // No results.
  });
  assert.equal(out.kind, "js");
  assert.match(out.code, /export function init/);
});

test("routeVisual: routing call throws → falls back to JS-visual generator", async () => {
  const { genai } = makeMockGenai([
    new Error("Gemini transient 500"),
    { text: VALID_JS },
  ]);
  const out = await routeVisual(genai, "Topic.", {
    imageSearch: async () => [],
  });
  assert.equal(out.kind, "js");
  assert.equal(out.meta.reason, "router-call-failed");
  assert.match(out.meta.error, /Gemini transient 500/);
});

test("routeVisual: empty/whitespace tool query treated as no-op, fall through to inline JS", async () => {
  const { genai } = makeMockGenai([
    {
      functionCalls: [
        { name: "searchWikimediaCommons", args: { query: "   " } },
      ],
      text: VALID_JS,
    },
  ]);
  const out = await routeVisual(genai, "Topic.", {
    imageSearch: async () => {
      throw new Error("should never be called for empty query");
    },
  });
  assert.equal(out.kind, "js");
});
