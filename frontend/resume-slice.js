// frontend/resume-slice.js
//
// Pure (no DOM, no audio) helpers for computing where to resume a paragraph
// after a raise-hand → Q&A interruption. Imported by both app.js (browser
// runtime) and tests/resume.test.js (node:test).
//
// Strategy summary:
//   - PRIMARY: transcript-based. Gemini's outputAudioTranscription side-stream
//     gives us a text approximation of what the model actually spoke. Match
//     the spoken transcript against the original paragraph at sentence
//     boundaries; return the unspoken tail.
//   - FALLBACK: time-based. If the transcript is empty or too short to match,
//     estimate elapsed words from elapsed seconds at ~150 wpm, then snap to
//     the next sentence boundary.
//   - GIVE UP: if both signals are missing/unusable, return the full paragraph
//     so the caller re-reads from the top (still better than skipping).

// Sentence splitter that keeps delimiters with the preceding sentence so we
// can rejoin without losing punctuation. "Foo. Bar! Baz?" → ["Foo.", "Bar!",
// "Baz?"]. Trailing fragment without punctuation is kept as its own piece.
export function splitSentences(text) {
  if (typeof text !== "string" || !text.trim()) return [];
  const out = [];
  const re = /[^.!?]+[.!?]+(?:["')\]]+)?\s*/g;
  let last = 0;
  let m;
  while ((m = re.exec(text)) !== null) {
    out.push(m[0].trim());
    last = re.lastIndex;
  }
  const tail = text.slice(last).trim();
  if (tail) out.push(tail);
  return out;
}

// Lower-cased, alpha-numeric+space only, single-space collapsed. Strips
// punctuation differences between Gemini's transcript and the paragraph.
export function normalize(s) {
  if (typeof s !== "string") return "";
  return s
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

// Compute the resume slice from a transcript of what was spoken.
//
// Returns:
//   - a non-empty string: the unspoken tail to send to Gemini for resume
//   - null: either nothing meaningful was spoken (caller may use timeFallback
//     or re-read whole), OR the entire paragraph was already spoken (skip
//     resume; let auto-advance fire normally). Callers distinguish the two
//     cases via the transcript length.
//
// Algorithm:
//   1. If the transcript (trimmed) is shorter than MIN_USEFUL_TRANSCRIPT
//      characters, we can't reliably match — return null.
//   2. Split the paragraph into sentences.
//   3. Greedily walk sentences; the running normalized accumulator is a
//      "prefix" of the normalized transcript while we're still inside what
//      was spoken.
//   4. The largest `consumed` index satisfying the prefix check is the
//      number of sentences fully spoken.
//   5. If `consumed >= sentences.length`, the model finished the paragraph
//      before we noticed → null.
//   6. Otherwise return the join of the unspoken sentences.
export const MIN_USEFUL_TRANSCRIPT = 8;
const TRAILING_FUDGE_CHARS = 6; // partial-word transcription tolerance

export function computeResumeSlice(paragraph, transcript) {
  if (typeof paragraph !== "string" || !paragraph.trim()) return null;
  const spoken = (transcript || "").trim();
  if (spoken.length < MIN_USEFUL_TRANSCRIPT) return null;

  const sentences = splitSentences(paragraph);
  if (sentences.length === 0) return null;

  const spokenN = normalize(spoken);
  if (!spokenN) return null;

  // Walk sentences accumulating their normalized form; track the last
  // index where the accumulator is still a prefix of spokenN (allowing
  // a small trailing fudge for partial last-word transcription).
  let consumed = 0;
  let acc = "";
  for (let i = 0; i < sentences.length; i++) {
    acc = (acc + " " + sentences[i]).trim();
    const accN = normalize(acc);
    if (accN.length === 0) continue;
    // Allow accN to be slightly longer than spokenN if the difference fits
    // within the fudge — covers the case where the transcript ends mid-word
    // in the *next* sentence.
    if (
      spokenN.startsWith(accN) ||
      (accN.length <= spokenN.length + TRAILING_FUDGE_CHARS &&
        spokenN.startsWith(accN.slice(0, spokenN.length)))
    ) {
      consumed = i + 1;
    } else {
      break;
    }
  }

  if (consumed >= sentences.length) return null;
  return sentences.slice(consumed).join(" ").trim();
}

// Time-based fallback: estimate how many words were spoken in elapsedSec at
// the given speech rate, then return everything from the next sentence
// boundary at/after that word offset. Returns null if elapsed exceeds the
// paragraph (whole thing already spoken).
export function timeFallback(paragraph, elapsedSec, wordsPerMinute = 150) {
  if (typeof paragraph !== "string" || !paragraph.trim()) return null;
  if (typeof elapsedSec !== "number" || !Number.isFinite(elapsedSec) || elapsedSec <= 0) {
    return paragraph.trim();
  }
  const words = paragraph.trim().split(/\s+/);
  const spokenCount = Math.floor((elapsedSec * wordsPerMinute) / 60);
  if (spokenCount <= 0) return paragraph.trim();
  if (spokenCount >= words.length) return null;

  // Compute the character offset where the spoken-prefix ends.
  const spokenJoined = words.slice(0, spokenCount).join(" ");
  // Find the position of that prefix inside the original paragraph (uses
  // simple length — paragraph may have extra whitespace at start, so trim
  // first to align).
  const trimmed = paragraph.trim();
  const idxChar = spokenJoined.length;
  const rest = trimmed.slice(idxChar);
  // Snap to the next sentence boundary in `rest` so we don't resume mid-word.
  const m = rest.match(/[.!?]\s+/);
  const sliceStart = m ? m.index + m[0].length : 0;
  const tail = rest.slice(sliceStart).trim();
  return tail || null;
}
