// frontend/tool-calls.js
//
// Function calls in a live-model frame (Gemini shape; OpenAI Realtime is
// adapted to it on the server, python_backend/openai_realtime.py).

// Pull every function call out of a single Gemini server frame. The SDK
// puts them under `toolCall.functionCalls`, with each entry shaped:
//   { id, name, args }
// We defensively look in `args` first and fall back to `arguments` if a
// future SDK revision swaps the field name.
export function extractToolCalls(payload) {
  const calls = payload?.toolCall?.functionCalls;
  if (!Array.isArray(calls)) return [];
  const out = [];
  for (const c of calls) {
    if (!c || typeof c.name !== "string") continue;
    const args =
      c.args && typeof c.args === "object"
        ? c.args
        : c.arguments && typeof c.arguments === "object"
          ? c.arguments
          : {};
    out.push({ id: c.id ?? null, name: c.name, args });
  }
  return out;
}
