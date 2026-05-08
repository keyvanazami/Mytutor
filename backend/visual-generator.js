// backend/visual-generator.js
//
// Shared helper used by both the one-shot CLI in `scripts/generate-visuals.js`
// and the dynamic lesson builder in `backend/server.js`. Encapsulates the
// per-paragraph prompt template, the post-processing that strips markdown
// fences/leading prose, the validator that enforces the `init` export
// contract, and the retry-once wrapper around a single Gemini call.
//
// IMPORTANT: this module must NOT import express, ws, or any other server
// runtime — the test suite imports the helpers directly to verify the
// contract, and pulling in the express graph would slow tests and tangle
// dependencies. Keep it standalone.

// Default model for visual generation. Use the full Flash model (not Lite).
// `gemini-flash-latest` is the rolling alias that resolves to the current
// Flash GA on this API key. Override with GEMINI_VISUAL_MODEL if needed.
export const DEFAULT_VISUAL_MODEL =
  process.env.GEMINI_VISUAL_MODEL || "gemini-flash-latest";

/** Build the prompt sent to Gemini for a single paragraph's visual. */
export function JS_PROMPT(concept) {
  return (
    `You will write a self-contained ES module that exports ` +
    `\`function init(container)\`, which builds an interactive vanilla-JS+DOM/SVG ` +
    `visualization inside the given container element (about 480x320 px) to ` +
    `illustrate the following concept. Make it visually interesting and let ` +
    `the user interact with it (click, hover, drag, etc.) — the point is to ` +
    `let the user *do* the concept, not just read about it. Return a cleanup ` +
    `function that removes all event listeners, cancels any requestAnimationFrame ` +
    `loops, and clears the container.\n\n` +
    `Hard rules:\n` +
    `- Do NOT import anything (no \`import\`, no CDN URLs). The module runs offline.\n` +
    `- Do NOT call fetch, do NOT use eval or new Function, do NOT touch ` +
    `document.body or window — use the container argument as the only mount point.\n` +
    `- All state must be local to the closure inside init. No globals.\n` +
    `- Use requestAnimationFrame (not setInterval). The cleanup MUST cancel via ` +
    `cancelAnimationFrame.\n` +
    `- Avoid heavy compute, audio, or 3D canvas. Plain DOM or inline SVG is best.\n` +
    `- The container is sized roughly 480x320 px. Lay things out within it.\n\n` +
    `Output ONLY the raw JavaScript module code, no markdown fence, no ` +
    `explanation, no leading or trailing prose.\n\n` +
    `Concept: ${concept}`
  );
}

/** Strip markdown fences and any leading prose Gemini sometimes prefixes. */
export function cleanJs(raw) {
  if (!raw) return "";
  let s = String(raw).trim();
  // Strip markdown fences the model adds despite instructions.
  s = s.replace(/^```[a-zA-Z0-9_-]*\s*\r?\n/, "");
  s = s.replace(/\r?\n```\s*$/, "");
  s = s.trim();
  // Some models prefix "Here is the module:" before the code. Drop anything
  // before the first `export` keyword as a defensive measure.
  const firstExport = s.indexOf("export ");
  if (firstExport > 0) {
    // Only trim the prefix if everything before it looks like prose (no `{`).
    const prefix = s.slice(0, firstExport);
    if (!prefix.includes("{") && !prefix.includes(";")) {
      s = s.slice(firstExport);
    }
  }
  return s.trim();
}

/** Returns true iff `code` exports an `init` function in any common shape. */
export function hasInitExport(code) {
  if (typeof code !== "string" || !code) return false;
  // Accept either `export function init(` or `export const init = ` /
  // `export const init=`.
  if (/export\s+function\s+init\s*\(/.test(code)) return true;
  if (/export\s+const\s+init\s*=\s*(async\s+)?function\s*\(/.test(code))
    return true;
  if (/export\s+const\s+init\s*=\s*(async\s+)?\(/.test(code)) return true; // arrow
  return false;
}

/**
 * Generate a single ES-module visualization for `paragraphText`, asking
 * Gemini twice if the first response fails the `init`-export contract.
 *
 * Throws on:
 *   - both attempts producing invalid output (missing `init` export)
 *   - the underlying Gemini call throwing on the second attempt too
 *
 * Returns the validated, cleaned JS source string.
 */
export async function generateVisualModule(
  genai,
  paragraphText,
  model = DEFAULT_VISUAL_MODEL,
) {
  if (!genai || !genai.models || typeof genai.models.generateContent !== "function") {
    throw new TypeError(
      "generateVisualModule: `genai` must be a GoogleGenAI instance with .models.generateContent",
    );
  }
  if (typeof paragraphText !== "string" || !paragraphText.trim()) {
    throw new TypeError(
      "generateVisualModule: `paragraphText` must be a non-empty string",
    );
  }

  const prompt = JS_PROMPT(paragraphText);

  const callOnce = async () => {
    const response = await genai.models.generateContent({
      model,
      contents: prompt,
    });
    return cleanJs(response?.text ?? "");
  };

  let code = "";
  let firstErr = null;
  try {
    code = await callOnce();
  } catch (err) {
    firstErr = err;
  }

  if (firstErr || !hasInitExport(code)) {
    // Retry once. If this throws or still fails, surface a useful error.
    try {
      code = await callOnce();
    } catch (err) {
      throw new Error(
        `generateVisualModule: Gemini call failed twice (first: ${
          firstErr?.message ?? "n/a"
        }; second: ${err?.message ?? err})`,
      );
    }
    if (!hasInitExport(code)) {
      throw new Error(
        "generateVisualModule: model output missing `export ... init(` after retry",
      );
    }
  }

  return code;
}
