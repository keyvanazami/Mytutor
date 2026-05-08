// scripts/generate-visuals.js
//
// One-shot generator: read `paragraphs.json`, ask Gemini's image-preview
// model to produce a real raster diagram for each paragraph, save the
// result to `frontend/visuals/paragraph-NN.png`. The frontend just
// <img>-loads them.
//
// Run with: npm run gen-visuals
//
// Constraints:
//   - GEMINI_API_KEY MUST come from env (.env via dotenv). Never hardcoded.
//   - Default model is gemini-3.1-flash-image-preview (raster output);
//     swap via GEMINI_VISUAL_MODEL env var if you want a different one.
//     If you set a non-image model (e.g. gemini-3.1-flash-lite), set
//     GEMINI_VISUAL_FORMAT=svg too — see SVG_MODE below.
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

// Configurable. Default = the image-preview model so we get real rasters.
const MODEL = process.env.GEMINI_VISUAL_MODEL || "gemini-3.1-flash-image-preview";

// SVG_MODE: when truthy, treat the model output as SVG markup (legacy path).
// Auto-detected from the model name unless overridden via GEMINI_VISUAL_FORMAT.
const SVG_MODE = (() => {
  const fmt = (process.env.GEMINI_VISUAL_FORMAT || "").toLowerCase();
  if (fmt === "svg") return true;
  if (fmt === "image" || fmt === "png" || fmt === "jpeg") return false;
  // Heuristic: image models contain "-image-" in their name.
  return !MODEL.includes("-image-");
})();

const API_KEY = process.env.GEMINI_API_KEY;
if (!API_KEY) {
  console.error(
    "[gen-visuals] GEMINI_API_KEY is not set. Add it to .env and re-run.",
  );
  process.exit(1);
}

// ---------- Prompts ----------
const SVG_PROMPT = (concept) =>
  `You are creating a clear black-and-white SVG diagram (max 600x400 viewBox) ` +
  `that visually illustrates the following concept. Output only the raw SVG ` +
  `markup, no markdown fence, no explanation. Use simple shapes, labels in ` +
  `plain text, and arrows where helpful. Avoid raster images. ` +
  `Concept: ${concept}`;

const IMAGE_PROMPT = (concept) =>
  `Generate a single technical diagram in a minimalist editorial style ` +
  `that illustrates this concept: ${concept}\n\n` +
  `Style: clean line art on a near-white background, geometric shapes, ` +
  `subtle accent color, sparse text labels, arrows where helpful, ` +
  `educational and textbook-like. 16:9 framing. No photorealism, no people, ` +
  `no logos, no watermark. Crisp legible labels.`;

// ---------- SVG helpers (legacy path) ----------
function cleanSvg(raw) {
  if (!raw) return "";
  let s = String(raw).trim();
  s = s.replace(/^```[a-zA-Z0-9_-]*\s*\r?\n/, "");
  s = s.replace(/\r?\n```\s*$/, "");
  s = s.trim();
  const svgStart = s.indexOf("<svg");
  if (svgStart > 0) s = s.slice(svgStart);
  const svgEnd = s.lastIndexOf("</svg>");
  if (svgEnd !== -1) s = s.slice(0, svgEnd + "</svg>".length);
  return s.trim();
}
function looksLikeSvg(s) {
  return typeof s === "string" && s.trim().startsWith("<svg") && s.includes("</svg>");
}

// ---------- Image helpers (new path) ----------
function extractImage(response) {
  // The image-preview model returns image bytes inside one of the candidate
  // parts as inlineData { mimeType: "image/png" | "image/jpeg", data: <b64> }.
  const candidates = response?.candidates ?? [];
  for (const c of candidates) {
    const parts = c?.content?.parts ?? [];
    for (const p of parts) {
      const data = p?.inlineData?.data ?? p?.inline_data?.data;
      const mime = p?.inlineData?.mimeType ?? p?.inline_data?.mime_type ?? "image/png";
      if (data) return { mime, buffer: Buffer.from(data, "base64") };
    }
  }
  return null;
}
function extFromMime(mime) {
  if (!mime) return "png";
  if (mime.includes("jpeg") || mime.includes("jpg")) return "jpg";
  if (mime.includes("webp")) return "webp";
  return "png";
}

