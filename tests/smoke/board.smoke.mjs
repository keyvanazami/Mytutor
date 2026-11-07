// Headless check of the board page (frontend/board.js), which has no
// unit tests of its own: the page loads without errors, the Courses and
// ⋯ menus open, and a fake session draws on the board, plays audio and
// answers only the tools the browser runs.
//
//   npm run test:smoke                 (starts the server itself)
//   SMOKE_URL=http://localhost:8888 npm run test:smoke
//
// Needs Playwright with Chromium (npx playwright install chromium);
// without it the check is skipped.
import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import { setTimeout as sleep } from "node:timers/promises";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  console.log("smoke: Playwright not installed, skipped");
  process.exit(0);
}

let server = null;
let base = process.env.SMOKE_URL;
if (!base) {
  const port = 3100 + Math.floor(Math.random() * 500);
  const python = process.env.PYTHON || (process.platform === "win32" ? "py" : ".venv/bin/python");
  server = spawn(python, ["-m", "python_backend"], {
    env: { ...process.env, PORT: String(port), GEMINI_API_KEY: process.env.GEMINI_API_KEY || "smoke", SSL_CERTFILE: "", SSL_KEYFILE: "" },
    stdio: "ignore",
  });
  base = `http://localhost:${port}`;
  for (let i = 0; i < 100; i++) {
    try {
      if ((await fetch(`${base}/healthz`)).ok) break;
    } catch {}
    await sleep(100);
  }
}

// A WebSocket the test drives: what the page sends is kept in
// window.__sent, and window.__server(msg) delivers a server message.
const FAKE_WS = () => {
  window.__sent = [];
  class FakeSocket extends EventTarget {
    constructor(url) {
      super();
      this.url = url;
      this.readyState = 0;
      window.__socket = this;
      setTimeout(() => {
        this.readyState = 1;
        this.onopen?.({});
        this.dispatchEvent(new Event("open"));
      }, 10);
    }
    send(raw) {
      window.__sent.push(JSON.parse(raw));
    }
    close() {
      this.readyState = 3;
      this.onclose?.({ code: 1000 });
    }
  }
  FakeSocket.OPEN = 1;
  window.WebSocket = FakeSocket;
  window.__server = (msg) => {
    const ev = new MessageEvent("message", { data: JSON.stringify(msg) });
    window.__socket.onmessage?.(ev);
    window.__socket.dispatchEvent(ev);
  };
};

const browser = await chromium.launch({
  args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"],
});
let failed = false;
try {
  const page = await browser.newPage();
  await page.context().grantPermissions(["microphone", "camera"], { origin: base });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400 && r.url().startsWith(base)) errors.push(`${r.status()} ${r.url()}`);
  });
  await page.addInitScript(FAKE_WS);
  await page.goto(base + "/", { waitUntil: "load" });

  // Courses before Start: the picker comes from /api/practice/catalog.
  await page.click("#courses-btn");
  await page.waitForSelector("#board-content .practice-tile", { timeout: 5000 });
  // The learner chip shows who is learning; its menu lists them.
  await page.waitForSelector("#learner-btn:not([hidden])", { timeout: 5000 });
  await page.click("#learner-btn");
  await page.waitForSelector("#learner-menu [data-learner]", { timeout: 5000 });
  assert.ok(await page.$("#learner-menu a[href='/parent.html#learners']"), "no Manage learners link");
  await page.click("#learner-menu [data-learner]");
  // The ⋯ menu opens.
  await page.click("#more-btn");
  assert.equal(await page.getAttribute("#more-btn", "aria-expanded"), "true");
  await page.click("#more-btn");

  // Start a session and open it from the "server".
  await page.click("#start-btn");
  await page.waitForFunction(() => window.__socket);
  assert.match(await page.evaluate(() => window.__socket.url), /[?&]learner=[0-9a-f]{8}/);
  await page.evaluate(() => window.__server({ type: "live_open", mode: "tutor", provider: "gemini", tools: [] }));
  await page.waitForFunction(() => window.__sent.some((m) => m.type === "audio_chunk") || document.body.innerText.includes("mic"), null, { timeout: 5000 }).catch(() => {});

  // The model writes on the board: drawn here, answered with tool_response.
  await page.evaluate(() =>
    window.__server({
      type: "gemini",
      payload: { toolCall: { functionCalls: [{ id: "b1", name: "showOnBoard", args: { kind: "text", content: "Solve $2x + 3 = 11$" } }] } },
    }),
  );
  await page.waitForFunction(() => document.querySelector("#board-content")?.innerText.includes("Solve"), null, { timeout: 5000 });
  // It is chalk-written: glyphs start hidden behind a moving chalk stick,
  // then all show within the cap (chalk-write.js).
  assert.ok(await page.$("#board-content .chalk-stick"), "no chalk stick while writing");
  await page.waitForFunction(() => !document.querySelector("#board-content .chalk-pending"), null, { timeout: 3000 });
  // A server-run tool: only noted, never sent back (step 6).
  await page.evaluate(() =>
    window.__server({
      type: "gemini",
      payload: { toolCall: { functionCalls: [{ id: "p1", name: "showPracticeMenu", args: {} }] } },
    }),
  );
  // Tutor audio plays without errors.
  const pcm = Buffer.alloc(4800).toString("base64");
  await page.evaluate((data) => window.__server({ type: "gemini", payload: { serverContent: { modelTurn: { parts: [{ inlineData: { mimeType: "audio/pcm;rate=24000", data } }] } } } }), pcm);
  await page.evaluate(() => window.__server({ type: "practice_board", board: { kind: "text", content: "Practice menu" } }));
  await sleep(300);

  const sent = await page.evaluate(() => window.__sent);
  const answered = sent.filter((m) => m.type === "tool_response").map((m) => m.id);
  assert.deepEqual(answered, ["b1"], `tool responses sent: ${JSON.stringify(answered)}`);
  assert.ok(!sent.some((m) => m.type === "practice_request" || m.type === "animation_request"), "server tools were sent back");
  assert.deepEqual(errors, [], `page errors: ${errors.join("; ")}`);
  console.log("smoke: board page ok");
} catch (err) {
  failed = true;
  console.error("smoke: FAILED", err?.message ?? err);
} finally {
  await browser.close();
  server?.kill();
}
process.exit(failed ? 1 : 0);
