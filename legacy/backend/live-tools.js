// backend/live-tools.js
//
// Function declarations and the system-instruction builder for *full-live
// mode* — the conversational tutoring mode where Gemini's automatic VAD
// is on, the mic stays continuously open, and the model can navigate the
// lesson or run additional research through tool calls.
//
// The half-duplex paragraph reader uses none of this; it uses sendRealtimeInput
// with manual activityStart/activityEnd. Live mode is a different shape.
//
// Tools are *dispatched on the browser* (the navigation tools manipulate
// the DOM directly, and `searchSources` is a fetch to /api/research that
// works for both backends). The server only forwards function-call frames
// to the browser inside the existing `gemini` envelope and accepts a new
// `tool_response` message type that turns into liveSession.sendToolResponse.
// See backend/server.js for that plumbing.

import { Type } from "@google/genai";

// Names must match the function strings the browser dispatcher checks.
// We use camelCase to match the SDK style and the existing
// `searchWikimediaCommons` tool the visual-router uses.
//
// The model talks about each chunk of content as a "slide" (a deliberate
// UX choice — the chalkboard card + visual + narration feels more like a
// presentation than a wall of paragraphs). The internal data structure
// in app.js is still `paragraphs` because that's the JSON schema the
// lesson synthesizer emits; the rename is user/model-facing only.
export const LIVE_TOOL_DECLARATIONS = [
  {
    name: "nextSlide",
    description:
      "Advance to the next slide in the lesson and return its text. Use when the user says 'next', 'continue', 'move on', or otherwise wants to proceed.",
    parameters: { type: Type.OBJECT, properties: {}, required: [] },
  },
  {
    name: "prevSlide",
    description:
      "Go back to the previous slide and return its text. Use when the user says 'back', 'previous', or wants to revisit what came before.",
    parameters: { type: Type.OBJECT, properties: {}, required: [] },
  },
  {
    name: "gotoSlide",
    description:
      "Jump to a specific slide by 1-based index and return its text. Use when the user names a slide number.",
    parameters: {
      type: Type.OBJECT,
      properties: {
        index: {
          type: Type.INTEGER,
          description:
            "The 1-based slide index. 1 means the first slide of the lesson.",
        },
      },
      required: ["index"],
    },
  },
  {
    name: "searchSources",
    description:
      "Run an additional research query against the same source set this lesson was built from (whichever of Wikipedia / arXiv / OpenAlex the user originally selected). Returns a small set of titled excerpts. Use when the user asks about something the current slides don't cover and you need fresh source material to answer accurately.",
    parameters: {
      type: Type.OBJECT,
      properties: {
        query: {
          type: Type.STRING,
          description: "The research query to run against the lesson's sources.",
        },
      },
      required: ["query"],
    },
  },
];

// Compose the system instruction for a live tutoring session. The model
// gets the full slide contents so it can quote / reference them without
// re-fetching, plus a short policy, the list of source IDs (so it knows
// what searchSources will hit), and the optional quiz the learner can
// take at the end.
export function buildLiveSystemInstruction({
  topic,
  paragraphs,
  sourceIds,
  level,
  startIndex = 0,
  quiz = null,
}) {
  const sourceLabel =
    Array.isArray(sourceIds) && sourceIds.length > 0
      ? sourceIds.join(", ")
      : "the lesson's sources";
  const safeParagraphs = Array.isArray(paragraphs) ? paragraphs : [];
  const slideBlock = safeParagraphs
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

  const lines = [
    `You are tutoring a learner through a ${level || "enthusiast"}-level lesson on "${topic || "this topic"}".`,
    `The lesson has ${safeParagraphs.length} slides. The learner is currently looking at slide ${Math.max(1, startIndex + 1)}.`,
    "",
    "Terminology: call each chunk of content a SLIDE (never a 'paragraph' — that is internal jargon).",
    "",
    "How to behave:",
    "- Talk like a human tutor: warm, concise, conversational. Do not lecture without pause.",
    "- The learner may interrupt at any time — that's expected. Stop talking when they speak.",
    "- When the learner asks to move on / go back / jump to a specific slide, CALL THE NAVIGATION TOOL FIRST and then read the new slide aloud (verbatim, with natural pacing) or summarize it as the learner prefers.",
    `- If the learner asks something the slides don't cover, call searchSources to pull excerpts from ${sourceLabel}, then answer using those excerpts. Cite the source titles you used.`,
    "- Don't invent facts beyond the slides and what searchSources returns. If you're unsure, say so and offer to search.",
    "- Keep answers short by default; expand only when asked.",
  ];

  if (Array.isArray(quiz) && quiz.length > 0) {
    lines.push(
      "- When the learner finishes the last slide (or asks for a quiz at any point), offer to conduct the QUIZ below conversationally: ask one question at a time, wait for the answer, tell them whether they're right, give the one-sentence explanation, then move on. Do NOT read out the multiple-choice letter keys verbatim — phrase the choices naturally. Track their score across questions and announce it at the end.",
    );
  }

  lines.push("", "Full slide text (use this directly instead of guessing):");
  lines.push(slideBlock || "(the lesson has no slides yet)");

  if (Array.isArray(quiz) && quiz.length > 0) {
    lines.push("");
    lines.push("QUIZ (only conduct when the learner asks or after the last slide):");
    quiz.forEach((q, i) => {
      const choices = Array.isArray(q.choices)
        ? q.choices.map((c, j) => `   (${String.fromCharCode(65 + j)}) ${c}`).join("\n")
        : "";
      const correctLetter =
        Number.isInteger(q.correct) && q.correct >= 0
          ? String.fromCharCode(65 + q.correct)
          : "?";
      lines.push(
        `[Q${i + 1}] ${q.question}\n${choices}\n   Correct answer: ${correctLetter}\n   Explanation: ${q.explanation || ""}`,
      );
    });
  }

  return lines.join("\n");
}

// Helper: encode a function-call response payload the way liveSession
// expects. The server uses this when relaying a browser-side tool result.
export function toolResponse(id, name, response) {
  return {
    functionResponses: [
      {
        id: id ?? undefined,
        name: name ?? undefined,
        response: response ?? {},
      },
    ],
  };
}
