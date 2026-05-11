// backend/research.js
//
// Source-gathering helpers for the dynamic lesson builder. Hits the public
// Wikipedia REST API and arXiv Atom API with Node 24's built-in fetch. No
// external HTTP/XML libraries — keeps the dependency surface minimal.
//
// All functions are designed to **never throw** in caller code. Network
// errors and bad responses are logged and returned as empty arrays so the
// caller can decide how to degrade (e.g., fall back to whatever sources
// did succeed).

const WIKI_OPENSEARCH = "https://en.wikipedia.org/w/api.php";
const WIKI_SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/";
const ARXIV_QUERY = "https://export.arxiv.org/api/query";
const OPENALEX_QUERY = "https://api.openalex.org/works";

const DEFAULT_TIMEOUT_MS = 8000;
// arXiv's public API is chronically slow (often 10-30s). We give it a tight
// 5-second budget so it only contributes when it's actually fast: lesson
// synthesis grounds primarily on Wikipedia and shouldn't wait on arXiv. If
// arXiv hits this budget, the lesson builds Wikipedia-only — still useful,
// and the user isn't punished with a 25-second pre-synthesis stall.
// Override with ARXIV_TIMEOUT_MS env var if you want to wait longer.
const ARXIV_TIMEOUT_MS = Number(process.env.ARXIV_TIMEOUT_MS) || 5000;
const OPENALEX_TIMEOUT_MS = Number(process.env.OPENALEX_TIMEOUT_MS) || 6000;

// ---------- Source registry ----------
//
// Adding a new source = (a) write a `searchX(query)` function that returns
// `[{title, summary|extract, url, authors?}]`, (b) add it to PROVIDERS below,
// (c) add its id to SOURCE_IDS. The lesson prompt builder
// (backend/lesson.js) renders any registered source kind that has results.
//
// Britannica is a frequent ask, but it has no public API at this time —
// scraping their pages would be brittle and against their TOS. If they ever
// open an API, slot it in here.
export const SOURCE_IDS = Object.freeze(["wikipedia", "arxiv", "openalex"]);
export const DEFAULT_SOURCES = Object.freeze([...SOURCE_IDS]);

export const SOURCE_LABELS = Object.freeze({
  wikipedia: "Wikipedia",
  arxiv: "arXiv",
  openalex: "OpenAlex",
});

/**
 * Validate + normalize an array of source ids. Drops unknown values, dedupes,
 * lowercases, trims. Falls back to DEFAULT_SOURCES if input is missing or
 * normalizes to empty.
 */
export function normalizeSourceIds(input) {
  if (!Array.isArray(input)) return [...DEFAULT_SOURCES];
  const seen = new Set();
  const out = [];
  for (const raw of input) {
    if (typeof raw !== "string") continue;
    const id = raw.toLowerCase().trim();
    if (SOURCE_IDS.includes(id) && !seen.has(id)) {
      seen.add(id);
      out.push(id);
    }
  }
  return out.length ? out : [...DEFAULT_SOURCES];
}

/** Time-bounded fetch — Wikipedia or arXiv hanging shouldn't stall a request. */
async function fetchWithTimeout(url, opts = {}, timeoutMs = DEFAULT_TIMEOUT_MS) {
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...opts, signal: controller.signal });
  } finally {
    clearTimeout(t);
  }
}

/**
 * Search Wikipedia for `query` and return up to `limit` summaries.
 *
 * Two-step flow per Wikipedia's docs:
 *   1. opensearch → list of candidate titles (and URLs)
 *   2. REST summary → plain-text intro paragraph for each
 *
 * Returns [] on any error.
 */
export async function searchWikipedia(query, limit = 3) {
  if (typeof query !== "string" || !query.trim()) return [];
  try {
    const params = new URLSearchParams({
      action: "opensearch",
      search: query,
      limit: String(limit),
      format: "json",
      // origin=* avoids CORS preflights — irrelevant server-side but harmless.
      origin: "*",
    });
    const resp = await fetchWithTimeout(`${WIKI_OPENSEARCH}?${params}`);
    if (!resp.ok) return [];
    const json = await resp.json();
    const titles = parseOpenSearchTitles(json);
    if (!titles.length) return [];

    // Fetch summaries in parallel; tolerate per-title failures.
    const settled = await Promise.allSettled(
      titles.map((t) => fetchWikipediaSummary(t)),
    );
    return settled
      .filter((r) => r.status === "fulfilled" && r.value)
      .map((r) => r.value);
  } catch (err) {
    console.warn("[research] wikipedia error:", err?.message ?? err);
    return [];
  }
}

