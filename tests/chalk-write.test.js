// Tests for frontend/chalk-write.js: settings and timing (the DOM part
// is covered by the board smoke test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { CHALK_DEFAULTS, chalkDuration, chalkSettings } from "../frontend/chalk-write.js";

const store = (o) => ({ getItem: (k) => (k in o ? o[k] : null) });

test("chalk is on by default and off with reduced motion", () => {
  assert.equal(chalkSettings("", store({})).on, true);
  assert.equal(chalkSettings("", store({}), { reducedMotion: true }).on, false);
  assert.equal(chalkSettings("", null).maxMs, CHALK_DEFAULTS.maxMs);
});

test("URL param wins over localStorage", () => {
  assert.equal(chalkSettings("?chalk=0", store({ "mytutor.chalk": "1" })).on, false);
  assert.equal(chalkSettings("?chalk=on", store({ "mytutor.chalk": "0" })).on, true);
  assert.equal(chalkSettings("", store({ "mytutor.chalk": "off" })).on, false);
  assert.equal(chalkSettings("?chalk=1", store({}), { reducedMotion: true }).on, true);
});

test("chalkMs caps the write and bad values fall back", () => {
  assert.equal(chalkSettings("?chalkMs=900", null).maxMs, 900);
  assert.equal(chalkSettings("", store({ "mytutor.chalkMs": "500" })).maxMs, 500);
  assert.equal(chalkSettings("?chalkMs=abc", null).maxMs, CHALK_DEFAULTS.maxMs);
  assert.equal(chalkSettings("?chalkMs=100", null).minMs, 100);
  assert.equal(chalkSettings("", { getItem() { throw new Error("blocked"); } }).on, true);
});

test("duration grows with length but stays within min and max", () => {
  assert.equal(chalkDuration(0), 0);
  assert.equal(chalkDuration(2), CHALK_DEFAULTS.minMs);
  assert.equal(chalkDuration(20), 20 * CHALK_DEFAULTS.msPerUnit);
  assert.equal(chalkDuration(5000), CHALK_DEFAULTS.maxMs);
});
