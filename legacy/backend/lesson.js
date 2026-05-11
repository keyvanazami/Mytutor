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
const OPENALEX_SUMMARY_CAP = 400;
const TOPIC_CAP = 200;

// ---------- Level presets ----------
//
// `level` controls the register and depth of the synthesized lesson. Three
// fixed levels for now; if the input is anything else we fall back to
// 'enthusiast' (the previous prompt's implicit register, so existing
// behavior is preserved when no level is passed).
export const LESSON_LEVELS = Object.freeze(["beginner", "enthusiast", "advanced"]);
export const DEFAULT_LESSON_LEVEL = "enthusiast";

export function normalizeLevel(level) {
  if (typeof level !== "string") return DEFAULT_LESSON_LEVEL;
  const lo = level.toLowerCase().trim();
  return LESSON_LEVELS.includes(lo) ? lo : DEFAULT_LESSON_LEVEL;
}

const LEVEL_GUIDANCE = {
  beginner:
    "Audience: BEGINNER — assume no prior background. Define every technical term in plain words the first time you use it. Lean on everyday analogies. Avoid formulas and notation. Bullets should be intuitive metaphors and \"aha\" framings, not jargon. Aim for the tone of a friendly first-day-of-class explainer.",
  enthusiast:
    "Audience: ENTHUSIAST (curious learner with some background). Use technical terms freely with brief one-clause context when they're load-bearing. Light formulas / pseudo-notation are welcome where they clarify. Bullets balance precision with accessibility — vivid contrasts and short formulas both work.",
  advanced:
    "Audience: ADVANCED — assume domain familiarity. Use precise technical language without watered-down restatement. Include formulas, named results, citations to specific papers/authors, and gotchas a practitioner cares about. Bullets should be dense and high-signal: equations, complexities, named theorems, edge cases.",
};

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
  const openalex = Array.isArray(sources?.openalex) ? sources.openalex : [];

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
  if (openalex.length) {
    if (lines.length) lines.push("");
    lines.push("OPENALEX (peer-reviewed) ABSTRACTS:");
    openalex.forEach((s, i) => {
      const authors = Array.isArray(s.authors) ? s.authors.join(", ") : "";
      const head = authors ? `${s.title} (${authors})` : s.title;
      const body = s.summary
        ? truncate(s.summary, OPENALEX_SUMMARY_CAP)
        : "(no abstract)";
      lines.push(`[O${i + 1}] ${head} — ${body}`);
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
export function buildLessonPrompt(topic, sources, { strict = false, level = DEFAULT_LESSON_LEVEL } = {}) {
  const normLevel = normalizeLevel(level);
  const intro = strict
    ? `Output ONLY a single JSON object. No markdown fences, no commentary, no leading or trailing text. Follow the schema below exactly.`
    : `Synthesize a short lesson grounded in the sources below. Ground every claim in the sources; do not invent facts. If the sources don't cover something specific, generalize carefully.`;
  return [
    intro,
    "",
    `Topic: ${topic}`,
    "",
    LEVEL_GUIDANCE[normLevel],
    "",
    buildSourcesBlock(sources),
    "",
    `Produce exactly 5 paragraphs, each 50–80 words, suitable for a narrator to read aloud. Each paragraph should stand on its own (no "as we saw above"). The first paragraph introduces the topic; the last wraps it up. Plain prose only inside each paragraph's "text" field — no lists, no headings, no markdown. Match the depth and vocabulary to the audience level above.`,
    "",
    `For each paragraph also produce 2–3 short "bullets" (≤ 14 words each) for a chalkboard summary that the listener glances at while the narrator reads. Make the bullets MEMORABLE and tuned to the audience level: BEGINNER bullets are analogies and intuitive framings; ENTHUSIAST bullets balance precision with accessibility; ADVANCED bullets are dense, high-signal, may include equations or named results. Bullets are NOT full sentences and NOT a TL;DR — they're the headline facts.`,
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
  const level = normalizeLevel(opts.level);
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
    const prompt = buildLessonPrompt(cappedTopic, sources, { strict, level });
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
    level,
  };
}

// ---------- Quiz synthesis ----------
//
// After the slides are written we ask the model to generate 4 multiple-
// choice questions grounded in the slide text. The output is plain JSON
// that ships alongside the lesson; the half-duplex UI renders it as a
// click-through quiz and live mode bakes it into the system instruction
// so the model can conduct it conversationally.

const DEFAULT_QUIZ_COUNT = 4;
const QUIZ_CHOICES = 4;

/** Build the quiz prompt from the synthesized slide texts. */
export function buildQuizPrompt(topic, paragraphs, { level = DEFAULT_LESSON_LEVEL, count = DEFAULT_QUIZ_COUNT } = {}) {
  const normLevel = normalizeLevel(level);
  const slideBlock = (Array.isArray(paragraphs) ? paragraphs : [])
    .map((p, i) => {
      const text =
        typeof p === "string"
          ? p
          : p && typeof p === "object" && typeof p.text === "string"
            ? p.text
            : "";
      return `[Slide ${i + 1}] ${text}`;
    })
    .join("\n\n");
  return [
    `Output ONLY a single JSON object — no markdown, no commentary. Schema below.`,
    "",
    `Write ${count} ${QUIZ_CHOICES}-choice questions a learner can take at the end of a lesson on "${topic}".`,
    "",
    LEVEL_GUIDANCE[normLevel],
    "",
    `Ground every question in the slide text below. Each question must:`,
    `- Test understanding (not memorization of specific words).`,
    `- Have exactly ${QUIZ_CHOICES} plausible choices. The wrong ones must be tempting but clearly wrong on reflection.`,
    `- Specify the correct answer as the 0-based index of the correct choice.`,
    `- Include a one-sentence explanation that says why the correct answer is right.`,
    `- Phrase question and choices naturally (no "according to the slides" / "as stated above").`,
    "",
    "Slide text:",
    slideBlock || "(no slides)",
    "",
    `Return JSON in this shape and nothing else:`,
    `{"quiz": [`,
    `  {"question": "...", "choices": ["A", "B", "C", "D"], "correct": 0, "explanation": "..."},`,
    `  ... ${count - 1} more entries ...`,
    `]}`,
  ].join("\n");
}

/** Pull a clean quiz array out of a parsed JSON blob. */
export function extractQuiz(parsed, { count = DEFAULT_QUIZ_COUNT } = {}) {
  if (!parsed) return null;
  let arr = null;
  if (Array.isArray(parsed)) arr = parsed;
  else if (Array.isArray(parsed.quiz)) arr = parsed.quiz;
  else if (Array.isArray(parsed.questions)) arr = parsed.questions;
  if (!arr) return null;
  const cleaned = arr
    .map((q) => {
      if (!q || typeof q !== "object") return null;
      const question = typeof q.question === "string" ? q.question.trim() : "";
      if (!question) return null;
      const choices = Array.isArray(q.choices)
        ? q.choices.map((c) => String(c || "").trim()).filter(Boolean)
        : [];
      if (choices.length !== QUIZ_CHOICES) return null;
      const correct = Number.parseInt(q.correct, 10);
      if (!Number.isInteger(correct) || correct < 0 || correct >= choices.length)
        return null;
      const explanation =
        typeof q.explanation === "string" ? q.explanation.trim() : "";
      return { question, choices, correct, explanation };
    })
    .filter((q) => q !== null);
  if (cleaned.length === 0) return null;
  // Cap at `count` to keep the payload bounded.
  return cleaned.slice(0, count);
}

/**
 * Synthesize a multi-choice quiz from the lesson's slides. One Gemini
 * text call with a single retry on JSON-parse failure. Returns an array
 * of `{question, choices[], correct, explanation}` or `null` if both
 * attempts fail (the lesson is still useful without a quiz).
 */
export async function synthesizeQuiz(genai, topic, paragraphs, opts = {}) {
  const model = opts.model || DEFAULT_LESSON_MODEL;
  const level = normalizeLevel(opts.level);
  const count = Number.isInteger(opts.count) ? opts.count : DEFAULT_QUIZ_COUNT;
  if (!genai || !genai.models || typeof genai.models.generateContent !== "function") {
    return null;
  }
  if (!Array.isArray(paragraphs) || paragraphs.length === 0) return null;

  const callOnce = async () => {
    const prompt = buildQuizPrompt(topic, paragraphs, { level, count });
    const response = await genai.models.generateContent({
      model,
      contents: prompt,
    });
    return response?.text ?? "";
  };

  for (let attempt = 0; attempt < 2; attempt += 1) {
    let raw = "";
    try {
      raw = await callOnce();
    } catch {
      continue;
    }
    const quiz = extractQuiz(extractJsonObject(raw), { count });
    if (quiz) return quiz;
  }
  return null;
}

/** Trim the source set down to title+url shape for the wire response. */
export function normalizeSources(sources) {
  const wiki = Array.isArray(sources?.wikipedia) ? sources.wikipedia : [];
  const arxiv = Array.isArray(sources?.arxiv) ? sources.arxiv : [];
  const openalex = Array.isArray(sources?.openalex) ? sources.openalex : [];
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
    openalex: openalex.map((s) => ({
      title: String(s.title || ""),
      url: String(s.url || ""),
      authors: Array.isArray(s.authors) ? s.authors : [],
    })),
  };
}