/**
 * Parse an opensearch JSON response shape: `[query, [titles], [descriptions], [urls]]`.
 * Defensive — Wikipedia very occasionally returns a different shape on weird inputs.
 */
export function parseOpenSearchTitles(json) {
  if (!Array.isArray(json) || json.length < 4) return [];
  const titles = Array.isArray(json[1]) ? json[1] : [];
  return titles.filter((t) => typeof t === "string" && t.trim().length > 0);
}

async function fetchWikipediaSummary(title) {
  const url = WIKI_SUMMARY + encodeURIComponent(title);
  const resp = await fetchWithTimeout(url);
  if (!resp.ok) return null;
  const json = await resp.json();
  return parseWikipediaSummary(json);
}

/** Normalize a Wikipedia REST summary blob to our `{title, extract, url}` shape. */
export function parseWikipediaSummary(json) {
  if (!json || typeof json !== "object") return null;
  const title = typeof json.title === "string" ? json.title : null;
  const extract = typeof json.extract === "string" ? json.extract : "";
  const url =
    json.content_urls?.desktop?.page ??
    json.content_urls?.mobile?.page ??
    (typeof title === "string"
      ? `https://en.wikipedia.org/wiki/${encodeURIComponent(title.replace(/\s+/g, "_"))}`
      : null);
  if (!title || !extract) return null;
  return { title, extract, url };
}

/**
 * Search arXiv for `query` and return up to `maxResults` Atom entries
 * normalized to `{title, summary, url, authors}`. Returns [] on error.
 */
export async function searchArxiv(query, maxResults = 3) {
  if (typeof query !== "string" || !query.trim()) return [];
  try {
    const params = new URLSearchParams({
      search_query: `all:${query}`,
      max_results: String(maxResults),
    });
    const resp = await fetchWithTimeout(
      `${ARXIV_QUERY}?${params}`,
      {},
      ARXIV_TIMEOUT_MS,
    );
    if (!resp.ok) return [];
    const xml = await resp.text();
    return parseArxivAtom(xml);
  } catch (err) {
    // arXiv timeouts are expected under load. Lesson synthesis falls back to
    // Wikipedia-only sources — log at info level so it's visible without
    // looking like a real failure.
    const message = err?.name === "AbortError"
      ? `timed out after ${ARXIV_TIMEOUT_MS}ms (lesson will use Wikipedia-only)`
      : String(err?.message ?? err);
    console.info("[research] arxiv:", message);
    return [];
  }
}

/**
 * Minimal Atom-XML parser tailored to arXiv's response shape. Regex is fine
 * here — we only need title/summary/link/author from each <entry>, and we
 * don't care about anything more structured.
 */
export function parseArxivAtom(xml) {
  if (typeof xml !== "string" || !xml) return [];
  const out = [];
  const entryRegex = /<entry\b[\s\S]*?<\/entry>/g;
  for (const match of xml.matchAll(entryRegex)) {
    const entry = match[0];
    const title = extractTagText(entry, "title");
    const summary = extractTagText(entry, "summary");
    const url = extractAlternateLink(entry) || extractTagText(entry, "id");
    const authors = extractAuthors(entry);
    if (!title || !summary) continue;
    out.push({
      title: collapseWhitespace(title),
      summary: collapseWhitespace(summary),
      url: url || "",
      authors,
    });
  }
  return out;
}

function extractTagText(xml, tag) {
  const re = new RegExp(`<${tag}\\b[^>]*>([\\s\\S]*?)<\\/${tag}>`);
  const m = xml.match(re);
  if (!m) return "";
  return decodeXmlEntities(m[1]).trim();
}

function extractAlternateLink(xml) {
  // arXiv emits `<link href="..." rel="alternate" type="text/html"/>` which
  // is the human-readable page; prefer that over the Atom `id` URI.
  const re = /<link\b([^>]*)\/?>/g;
  for (const m of xml.matchAll(re)) {
    const attrs = m[1] || "";
    if (/rel\s*=\s*"alternate"/.test(attrs)) {
      const hrefMatch = attrs.match(/href\s*=\s*"([^"]+)"/);
      if (hrefMatch) return hrefMatch[1];
    }
  }
  return "";
}

function extractAuthors(xml) {
  const out = [];
  const authorRegex = /<author\b[\s\S]*?<\/author>/g;
  for (const m of xml.matchAll(authorRegex)) {
    const name = extractTagText(m[0], "name");
    if (name) out.push(name);
  }
  return out;
}

function decodeXmlEntities(s) {
  return s
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'");
}

function collapseWhitespace(s) {
  return s.replace(/\s+/g, " ").trim();
}

