#!/usr/bin/env node
// Launcher for the Python backend. Exists so `npm start` works
// cross-platform without picking between `py` (Windows) and
// `python3` (mac/linux) in package.json scripts. Inherits the
// parent env so `.env` works, and forwards stdout/stderr/exit
// code 1:1 — useful for `time npm start`, CI logs, etc.
//
// The JS backend is archived under legacy/backend/. If you really
// need to compare backends, run it manually:
//   node legacy/backend/server.js
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const cmd = process.platform === "win32" ? "py" : "python3";
const args = ["-m", "python_backend"];

console.log(`[start] ${cmd} ${args.join(" ")}`);
const child = spawn(cmd, args, {
  cwd: __dirname,
  stdio: "inherit",
  env: process.env,
});
child.on("exit", (code, signal) => {
  if (signal) process.kill(process.pid, signal);
  else process.exit(code ?? 0);
});
child.on("error", (err) => {
  console.error(`[start] failed to spawn "${cmd}": ${err.message}`);
  console.error(
    "[start] is Python installed? Try: py --version  (Windows) or python3 --version  (mac/linux)",
  );
  console.error(
    "[start] dependencies: pip install -r python_backend/requirements.txt",
  );
  process.exit(1);
});
