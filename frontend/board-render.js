// frontend/board-render.js
//
// Blackboard content for the tutor's showOnBoard / clearBoard tools, and
// the Manim videos explainWithAnimation draws (kind "video", board only:
// the model can't pick it in showOnBoard).
// normalizeBoardArgs, animationBoard, mathSource and svgSrcdoc are pure
// (unit tested); renderBoard touches the DOM.
//
// Model-written SVG goes into a sandboxed iframe with no allow-scripts,
// so SMIL / CSS animation plays but nothing in it can run code or reach
// the page.

export const BOARD_TOOL_NAMES = Object.freeze(new Set(["showOnBoard", "clearBoard"]));
export const BOARD_KINDS = Object.freeze(["text", "math", "svg"]);
const MAX_CONTENT = 60000;

// Validate tool args. Returns { ok: true, kind, content, caption } or
// { ok: false, error } (the error goes back to the model).
export function normalizeBoardArgs(args) {
  const kind = String(args?.kind ?? "").toLowerCase();
  if (!BOARD_KINDS.includes(kind)) {
    return { ok: false, error: `kind must be one of ${BOARD_KINDS.join(", ")}` };
  }
  const content = String(args?.content ?? "").trim();
  if (!content) return { ok: false, error: "content is empty" };
  if (content.length > MAX_CONTENT) return { ok: false, error: "content is too long" };
  if (kind === "svg" && !/^<svg[\s>]/i.test(content.replace(/^<\?xml[^>]*>\s*/i, ""))) {
    return { ok: false, error: "svg content must be a single <svg> element" };
  }
  const caption = args?.caption == null ? "" : String(args.caption).trim().slice(0, 300);
  return { ok: true, kind, content, caption };
}

// Board for a finished animation (server "animation_ready"), or null if
// the URL isn't one of ours.
const ANIMATION_URL = /^\/api\/animations\/[0-9a-f]{16}\.mp4$/;
export function animationBoard(msg) {
  const src = String(msg?.url ?? "");
  if (!ANIMATION_URL.test(src)) return null;
  return { kind: "video", src, caption: String(msg?.concept ?? "").trim().slice(0, 300) };
}

// KaTeX ignores \\ in display mode unless it sits inside an environment,
// so multi-line math (as the tool description invites) gets wrapped.
export function mathSource(latex) {
  if (latex.includes("\\\\") && !latex.includes("\\begin{")) {
    return `\\begin{gathered}${latex}\\end{gathered}`;
  }
  return latex;
}

// Full HTML document for the sandboxed SVG iframe: SVG scaled to fit,
// chalkboard-transparent background.
export function svgSrcdoc(svg) {
  return (
    "<!doctype html><html><head><meta charset='utf-8'><style>" +
    "html,body{margin:0;height:100%;background:transparent;overflow:hidden}" +
    "body{display:flex;align-items:center;justify-content:center;color:#f3f1e7}" +
    "svg{max-width:100%;max-height:100%;width:100%;height:100%}" +
    "</style></head><body>" +
    svg +
    "</body></html>"
  );
}

export function renderBoard(container, board, { katex } = {}) {
  // Re-create the node so the fade-in animation replays.
  const next = container.cloneNode(false);
  if (board) {
    if (board.kind === "text") {
      const p = document.createElement("p");
      p.className = "board-text";
      p.textContent = board.content;
      next.appendChild(p);
    } else if (board.kind === "math") {
      const div = document.createElement("div");
      div.className = "board-math";
      if (katex) {
        div.innerHTML = katex.renderToString(mathSource(board.content), {
          displayMode: true,
          throwOnError: false,
          trust: false,
        });
      } else {
        div.classList.add("board-text");
        div.textContent = board.content;
      }
      next.appendChild(div);
    } else if (board.kind === "svg") {
      const frame = document.createElement("iframe");
      frame.className = "board-svg";
      frame.setAttribute("sandbox", "");
      frame.setAttribute("title", board.caption || "Tutor drawing");
      frame.srcdoc = svgSrcdoc(board.content);
      next.appendChild(frame);
    } else if (board.kind === "video") {
      // Muted + playsinline so iPad Safari autoplays it in place.
      const video = document.createElement("video");
      video.className = "board-video";
      video.muted = true;
      video.autoplay = true;
      video.playsInline = true;
      video.controls = true;
      video.setAttribute("playsinline", "");
      video.src = board.src;
      next.appendChild(video);
    }
    if (board.caption) {
      const cap = document.createElement("p");
      cap.className = "board-caption";
      cap.textContent = board.caption;
      next.appendChild(cap);
    }
  }
  container.replaceWith(next);
  return next;
}
