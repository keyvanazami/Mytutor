// backend/image-search.js
//
// Image search backed by Wikimedia Commons. Used by the visual router as
// the implementation behind the `searchWikimediaCommons` tool that Gemini
// can call when a real-world photograph fits a paragraph better than a
// custom-coded interactive diagram.
//
// Why Wikimedia Commons?
//   - Free, no API key (Google's Custom Search JSON API is being phased
//     out — no new customers, sunset 2027-01-01).
//   - Clean image licensing (CC / public-domain) — safer than CSE for
//     embedding into a lesson app.
//   - Same MediaWiki API family we already use for Wikipedia text.
//   - Strong corpus for the kinds of paragraphs that benefit from a real
//     photograph: named animals, plants, places, artifacts, historical
//     events, microscopy, equipment.
//
// Wikimedia Foundation asks for a meaningful User-Agent on API calls.
// This module must NOT import express/ws — kept standalone for testability.

const COMMONS_ENDPOINT = "https://commons.wikimedia.org/w/api.php";
const COMMONS_TIMEOUT_MS = Number(process.env.WIKIMEDIA_TIMEOUT_MS) || 6000;
// Wikimedia Foundation's API etiquette: identify yourself.
// https://meta.wikimedia.org/wiki/User-Agent_policy
const USER_AGENT =
  process.env.WIKIMEDIA_USER_AGENT ||
  "live-test-lesson-builder/0.1 (educational lesson illustrator)";
// Width to render thumbnails at — matches the 480x320 paragraph-visual slot.
const THUMB_WIDTH = 480;

/**
 * Search Wikimedia Commons for `query` and return up to `num` normalized
 * image results. Returns [] on:
 *   - empty / non-string query
 *   - HTTP error from Wikimedia
 *   - network/parse errors
 *
 * Never throws — the caller falls back to a JS visual on empty result.
 */
export async function searchWikimediaImages(query, num = 3) {
  if (typeof query !== "string" || !query.trim()) return [];

  const params = new URLSearchParams({
    action: "query",
    format: "json",
    generator: "search",
    gsrsearch: query.trim(),
    gsrnamespace: "6", // File namespace (one of which is images)
    gsrlimit: String(Math.max(1, Math.min(10, num | 0))),
    prop: "imageinfo",
    iiprop: "url|size|mime|extmetadata",
    iiurlwidth: String(THUMB_WIDTH),
    // origin=* is harmless server-side and helps if the same URL is ever
    // hit cross-origin from a browser.
    origin: "*",
  });

  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), COMMONS_TIMEOUT_MS);
  try {
    const resp = await fetch(`${COMMONS_ENDPOINT}?${params}`, {
      signal: controller.signal,
      headers: { "User-Agent": USER_AGENT, Accept: "application/json" },
    });
    if (!resp.ok) {
      console.info(
        `[image-search] Wikimedia returned HTTP ${resp.status} for "${query}"`,
      );
      return [];
    }
    const json = await resp.json();
    return parseWikimediaResponse(json);
  } catch (err) {
    const msg =
      err?.name === "AbortError"
        ? `timed out after ${COMMONS_TIMEOUT_MS}ms`
        : String(err?.message ?? err);
    console.info(`[image-search] "${query}":`, msg);
    return [];
  } finally {
    clearTimeout(t);
  }
}

/**
 * Normalize a MediaWiki API response (action=query&generator=search&prop=imageinfo)
 * into our internal image shape:
 *   { title, url, contextUrl, thumbnailUrl, width, height, mime, license }
 *
 * Filters out non-image files (Wikimedia's namespace=6 includes audio/PDF too).
 * Pure function — exported so tests can throw arbitrary payloads at it.
 */
export function parseWikimediaResponse(json) {
  if (!json || typeof json !== "object") return [];
  const pages = json?.query?.pages;
  if (!pages || typeof pages !== "object") return [];

  // The pages object's values come back unordered — Wikimedia provides an
  // `index` field on each page that reflects the search rank. Sort by it.
  const pageList = Object.values(pages).filter(
    (p) => p && typeof p === "object",
  );
  pageList.sort((a, b) => {
    const ai = Number.isFinite(a.index) ? a.index : 1e9;
    const bi = Number.isFinite(b.index) ? b.index : 1e9;
    return ai - bi;
  });

  const out = [];
  for (const page of pageList) {
    const info = Array.isArray(page.imageinfo) ? page.imageinfo[0] : null;
    if (!info) continue;
    const mime = typeof info.mime === "string" ? info.mime : "";
    if (!mime.startsWith("image/")) continue; // skip audio/PDF/etc.
    const fullUrl = typeof info.url === "string" ? info.url : "";
    const thumbUrl = typeof info.thumburl === "string" ? info.thumburl : "";
    if (!fullUrl && !thumbUrl) continue;

    // Strip the "File:" prefix and the file extension for display.
    const rawTitle = typeof page.title === "string" ? page.title : "";
    const title = cleanTitle(rawTitle);

    const ext = info.extmetadata && typeof info.extmetadata === "object"
      ? info.extmetadata
      : {};
    const license =
      typeof ext.LicenseShortName?.value === "string"
        ? ext.LicenseShortName.value
        : "";

    out.push({
      title,
      // Prefer the thumbnail (much smaller; the 480-wide thumb is what we
      // want for the visual slot anyway). Fall back to the original.
      url: thumbUrl || fullUrl,
      contextUrl:
        typeof info.descriptionurl === "string" ? info.descriptionurl : "",
      thumbnailUrl: thumbUrl,
      width: Number.isFinite(info.thumbwidth)
        ? info.thumbwidth
        : Number.isFinite(info.width)
          ? info.width
          : null,
      height: Number.isFinite(info.thumbheight)
        ? info.thumbheight
        : Number.isFinite(info.height)
          ? info.height
          : null,
      mime,
      license,
    });
  }
  return out;
}

/** Strip the "File:" prefix and the trailing extension for display. */
export function cleanTitle(raw) {
  if (typeof raw !== "string") return "";
  let s = raw.trim();
  if (s.toLowerCase().startsWith("file:")) s = s.slice(5);
  // Drop trailing image extension (case-insensitive).
  s = s.replace(/\.(jpe?g|png|gif|svg|webp|tiff?|bmp)$/i, "");
  return s.replace(/_/g, " ").trim();
}