// ---------- Generation ----------
async function generateOne(ai, paragraphText) {
  if (SVG_MODE) {
    const prompt = SVG_PROMPT(paragraphText);
    const response = await ai.models.generateContent({
      model: MODEL,
      contents: prompt,
    });
    return { kind: "svg", svg: cleanSvg(response?.text ?? "") };
  }
  // Image path.
  const prompt = IMAGE_PROMPT(paragraphText);
  const response = await ai.models.generateContent({
    model: MODEL,
    contents: prompt,
    config: { responseModalities: ["IMAGE"] },
  });
  const img = extractImage(response);
  if (!img) {
    return { kind: "image", buffer: null, mime: null };
  }
  return { kind: "image", buffer: img.buffer, mime: img.mime };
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

  console.log(`[gen-visuals] model=${MODEL}  svgMode=${SVG_MODE}`);

  let failures = 0;
  // Track which extension each paragraph index ended up with so the
  // frontend can resolve the file. We write a small index.json.
  const indexEntries = [];

  for (let i = 0; i < paragraphs.length; i++) {
    const idx = String(i).padStart(2, "0");

    let result;
    try {
      result = await generateOne(ai, paragraphs[i]);
      if (!result || (result.kind === "svg" && !looksLikeSvg(result.svg)) || (result.kind === "image" && !result.buffer)) {
        // Retry once.
        result = await generateOne(ai, paragraphs[i]);
      }
    } catch (err) {
      console.error(`[gen-visuals] paragraph ${i + 1} request failed:`, err?.message ?? err);
      failures += 1;
      continue;
    }

    if (result.kind === "svg") {
      if (!looksLikeSvg(result.svg)) {
        console.warn(`[gen-visuals] x paragraph ${i + 1}: invalid SVG (skipping)`);
        failures += 1;
        continue;
      }
      const filename = `paragraph-${idx}.svg`;
      const outPath = path.join(OUT_DIR, filename);
      await fs.writeFile(outPath, result.svg, "utf8");
      indexEntries.push({ index: i, file: filename });
      console.log(`[gen-visuals] ok paragraph ${i + 1}: ${Buffer.byteLength(result.svg, "utf8")} bytes -> ${path.relative(PROJECT_ROOT, outPath)}`);
    } else {
      if (!result.buffer) {
        console.warn(`[gen-visuals] x paragraph ${i + 1}: no image bytes in response (skipping)`);
        failures += 1;
        continue;
      }
      const ext = extFromMime(result.mime);
      const filename = `paragraph-${idx}.${ext}`;
      const outPath = path.join(OUT_DIR, filename);
      await fs.writeFile(outPath, result.buffer);
      indexEntries.push({ index: i, file: filename });
      console.log(`[gen-visuals] ok paragraph ${i + 1}: ${result.buffer.length} bytes -> ${path.relative(PROJECT_ROOT, outPath)} (${result.mime})`);
    }
  }

  // Only write the manifest if at least one visual was generated successfully.
  // This avoids leaving an empty/broken index.json when (e.g.) every request
  // hit the rate limiter — the existing on-disk visuals from a prior run
  // should keep working until a successful re-run replaces them.
  if (indexEntries.length > 0) {
    await fs.writeFile(
      path.join(OUT_DIR, "index.json"),
      JSON.stringify({ generatedBy: MODEL, entries: indexEntries }, null, 2),
      "utf8",
    );
  }

  if (failures > 0) {
    console.error(`[gen-visuals] ${failures} paragraph(s) failed.`);
    process.exit(2);
  }
  console.log(`[gen-visuals] done: ${paragraphs.length} visual(s) written to ${path.relative(PROJECT_ROOT, OUT_DIR)}`);
}

main().catch((err) => {
  console.error("[gen-visuals] fatal:", err);
  process.exit(1);
});
