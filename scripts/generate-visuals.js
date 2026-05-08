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
//
// Prompt + cleanup + init-export validation live in
// `backend/visual-generator.js` so the dynamic lesson builder in
// `backend/server.js` reuses the exact same contract.

import "dotenv/config";
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { GoogleGenAI } from "@google/genai";
import {
  generateVisualModule,
  hasInitExport,
  DEFAULT_VISUAL_MODEL,
} from "../backend/visual-generator.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, "..");
const PARAGRAPHS_PATH = path.join(PROJECT_ROOT, "paragraphs.json");
const OUT_DIR = path.join(PROJECT_ROOT, "frontend", "visuals");

const MODEL = DEFAULT_VISUAL_MODEL;

const API_KEY = process.env.GEMINI_API_KEY;
if (!API_KEY) {
  console.error(
    "[gen-visuals] GEMINI_API_KEY is not set. Add it to .env and re-run.",
  );
  process.exit(1);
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
      code = await generateVisualModule(ai, paragraphs[i], MODEL);
    } catch (err) {
      console.error(
        `[gen-visuals] paragraph ${i + 1} request failed:`,
        err?.message ?? err,
      );
      failures += 1;
      continue;
    }

    if (!hasInitExport(code)) {
      // generateVisualModule already retries internally and throws on
      // failure, so this branch is mostly defensive — but keep the
      // user-friendly skip behavior.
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
