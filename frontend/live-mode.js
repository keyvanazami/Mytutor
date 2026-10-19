// frontend/live-mode.js
//
// Pure helpers for the full-live conversational mode. The audio loop and
// WS plumbing live in app.js (they share too much with the half-duplex
// path to split usefully); this module owns the bits that are easy to
// test without a browser.

// The names of the tools the model can call in live mode. Must stay in
// sync with python_backend/live_tools.py build_live_tool_declarations.
export const LIVE_TOOL_NAMES = Object.freeze(
  new Set([
    "nextSlide",
    "prevSlide",
    "gotoSlide",
    "highlightBullet",
    "searchSources",
    "lookAtPaper",
  ]),
);

// Pull every function call out of a single Gemini server frame. The SDK
// puts them under `toolCall.functionCalls`, with each entry shaped:
//   { id, name, args }
// We defensively look in `args` first and fall back to `arguments` if a
// future SDK revision swaps the field name.
export function extractToolCalls(payload) {
  const calls = payload?.toolCall?.functionCalls;
  if (!Array.isArray(calls)) return [];
  const out = [];
  for (const c of calls) {
    if (!c || typeof c.name !== "string") continue;
    const args =
      c.args && typeof c.args === "object"
        ? c.args
        : c.arguments && typeof c.arguments === "object"
          ? c.arguments
          : {};
    out.push({ id: c.id ?? null, name: c.name, args });
  }
  return out;
}

// Resolve a tool call to a navigation result (the side effects are
// applied by the caller). Pure function: takes the current index and
// the total paragraph count, returns either a new index plus the text
// of that paragraph, or a structured "not applicable" object.
//
// `paragraphTexts` is an array of strings (already extracted from the
// possibly-mixed paragraph shape). Length == total paragraphs.
export function resolveNavigationCall(call, currentIndex, paragraphTexts) {
  if (!call || !LIVE_TOOL_NAMES.has(call.name)) {
    return { ok: false, error: `unknown tool: ${call?.name ?? "(none)"}` };
  }
  const total = paragraphTexts.length;
  let targetIndex = null;
  switch (call.name) {
    case "nextSlide":
      targetIndex = currentIndex + 1;
      break;
    case "prevSlide":
      targetIndex = currentIndex - 1;
      break;
    case "gotoSlide": {
      const raw = call.args?.index;
      const oneBased = Number.parseInt(raw, 10);
      if (!Number.isInteger(oneBased)) {
        return {
          ok: false,
          error: `gotoSlide: index must be an integer (got ${JSON.stringify(raw)})`,
        };
      }
      targetIndex = oneBased - 1;
      break;
    }
    default:
      return { ok: false, error: `not a navigation tool: ${call.name}` };
  }
  if (targetIndex < 0) {
    return {
      ok: false,
      error: "already at the first slide",
      atBoundary: "start",
    };
  }
  if (targetIndex >= total) {
    return {
      ok: false,
      error: "already at the last slide",
      atBoundary: "end",
    };
  }
  return {
    ok: true,
    newIndex: targetIndex,
    indexOneBased: targetIndex + 1,
    total,
    paragraph: paragraphTexts[targetIndex],
  };
}

// Format the response payload that the browser sends back to Gemini
// after executing a tool call. Kept as a separate function so the test
// suite can pin the shape without spinning up a WebSocket.
export function navigationToolResponse(call, result) {
  if (result.ok) {
    return {
      id: call.id,
      name: call.name,
      response: {
        ok: true,
        currentSlide: result.indexOneBased,
        totalSlides: result.total,
        text: result.paragraph,
      },
    };
  }
  return {
    id: call.id,
    name: call.name,
    response: {
      ok: false,
      error: result.error,
      atBoundary: result.atBoundary ?? null,
    },
  };
}

// Format the `searchSources` response into the shape Gemini expects.
// Excerpts is an array of { title, snippet, url, source } from the
// /api/research result.
export function searchToolResponse(call, excerpts) {
  return {
    id: call.id,
    name: call.name,
    response: {
      ok: true,
      excerpts: excerpts.map((e) => ({
        source: e.source,
        title: e.title,
        snippet: e.snippet ?? e.summary ?? "",
        url: e.url ?? null,
      })),
    },
  };
}

// Flatten /api/research output ({wikipedia: [...], arxiv: [...], openalex: [...]})
// into a single ranked array of excerpts the model can quote from. We
// keep at most `cap` entries total so the toolResponse stays bounded.
export function flattenResearchPayload(payload, cap = 6) {
  const out = [];
  if (!payload || typeof payload !== "object") return out;
  const sourceKeys = ["wikipedia", "arxiv", "openalex"];
  // Interleave entries from each source so a single noisy source can't
  // dominate the budget.
  const buckets = sourceKeys
    .map((k) => Array.isArray(payload[k]) ? payload[k].map((e) => ({ ...e, source: k })) : [])
    .filter((b) => b.length > 0);
  if (!buckets.length) return out;
  let i = 0;
  while (out.length < cap) {
    let added = false;
    for (const b of buckets) {
      if (b[i]) {
        out.push(b[i]);
        added = true;
        if (out.length >= cap) break;
      }
    }
    if (!added) break;
    i += 1;
  }
  return out;
}
