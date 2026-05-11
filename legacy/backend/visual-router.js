// backend/visual-router.js
//
// Decides per-paragraph whether to illustrate with a real photograph
// (Wikimedia Commons via the MediaWiki API) or with a custom interactive
// JS+SVG diagram (the existing `generateVisualModule`). The decision is
// the model's: we declare a `searchWikimediaCommons` tool to Gemini and
// let it choose by either calling the tool (= "image fits better") or
// emitting the JS module directly (= "diagram fits better").
//
// One Gemini call per paragraph in the common path. Falls back to a
// dedicated JS-only call (with retry) if the routing call returns
// something we can't use.
//
// Returns `{ kind: 'image' | 'js', code, meta? }` where `code` is the JS
// source served at `/lessons/<id>/visuals/paragraph-<idx>.js`. For the
// image kind, `code` is a tiny generated module that mounts an <img>
// with a working cleanup; the frontend's existing `init(container)`
// contract is unchanged.

import { Type } from "@google/genai";
import {
  generateVisualModule,
  cleanJs,
  hasInitExport,
  DEFAULT_VISUAL_MODEL,
} from "./visual-generator.js";
import { searchWikimediaImages } from "./image-search.js";

const TOOL_NAME = "searchWikimediaCommons";

/** Gemini function declaration for the image-search tool. */
export const SEARCH_WIKIMEDIA_DECL = {
  name: TOOL_NAME,
  description:
    "Search Wikimedia Commons for a real-world photograph or media file that " +
    "illustrates the concept. Call this when an actual photograph would teach the " +
    "idea better than a custom-coded interactive diagram. Good fits: named animals, " +
    "plants, people, places, artifacts, real artworks, historical events with iconic " +
    "imagery, photographic phenomena (eclipse, aurora, microscope images), real " +
    "equipment, geographic features. Bad fits: abstract math/algorithm/data-structure " +
    "concepts, system or architecture diagrams, animated processes, anything best " +
    "learned by interactive manipulation, or proprietary/branded subjects unlikely " +
    "to be on Commons.",
  parameters: {
    type: Type.OBJECT,
    properties: {
      query: {
        type: Type.STRING,
        description:
          "Focused image search query (3-8 words). Be specific: prefer 'monarch butterfly migration' over 'butterflies'.",
      },
    },
    required: ["query"],
  },
};

/** Build the routing prompt the model uses to decide image vs JS. */
export function buildRouterPrompt(paragraphText) {
  return [
    "You are illustrating a paragraph for a student-facing lesson. You have ONE tool:",
    `- ${TOOL_NAME}(query): use it when a real PHOTOGRAPH would teach the idea`,
    "  better than a custom interactive diagram.",
    "",
    "If a real photo is the best fit, CALL THE TOOL with a focused query and stop.",
    "",
    "Otherwise, do NOT call the tool. Instead, output a self-contained ES module",
    "that exports `function init(container)` and builds an interactive",
    "vanilla-JS+DOM/SVG visualization inside the given container element",
    "(about 480x320 px) to illustrate the concept. Make it visually interesting",
    "and let the user interact with it (click, hover, drag, etc.). Return a",
    "cleanup function that removes all event listeners, cancels any",
    "requestAnimationFrame loops, and clears the container.",
    "",
    "Hard rules for the JS module:",
    "- No imports (no `import`, no CDN URLs). The module runs offline.",
    "- No fetch, no eval, no new Function, no document.body, no window.",
    "  Use the container argument as the only mount point.",
    "- All state must be local to the closure inside init. No globals.",
    "- Use requestAnimationFrame (not setInterval). Cleanup MUST cancel via",
    "  cancelAnimationFrame.",
    "- Avoid heavy compute, audio, or 3D canvas. Plain DOM or inline SVG is best.",
    "- The container is sized roughly 480x320 px.",
    "",
    "Output ONLY raw JS module code (no markdown fence, no commentary) — OR",
    `call ${TOOL_NAME}. Do not do both.`,
    "",
    `Paragraph: ${paragraphText}`,
  ].join("\n");
}

/**
 * Pull the first matching `searchGoogleImages` call out of a Gemini response,
 * tolerating both the SDK's `response.functionCalls` accessor and the raw
 * `candidates[0].content.parts[].functionCall` shape.
 *
 * Returns `{ name, args }` or `null`.
 */
export function extractToolCall(response) {
  if (!response || typeof response !== "object") return null;
  const fcs = Array.isArray(response.functionCalls)
    ? response.functionCalls
    : null;
  if (fcs && fcs.length) {
    for (const fc of fcs) {
      if (fc?.name === TOOL_NAME && fc.args && typeof fc.args === "object") {
        return { name: fc.name, args: fc.args };
      }
    }
  }
  // Fallback: raw parts walk for older SDKs / odd response shapes.
  const parts = response?.candidates?.[0]?.content?.parts;
  if (Array.isArray(parts)) {
    for (const p of parts) {
      const fc = p?.functionCall;
      if (fc?.name === TOOL_NAME && fc.args && typeof fc.args === "object") {
        return { name: fc.name, args: fc.args };
      }
    }
  }
  return null;
}