/**
 * Search OpenAlex for `query` and return up to `perPage` works normalized to
 * `{title, summary, url, authors}`. OpenAlex stores abstracts as inverted
 * indexes — we reconstruct plain text. Returns [] on error.
 *
 * No API key required; OpenAlex requests a polite-pool `mailto=` query
 * param if you want preferential rate limits — set OPENALEX_MAILTO env to
 * opt in.
 */
export async function searchOpenAlex(query, perPage = 3) {
  if (typeof query !== "string" || !query.trim()) return [];
  try {
    const params = new URLSearchParams({
      search: query,
      "per-page": String(perPage),
    });
    if (process.env.OPENALEX_MAILTO) {
      params.set("mailto", process.env.OPENALEX_MAILTO);
    }
    const resp = await fetchWithTimeout(
      `${OPENALEX_QUERY}?${params}`,
      {},
      OPENALEX_TIMEOUT_MS,
    );
    if (!resp.ok) return [];
    const json = await resp.json();
    return parseOpenAlex(json);
  } catch (err) {
    const message =
      err?.name === "AbortError"
        ? `timed out after ${OPENALEX_TIMEOUT_MS}ms`
        : String(err?.message ?? err);
    console.info("[research] openalex:", message);
    return [];
  }
}

/** Normalize an OpenAlex /works response to our `{title, summary, url, authors}` shape. */
export function parseOpenAlex(json) {
  if (!json || typeof json !== "object") return [];
  const results = Array.isArray(json.results) ? json.results : [];
  const out = [];
  for (const w of results) {
    if (!w || typeof w !== "object") continue;
    const title =
      typeof w.display_name === "string" ? w.display_name.trim() : "";
    if (!title) continue;
    const summary = reconstructAbstract(w.abstract_inverted_index);
    // Prefer a DOI URL if available; otherwise fall back to the OpenAlex id
    // (which is itself a URL in the OpenAlex API).
    let url = "";
    if (typeof w.doi === "string" && w.doi) {
      url = w.doi.startsWith("http") ? w.doi : `https://doi.org/${w.doi}`;
    } else if (typeof w.id === "string") {
      url = w.id;
    }
    const authors = Array.isArray(w.authorships)
      ? w.authorships
          .map((a) => a?.author?.display_name)
          .filter((n) => typeof n === "string" && n.trim())
      : [];
    out.push({ title, summary, url, authors });
  }
  return out;
}

/**
 * Reconstruct a plain-text abstract from OpenAlex's inverted index format
 * (`{ word: [pos1, pos2, ...] }`). Returns "" if the input is missing or
 * malformed.
 */
export function reconstructAbstract(invertedIndex) {
  if (!invertedIndex || typeof invertedIndex !== "object") return "";
  const positions = [];
  for (const [word, posArr] of Object.entries(invertedIndex)) {
    if (!Array.isArray(posArr)) continue;
    for (const pos of posArr) {
      if (Number.isFinite(pos)) positions.push([pos, word]);
    }
  }
  positions.sort((a, b) => a[0] - b[0]);
  return positions.map(([, w]) => w).join(" ");
}

// Default provider table — tests can pass a custom one via gatherSources's
// `providers` opt to mock the network without touching globals.
const DEFAULT_PROVIDERS = Object.freeze({
  wikipedia: searchWikipedia,
  arxiv: searchArxiv,
  openalex: searchOpenAlex,
});

/**
 * Fetch the requested sources in parallel. Each leg degrades to [] on error
 * so a partial result is still returned.
 *
 * `opts.sources` — array of source ids (any subset of SOURCE_IDS); defaults
 *   to all of them.
 * `opts.providers` — internal/test-only injection point that maps an id to
 *   its search function. Defaults to the registry above.
 *
 * The return value always contains every key in SOURCE_IDS (with `[]` for
 * sources that were not requested or returned nothing) so downstream
 * consumers don't have to special-case missing keys.
 */
export async function gatherSources(query, opts = {}) {
  const ids = normalizeSourceIds(opts.sources);
  const providers = opts.providers || DEFAULT_PROVIDERS;

  const settled = await Promise.allSettled(
    ids.map(async (id) => {
      const fn = providers[id];
      if (typeof fn !== "function") return [id, []];
      return [id, await fn(query)];
    }),
  );

  const out = {};
  for (const id of SOURCE_IDS) out[id] = [];
  for (const r of settled) {
    if (r.status === "fulfilled" && Array.isArray(r.value)) {
      const [id, list] = r.value;
      if (SOURCE_IDS.includes(id) && Array.isArray(list)) out[id] = list;
    }
  }
  return out;
}
