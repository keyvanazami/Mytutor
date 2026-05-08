// scripts/generate-visuals.js
//
// One-shot generator: read `paragraphs.json`, ask gemini-2.5-flash to draw a
// black-and-white SVG diagram for each paragraph, save the result to
// `frontend/visuals/paragraph-NN.svg`. The frontend then just <img>-loads them.
//
// Run with: npm run gen-visuals
//
// Constraints (from project spec):
//   - GEMINI_API_KEY MUST come from env (.env via dotenv). Never hardcoded.
//   - Use the regular gemini-2.5-flash text model — NOT Imagen, NOT Gemini-Image.
//     SVG markup is generated as text, which is fine for a small diagram.
//   - Strip markdown fences if the model adds them despite the prompt.
//   - Validate output starts with `<svg`. Retry once on bad output, then warn.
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
const MODEL = "gemini-2.5-flash";

const API_KEY = process.env.GEMINI_API_KEY;
if (!API_KEY) {
  console.error(
    "[gen-visuals] GEMINI_API_KEY is not set. Add it to .env and re-run.",
  );
  process.exit(1);
}

const PROMPT_TEMPLATE = (concept) =>
  `You are creating a clear black-and-white SVG diagram (max 600x400 viewBox) ` +
  `that visually illustrates the following concept. Output only the raw SVG ` +
  `markup, no markdown fence, no explanation. Use simple shapes, labels in ` +
  `plain text, and arrows where helpful. Avoid raster images. ` +
  `Concept: ${concept}`;

// Strip ```svg ... ``` or ``` ... ``` fences the model sometimes adds even
// after being told not to. Also trim any prose before the first `<svg` and
// after the last `</svg>`.
function cleanSvg(raw) {
  if (!raw) return "";
  let s = String(raw).trim();

  // Drop a leading ```... fence (with optional language tag).
  s = s.replace(/^```[a-zA-Z0-9_-]*\s*\r?\n/, "");
  // Drop a trailing ``` fence.
  s = s.replace(/\r?\n```\s*$/, "");
  s = s.trim();

  // If there's prose before <svg, slice from the first <svg.
  const svgStart = s.indexOf("<svg");
  if (svgStart > 0) s = s.slice(svgStart);

  // If there's prose after </svg>, slice to the end of the last </svg>.
  const svgEnd = s.lastIndexOf("</svg>");
  if (svgEnd !== -1) s = s.slice(0, svgEnd + "</svg>".length);

  return s.trim();
}

function looksLikeSvg(s) {
  return typeof s === "string" && s.trim().startsWith("<svg") && s.includes("</svg>");
}

async function generateOne(ai, paragraphText) {
  const prompt = PROMPT_TEMPLATE(paragraphText);
  const response = await ai.models.generateContent({
    model: MODEL,
    contents: prompt,
  });
  const raw = response?.text ?? "";
  return cleanSvg(raw);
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

  let failures = 0;
  for (let i = 0; i < paragraphs.length; i++) {
    const idx = String(i).padStart(2, "0");
    const filename = `paragraph-${idx}.svg`;
    const outPath = path.join(OUT_DIR, filename);

    let svg = "";
    try {
      svg = await generateOne(ai, paragraphs[i]);
      if (!looksLikeSvg(svg)) {
        // Retry once.
        svg = await generateOne(ai, paragraphs[i]);
      }
    } catch (err) {
      console.error(`[gen-visuals] paragraph ${i + 1} request failed:`, err?.message ?? err);
      failures += 1;
      continue;
    }

    if (!looksLikeSvg(svg)) {
      console.warn(`[gen-visuals] x paragraph ${i + 1}: invalid output (skipping)`);
      failures += 1;
      continue;
    }

    await fs.writeFile(outPath, svg, "utf8");
    console.log(`[gen-visuals] ok paragraph ${i + 1}: ${Buffer.byteLength(svg, "utf8")} bytes -> ${path.relative(PROJECT_ROOT, outPath)}`);
  }

  if (failures > 0) {
    console.error(`[gen-visuals] ${failures} paragraph(s) failed.`);
    process.exit(2);
  }
  console.log(`[gen-visuals] done: ${paragraphs.length} SVGs written to ${path.relative(PROJECT_ROOT, OUT_DIR)}`);
}

main().catch((err) => {
  console.error("[gen-visuals] fatal:", err);
  process.exit(1);
});