/** Pull the joined text of a Gemini response. */
export function extractResponseText(response) {
  if (!response) return "";
  if (typeof response.text === "string") return response.text;
  const parts = response?.candidates?.[0]?.content?.parts;
  if (!Array.isArray(parts)) return "";
  return parts
    .map((p) => (typeof p?.text === "string" ? p.text : ""))
    .filter(Boolean)
    .join("");
}

/**
 * Wrap a single Custom Search image result as a tiny ES module exporting
 * `init(container)`. The frontend's existing visual loader treats this no
 * differently from a model-generated diagram — it imports the module,
 * calls init, runs the returned cleanup on next-paragraph.
 *
 * Pure function so tests can verify the output shape without touching DOM.
 */
export function imageToJsModule(image, altFallback = "") {
  if (!image || typeof image.url !== "string" || !image.url) {
    throw new TypeError("imageToJsModule: image must have a string `url`");
  }
  const url = image.url;
  const contextUrl =
    typeof image.contextUrl === "string" && image.contextUrl
      ? image.contextUrl
      : url;
  const alt = (image.title || altFallback || "Illustration").slice(0, 200);
  const credit = image.title ? `Source: ${image.title}` : "Image source";

  // JSON.stringify is the safe escape for embedding strings in a JS source
  // string — covers quotes, newlines, unicode, and escape sequences.
  return `// Auto-generated image-visual module (image-search tool result).
export function init(container) {
  // Reset whatever may have been left in the container by a prior visual.
  while (container.firstChild) container.removeChild(container.firstChild);

  const wrap = document.createElement("a");
  wrap.href = ${JSON.stringify(contextUrl)};
  wrap.target = "_blank";
  wrap.rel = "noopener noreferrer";
  wrap.title = ${JSON.stringify(credit)};
  wrap.style.cssText =
    "display:flex;align-items:center;justify-content:center;width:100%;height:100%;text-decoration:none;background:#fff;";

  const img = document.createElement("img");
  img.src = ${JSON.stringify(url)};
  img.alt = ${JSON.stringify(alt)};
  img.referrerPolicy = "no-referrer";
  img.loading = "lazy";
  img.style.cssText = "max-width:100%;max-height:100%;display:block;object-fit:contain;";

  wrap.appendChild(img);
  container.appendChild(wrap);

  return function cleanup() {
    if (wrap.parentNode === container) container.removeChild(wrap);
  };
}
`;
}

/**
 * Per-paragraph router. Asks the model whether to fetch an image or build a
 * JS visual; executes accordingly. Always returns a `{kind, code}` ready to
 * cache and serve.
 *
 * `opts.model`        — Gemini model id; defaults to DEFAULT_VISUAL_MODEL.
 * `opts.imageSearch`  — async (query, num) => [imageResult]; defaults to
 *                       Wikimedia Commons. Tests inject a mock.
 */
export async function routeVisual(genai, paragraphText, opts = {}) {
  if (!genai || !genai.models || typeof genai.models.generateContent !== "function") {
    throw new TypeError(
      "routeVisual: `genai` must be a GoogleGenAI instance with .models.generateContent",
    );
  }
  if (typeof paragraphText !== "string" || !paragraphText.trim()) {
    throw new TypeError("routeVisual: paragraphText must be a non-empty string");
  }
  const model = opts.model || DEFAULT_VISUAL_MODEL;
  const imageSearchFn = opts.imageSearch || searchWikimediaImages;

  // One routing call: model can either invoke the tool or emit JS.
  let response = null;
  try {
    response = await genai.models.generateContent({
      model,
      contents: buildRouterPrompt(paragraphText),
      config: {
        tools: [{ functionDeclarations: [SEARCH_WIKIMEDIA_DECL] }],
      },
    });
  } catch (err) {
    // Gemini call failed entirely — degrade to plain JS-visual generation.
    const code = await generateVisualModule(genai, paragraphText, model);
    return {
      kind: "js",
      code,
      meta: { reason: "router-call-failed", error: String(err?.message ?? err) },
    };
  }

  const toolCall = extractToolCall(response);
  if (toolCall) {
    const query = String(toolCall.args?.query || "").trim();
    if (query) {
      const images = await imageSearchFn(query, 3);
      if (Array.isArray(images) && images.length) {
        const code = imageToJsModule(images[0], paragraphText);
        return {
          kind: "image",
          code,
          meta: { query, image: images[0] },
        };
      }
    }
    // Model wanted an image but we couldn't get one — fall through to JS.
  }

  // No tool call (or tool call returned nothing usable) — try to use the
  // model's text response as the JS module directly.
  const text = extractResponseText(response);
  const cleaned = cleanJs(text);
  if (hasInitExport(cleaned)) {
    return { kind: "js", code: cleaned, meta: { reason: "router-inline-js" } };
  }

  // Last-resort fall back to the dedicated JS-only generator (which has its
  // own retry-on-bad-output loop).
  const code = await generateVisualModule(genai, paragraphText, model);
  return { kind: "js", code, meta: { reason: "router-fallback" } };
}
