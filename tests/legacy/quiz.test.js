// Tests for the quiz prompt + extractor in legacy/backend/lesson.js.
// Pure functions over strings/objects — no Gemini calls. Archived
// alongside the JS backend; opt in via `npm run test:legacy`.

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  buildQuizPrompt,
  extractQuiz,
  extractJsonObject,
  synthesizeQuiz,
} from "../../legacy/backend/lesson.js";

const sampleParagraphs = [
  { text: "Photosynthesis converts light energy into chemical energy stored in glucose.", bullets: [] },
  { text: "Chlorophyll absorbs red and blue wavelengths and reflects green.", bullets: [] },
  { text: "The light-dependent reactions happen in the thylakoid membranes.", bullets: [] },
  { text: "The Calvin cycle fixes CO2 into sugars in the stroma.", bullets: [] },
  { text: "Net products are glucose and oxygen, with water as the electron source.", bullets: [] },
];

test("buildQuizPrompt embeds slides as numbered Slide blocks", () => {
  const prompt = buildQuizPrompt("Photosynthesis", sampleParagraphs, { level: "enthusiast", count: 4 });
  assert.match(prompt, /Photosynthesis/);
  assert.match(prompt, /\[Slide 1\]/);
  assert.match(prompt, /\[Slide 5\]/);
  // Includes the schema instruction.
  assert.match(prompt, /4-choice questions/);
  assert.match(prompt, /"correct": 0/);
});

test("buildQuizPrompt accepts bare-string paragraphs (legacy shape)", () => {
  const prompt = buildQuizPrompt("Topic", ["first", "second"]);
  assert.match(prompt, /\[Slide 1\] first/);
  assert.match(prompt, /\[Slide 2\] second/);
});

test("extractQuiz accepts a well-formed 4-question payload", () => {
  const parsed = {
    quiz: [
      { question: "Q1?", choices: ["a", "b", "c", "d"], correct: 0, explanation: "x" },
      { question: "Q2?", choices: ["w", "x", "y", "z"], correct: 2, explanation: "y" },
      { question: "Q3?", choices: ["1", "2", "3", "4"], correct: 3, explanation: "z" },
      { question: "Q4?", choices: ["p", "q", "r", "s"], correct: 1, explanation: "k" },
    ],
  };
  const q = extractQuiz(parsed);
  assert.equal(q.length, 4);
  assert.equal(q[0].question, "Q1?");
  assert.equal(q[1].correct, 2);
});

test("extractQuiz drops items with wrong choice count", () => {
  const parsed = {
    quiz: [
      { question: "Q1?", choices: ["a", "b", "c", "d"], correct: 0, explanation: "x" },
      { question: "Q2?", choices: ["only-three", "choices", "here"], correct: 0, explanation: "x" },
      { question: "Q3?", choices: ["1", "2", "3", "4"], correct: 3, explanation: "z" },
    ],
  };
  const q = extractQuiz(parsed);
  assert.equal(q.length, 2);
  assert.equal(q[0].question, "Q1?");
  assert.equal(q[1].question, "Q3?");
});

test("extractQuiz drops items with out-of-range correct index", () => {
  const parsed = {
    quiz: [
      { question: "OK", choices: ["a", "b", "c", "d"], correct: 5, explanation: "x" },
      { question: "OK", choices: ["a", "b", "c", "d"], correct: -1, explanation: "x" },
      { question: "OK", choices: ["a", "b", "c", "d"], correct: 2, explanation: "x" },
    ],
  };
  const q = extractQuiz(parsed);
  assert.equal(q.length, 1);
  assert.equal(q[0].correct, 2);
});

test("extractQuiz drops items missing a question string", () => {
  const parsed = {
    quiz: [
      { choices: ["a", "b", "c", "d"], correct: 0, explanation: "" },
      { question: "  ", choices: ["a", "b", "c", "d"], correct: 0, explanation: "" },
      { question: "valid", choices: ["a", "b", "c", "d"], correct: 0, explanation: "" },
    ],
  };
  const q = extractQuiz(parsed);
  assert.equal(q.length, 1);
  assert.equal(q[0].question, "valid");
});

test("extractQuiz returns null when nothing parses", () => {
  assert.equal(extractQuiz(null), null);
  assert.equal(extractQuiz({}), null);
  assert.equal(extractQuiz({ quiz: [{ broken: true }] }), null);
});

test("extractQuiz caps to `count`", () => {
  const arr = [];
  for (let i = 0; i < 10; i += 1) {
    arr.push({ question: `q${i}`, choices: ["a", "b", "c", "d"], correct: 0, explanation: "" });
  }
  const q = extractQuiz({ quiz: arr }, { count: 3 });
  assert.equal(q.length, 3);
});

test("extractQuiz tolerates the `questions` key (loose synonym)", () => {
  const parsed = {
    questions: [
      { question: "Q", choices: ["a", "b", "c", "d"], correct: 0, explanation: "" },
    ],
  };
  const q = extractQuiz(parsed);
  assert.equal(q.length, 1);
});

test("synthesizeQuiz returns null on empty paragraphs without calling the model", async () => {
  const stub = {
    models: {
      generateContent: () => {
        throw new Error("should not be called");
      },
    },
  };
  assert.equal(await synthesizeQuiz(stub, "Topic", []), null);
  assert.equal(await synthesizeQuiz(stub, "Topic", null), null);
});

test("synthesizeQuiz retries once on JSON-parse failure, then gives up", async () => {
  let calls = 0;
  const stub = {
    models: {
      generateContent: async () => {
        calls += 1;
        return { text: "not json at all" };
      },
    },
  };
  const result = await synthesizeQuiz(stub, "Topic", sampleParagraphs);
  assert.equal(result, null);
  assert.equal(calls, 2);
});

test("synthesizeQuiz returns the parsed quiz on a clean first attempt", async () => {
  const goodPayload = {
    quiz: [
      { question: "q1", choices: ["a", "b", "c", "d"], correct: 0, explanation: "x" },
      { question: "q2", choices: ["a", "b", "c", "d"], correct: 1, explanation: "y" },
    ],
  };
  const stub = {
    models: {
      generateContent: async () => ({ text: JSON.stringify(goodPayload) }),
    },
  };
  const result = await synthesizeQuiz(stub, "Topic", sampleParagraphs);
  assert.equal(result.length, 2);
  assert.equal(result[0].question, "q1");
});

test("extractJsonObject handles markdown-fenced quiz JSON", () => {
  const raw = "```json\n{\"quiz\":[{\"question\":\"q\",\"choices\":[\"a\",\"b\",\"c\",\"d\"],\"correct\":1,\"explanation\":\"e\"}]}\n```";
  const parsed = extractJsonObject(raw);
  const q = extractQuiz(parsed);
  assert.equal(q.length, 1);
  assert.equal(q[0].correct, 1);
});
