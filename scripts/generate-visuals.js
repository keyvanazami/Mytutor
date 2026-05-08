// scripts/generate-visuals.js
//
// One-shot generator: read `paragraphs.json`, ask Gemini's text model to
// produce an interactive vanilla-JS ES module per paragraph, save the
// result to `frontend/visuals/paragraph-NN.js`. The frontend dynamically
// imports each module and calls its exported `init(container)` function.
//
// Run with: npm run gen-visuals
//
// Constraints:
//   - GEMINI_API_KEY MUST come from env (.env via dotenv). Never hardcoded.
//   - Default model is gemini-3.1-flash-lite (text generation, not image —
//     we want JS code, not pixels). Override via GEMINI_VISUAL_MODEL.
//   - Print one summary line per paragraph.

import "dotenv/config";
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { GoogleGenAI } from "@google/genai";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, "..");
const PARAGRAPHS_PATH = path.join(PROJECT_ROOT, "paragraphs.json");
const OUT_DIR = path.join(PROJECT_ROOT, "frontend", "visuals");

// Default = a fast text model. We are generating JS source, not images.
const MODEL = process.env.GEMINI_VISUAL_MODEL || "gemini-3.1-flash-lite";

const API_KEY = process.env.GEMINI_API_KEY;
if (!API_KEY) {
  console.error(
    "[gen-visuals] GEMINI_API_KEY is not set. Add it to .env and re-run.",
  );
  process.exit(1);
}

// ---------- Prompt ----------
const JS_PROMPT = (concept) =>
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
  `Concept: ${concept}`;

// ---------- Helpers ----------
function cleanJs(raw) {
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

function hasInitExport(code) {
  if (typeof code !== "string" || !code) return false;
  // Accept either `export function init(` or `export const init = ` /
  // `export const init=`.
  if (/export\s+function\s+init\s*\(/.test(code)) return true;
  if (/export\s+const\s+init\s*=\s*(async\s+)?function\s*\(/.test(code)) return true;
  if (/export\s+const\s+init\s*=\s*(async\s+)?\(/.test(code)) return true; // arrow
  return false;
}

// ---------- Generation ----------
async function generateOne(ai, paragraphText) {
  const prompt = JS_PROMPT(paragraphText);
  const response = await ai.models.generateContent({
    model: MODEL,
    contents: prompt,
  });
  return cleanJs(response?.text ?? "");
}

async function main() {
  const raw = await fs.readFile(PARAGRAPHS_PATH, "utf8");
  const data = JSON.parse(raw);
  const paragraphs = data.paragraphs || [];
  if (!paragraphs.length) {
    console.error("[gen-visuals] No paragraphs found in paragraphs.json");
    process.exit(1);
  }

  await fs.mkdir(OUT_DIR, { recursive: true });

  const ai = new GoogleGenAI({ apiKey: API_KEY });

  console.log(`[gen-visuals] model=${MODEL}`);

  let failures = 0;

  for (let i = 0; i < paragraphs.length; i++) {
    const idx = String(i).padStart(2, "0");
    const filename = `paragraph-${idx}.js`;
    const outPath = path.join(OUT_DIR, filename);

    let code = "";
    try {
      code = await generateOne(ai, paragraphs[i]);
      if (!hasInitExport(code)) {
        // Retry once.
        code = await generateOne(ai, paragraphs[i]);
      }
    } catch (err) {
      console.error(
        `[gen-visuals] paragraph ${i + 1} request failed:`,
        err?.message ?? err,
      );
      failures += 1;
      continue;
    }

    if (!hasInitExport(code)) {
      console.warn(
        `[gen-visuals] x paragraph ${i + 1}: missing 'export function init' (model=${MODEL}, skipping)`,
      );
      failures += 1;
      continue;
    }

    await fs.writeFile(outPath, code, "utf8");
    const bytes = Buffer.byteLength(code, "utf8");
    console.log(
      `[gen-visuals] ok paragraph ${i + 1}: ${bytes} bytes -> ${path.relative(
        PROJECT_ROOT,
        outPath,
      )} (model=${MODEL})`,
    );
  }

  if (failures > 0) {
    console.error(`[gen-visuals] ${failures} paragraph(s) failed.`);
    process.exit(2);
  }
  console.log(
    `[gen-visuals] done: ${paragraphs.length} module(s) written to ${path.relative(
      PROJECT_ROOT,
      OUT_DIR,
    )}`,
  );
}

main().catch((err) => {
  console.error("[gen-visuals] fatal:", err);
  process.exit(1);
});
