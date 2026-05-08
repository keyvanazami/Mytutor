// backend/lesson.js
//
// Synthesize a 5-paragraph grounded lesson from a list of Wikipedia /
// arXiv source blobs using a Gemini text model. The output is always a
// normalized object `{ topic, paragraphs[5], sources }` ready to feed
// into the existing reader UI; the visuals are generated separately via
// `backend/visual-generator.js`.
//
// Like the visual generator, this module is intentionally free of any
// express/ws imports so tests can pull it in without booting the server.

// `gemini-2.5-flash` (the spec's default) is not enabled on the v1beta API
// for the configured key; `gemini-flash-latest` is the closest equivalent
// that consistently routes to a current Flash text model. Override via
// GEMINI_LESSON_MODEL if you have a specific revision pinned.
export const DEFAULT_LESSON_MODEL =
  process.env.GEMINI_LESSON_MODEL || "gemini-flash-latest";

// Caps to keep the prompt bounded — runaway token budget on long Wikipedia
// articles or chunky arXiv abstracts is a real risk.
const WIKI_EXTRACT_CAP = 600;
const ARXIV_SUMMARY_CAP = 400;
const TOPIC_CAP = 200;

function truncate(s, n) {
  if (typeof s !== "string") return "";
  if (s.length <= n) return s;
  return s.slice(0, n).replace(/\s+\S*$/, "") + "…";
}

/** Build the grounding section of the prompt from the gathered sources. */
export function buildSourcesBlock(sources) {
  const lines = [];
  const wiki = Array.isArray(sources?.wikipedia) ? sources.wikipedia : [];
  const arxiv = Array.isArray(sources?.arxiv) ? sources.arxiv : [];

  if (wiki.length) {
    lines.push("WIKIPEDIA EXTRACTS:");
    wiki.forEach((s, i) => {
      lines.push(
        `[W${i + 1}] ${s.title} — ${truncate(s.extract, WIKI_EXTRACT_CAP)}`,
      );
    });
  }
  if (arxiv.length) {
    if (lines.length) lines.push("");
    lines.push("ARXIV ABSTRACTS:");
    arxiv.forEach((s, i) => {
      const authors = Array.isArray(s.authors) ? s.authors.join(", ") : "";
      const head = authors
        ? `${s.title} (${authors})`
        : s.title;
      lines.push(`[A${i + 1}] ${head} — ${truncate(s.summary, ARXIV_SUMMARY_CAP)}`);
    });
  }

  if (!lines.length) {
    lines.push(
      "(no external sources available — write a careful, generally-accepted overview)",
    );
  }
  return lines.join("\n");
}

/** Build the full Gemini prompt for one synthesis attempt. */
export function buildLessonPrompt(topic, sources, { strict = false } = {}) {
  const intro = strict
    ? `Output ONLY a single JSON object. No markdown fences, no commentary, no leading or trailing text. Follow the schema below exactly.`
    : `Synthesize a short lesson grounded in the sources below. Ground every claim in the sources; do not invent facts. If the sources don't cover something specific, generalize carefully.`;
  return [
    intro,
    "",
    `Topic: ${topic}`,
    "",
    buildSourcesBlock(sources),
    "",
    `Produce exactly 5 paragraphs, each 50–80 words, suitable for a narrator to read aloud. Each paragraph should stand on its own (no "as we saw above"). The first paragraph introduces the topic; the last wraps it up. Plain prose only inside each paragraph's "text" field — no lists, no headings, no markdown.`,
    "",
    `For each paragraph also produce 2–3 short "bullets" (≤ 14 words each) for a chalkboard summary that the listener glances at while the narrator reads. Make the bullets MEMORABLE: concrete examples, short formulas, vivid contrasts, named-entity callouts, "X killed Y" framings. Avoid dry restatement; pretend you're a teacher writing notes that should stick. Bullets are NOT full sentences and NOT a TL;DR — they're the headline facts.`,
    "",
    `Return JSON in this shape and nothing else:`,
    `{"paragraphs": [`,
    `  {"text": "Full paragraph text…", "bullets": ["Key point 1", "Key point 2", "Key point 3"]},`,
    `  ... 4 more entries ...`,
    `]}`,
  ].join("\n");
}

