// tests/tool-calls.test.js

import { test } from "node:test";
import assert from "node:assert/strict";
import { extractToolCalls } from "../frontend/tool-calls.js";

test("extractToolCalls returns [] for non-toolCall frames", () => {
  assert.deepEqual(extractToolCalls(null), []);
  assert.deepEqual(extractToolCalls({}), []);
  assert.deepEqual(extractToolCalls({ serverContent: { modelTurn: { parts: [] } } }), []);
});

test("extractToolCalls normalizes id/name/args from toolCall.functionCalls", () => {
  const payload = {
    toolCall: {
      functionCalls: [
        { id: "a1", name: "nextSlide", args: {} },
        { id: "a2", name: "gotoSlide", args: { index: 3 } },
      ],
    },
  };
  const calls = extractToolCalls(payload);
  assert.equal(calls.length, 2);
  assert.equal(calls[0].name, "nextSlide");
  assert.equal(calls[1].args.index, 3);
});

test("extractToolCalls falls back to `arguments` if `args` is missing", () => {
  const payload = {
    toolCall: {
      functionCalls: [{ id: "x", name: "gotoSlide", arguments: { index: 2 } }],
    },
  };
  const calls = extractToolCalls(payload);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].args.index, 2);
});

test("extractToolCalls skips entries with no name", () => {
  const payload = {
    toolCall: {
      functionCalls: [
        { id: "a", args: {} },
        { id: "b", name: "nextSlide" },
      ],
    },
  };
  const calls = extractToolCalls(payload);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].name, "nextSlide");
});