/** Pull the JSON object out of a Gemini text response, ignoring stray prose / fences. */
export function extractJsonObject(raw) {
  if (typeof raw !== "string" || !raw.trim()) return null;
  let s = raw.trim();
  // Strip markdown fences if any.
  s = s.replace(/^```[a-zA-Z0-9_-]*\s*\r?\n/, "");
  s = s.replace(/\r?\n```\s*$/, "");
  s = s.trim();
  // Find the outermost {...}. Naive but adequate for our prompt.
  const start = s.indexOf("{");
  const end = s.lastIndexOf("}");
  if (start === -1 || end === -1 || end <= start) return null;
  const candidate = s.slice(start, end + 1);
  try {
    return JSON.parse(candidate);
  } catch {
    return null;
  }
}

/**
 * Pull a 5-element paragraph array out of a parsed JSON blob, normalizing
 * across the new `{text, bullets}` shape and the legacy bare-string shape.
 * Returns an array of `{text, bullets}` entries (bullets defaults to []
 * when the model emits the old shape) or null if it can't get exactly 5
 * non-empty entries.
 */
export function extractParagraphs(parsed) {
  if (!parsed) return null;
  let arr = null;
  if (Array.isArray(parsed)) arr = parsed;
  else if (Array.isArray(parsed.paragraphs)) arr = parsed.paragraphs;
  else if (Array.isArray(parsed.lesson)) arr = parsed.lesson;
  if (!arr) return null;
  const cleaned = arr
    .map((p) => {
      if (typeof p === "string") {
        const t = p.trim();
        return t ? { text: t, bullets: [] } : null;
      }
      if (p && typeof p === "object" && typeof p.text === "string") {
        const text = p.text.trim();
        if (!text) return null;
        const bullets = Array.isArray(p.bullets)
          ? p.bullets.map((b) => String(b || "").trim()).filter(Boolean)
          : [];
        return { text, bullets };
      }
      return null;
    })
    .filter((p) => p !== null);
  if (cleaned.length !== 5) return null;
  return cleaned;
}

/**
 * Synthesize a 5-paragraph lesson on `topic` grounded in `sources`. Calls
 * Gemini once with the loose prompt; if parsing or count-check fails, retries
 * once with a stricter "JSON only" reminder. Throws on a second failure.
 *
 * Returns `{ topic, paragraphs: string[5], sources: { wikipedia, arxiv }, model }`.
 */
export async function synthesizeLesson(genai, topic, sources, opts = {}) {
  const model = opts.model || DEFAULT_LESSON_MODEL;
  if (!genai || !genai.models || typeof genai.models.generateContent !== "function") {
    throw new TypeError(
      "synthesizeLesson: `genai` must be a GoogleGenAI instance with .models.generateContent",
    );
  }
  if (typeof topic !== "string" || !topic.trim()) {
    throw new TypeError("synthesizeLesson: topic must be a non-empty string");
  }
  const cappedTopic = topic.slice(0, TOPIC_CAP).trim();

  const callOnce = async (strict) => {
    const prompt = buildLessonPrompt(cappedTopic, sources, { strict });
    const response = await genai.models.generateContent({
      model,
      contents: prompt,
    });
    return response?.text ?? "";
  };

  // First attempt — loose.
  let firstRaw = "";
  let firstErr = null;
  try {
    firstRaw = await callOnce(false);
  } catch (err) {
    firstErr = err;
  }
  let paragraphs = extractParagraphs(extractJsonObject(firstRaw));

  if (!paragraphs) {
    // Retry once — strict mode.
    let secondRaw = "";
    try {
      secondRaw = await callOnce(true);
    } catch (err) {
      throw new Error(
        `synthesizeLesson: Gemini call failed twice (first: ${
          firstErr?.message ?? "n/a"
        }; second: ${err?.message ?? err})`,
      );
    }
    paragraphs = extractParagraphs(extractJsonObject(secondRaw));
    if (!paragraphs) {
      throw new Error(
        `synthesizeLesson: model did not return 5 paragraphs in JSON shape after retry. Last raw: ${String(
          secondRaw,
        ).slice(0, 200)}`,
      );
    }
  }

  return {
    topic: cappedTopic,
    paragraphs,
    sources: normalizeSources(sources),
    model,
  };
}

/** Trim the source set down to title+url shape for the wire response. */
export function normalizeSources(sources) {
  const wiki = Array.isArray(sources?.wikipedia) ? sources.wikipedia : [];
  const arxiv = Array.isArray(sources?.arxiv) ? sources.arxiv : [];
  return {
    wikipedia: wiki.map((s) => ({
      title: String(s.title || ""),
      url: String(s.url || ""),
    })),
    arxiv: arxiv.map((s) => ({
      title: String(s.title || ""),
      url: String(s.url || ""),
      authors: Array.isArray(s.authors) ? s.authors : [],
    })),
  };
}
