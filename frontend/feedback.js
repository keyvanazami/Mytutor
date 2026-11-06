// Feedback button: a faint "✎" in the corner of the board and of the
// "Your page" pane. Tapping it takes a picture of that pane straight away
// (before the note box covers it), asks for a short note and sends both,
// with what the app knew at that moment, to POST /api/feedback. The
// server keeps each one in data/feedback/<id>/ as raw material for
// future training and prompt tuning (python_backend/feedback_store.py).
//
// The board's picture is drawn by the browser from the page itself
// (html-to-image 1.11.13, MIT, kept in frontend/vendor/ so it works
// offline; loaded on the first tap). The page pane also sends its images directly:
// the straightened page as shown, the plain camera view, and the last
// photo the tutor got.

const LIB_URL = "/vendor/html-to-image.min.js";
const SHOT_TIMEOUT_MS = 10_000;
const JPEG_QUALITY = 0.85;
export const TRANSCRIPT_TURNS = 12;
export const EVENT_LINES = 25;

// The last `n` transcript entries ({ who, text }), joining nothing:
// pushTranscript already merges a speaker's streamed words into one line.
export function recentTranscript(entries, n = TRANSCRIPT_TURNS) {
  return entries
    .filter((e) => e && typeof e.text === "string" && e.text.trim())
    .slice(-n)
    .map((e) => ({ who: e.who || "?", text: e.text.trim() }));
}

// Tool calls and their outcomes, as the transcript shows them ("tool" lines).
export function toolLines(entries, n = TRANSCRIPT_TURNS) {
  return recentTranscript(entries.filter((e) => e?.who === "tool"), n).map((e) => e.text);
}

// The newest page reading the transcript holds ("page read:\n…").
export function latestPageReading(entries) {
  for (let i = entries.length - 1; i >= 0; i--) {
    const t = entries[i]?.text;
    if (entries[i]?.who === "tool" && typeof t === "string" && t.startsWith("page read:\n")) {
      return t.slice("page read:\n".length).trim();
    }
  }
  return null;
}

// What goes to the server besides the pictures. Pure, so it can be tested.
export function feedbackRecord({ pane, note, context = {}, now = new Date() }) {
  const entries = context.transcript ?? [];
  return {
    schema: "mytutor.feedback/v1",
    pane: pane === "page" ? "page" : "board",
    note: String(note ?? "").trim().slice(0, 4000),
    createdAt: now.toISOString(),
    ...context,
    transcript: recentTranscript(entries),
    toolCalls: toolLines(entries),
    pageReading: context.pageReading ?? latestPageReading(entries),
  };
}

export function dataUrlBase64(url) {
  if (typeof url !== "string") return null;
  const i = url.indexOf("base64,");
  return url.startsWith("data:") && i >= 0 ? url.slice(i + 7) : null;
}

// An <img> as base64 JPEG (its own data URL when it already is one).
function imageBase64(img) {
  if (!img || img.hidden || !img.naturalWidth) return null;
  const own = dataUrlBase64(img.src);
  if (own && img.src.startsWith("data:image/jpeg")) return own;
  try {
    const c = document.createElement("canvas");
    c.width = img.naturalWidth;
    c.height = img.naturalHeight;
    c.getContext("2d").drawImage(img, 0, 0);
    return dataUrlBase64(c.toDataURL("image/jpeg", JPEG_QUALITY));
  } catch {
    return null;
  }
}

let libLoad = null;
function loadHtmlToImage() {
  if (window.htmlToImage) return Promise.resolve(window.htmlToImage);
  libLoad ??= new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = LIB_URL;
    s.onload = () => (window.htmlToImage ? resolve(window.htmlToImage) : reject(new Error("html-to-image missing")));
    s.onerror = () => {
      libLoad = null;
      reject(new Error("could not load html-to-image"));
    };
    document.head.appendChild(s);
  });
  return libLoad;
}

function withTimeout(promise, ms) {
  let timer;
  return Promise.race([
    promise,
    new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error("screenshot took too long")), ms);
    }),
  ]).finally(() => clearTimeout(timer));
}

// A picture of `el` as rendered, as base64 JPEG, or null if it can't be
// drawn. The browser draws it itself (an SVG of the live DOM), so KaTeX,
// SVG drawings and modern CSS come out as on screen; a playing video
// comes out as its current frame. The feedback button and box are left out.
async function screenshot(el) {
  try {
    const lib = await loadHtmlToImage();
    const bg = getComputedStyle(el).backgroundColor;
    const url = await withTimeout(
      lib.toJpeg(el, {
        quality: JPEG_QUALITY,
        pixelRatio: Math.min(2, window.devicePixelRatio || 1),
        backgroundColor: bg && bg !== "rgba(0, 0, 0, 0)" ? bg : "#ffffff",
        filter: (node) => !(node.classList?.contains("feedback-btn") || node.classList?.contains("feedback-box")),
      }),
      SHOT_TIMEOUT_MS,
    );
    return dataUrlBase64(url);
  } catch (err) {
    console.warn("feedback screenshot failed", err);
    return null;
  }
}

const PENCIL =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/></svg>';

// boardEl / pageEl: the two panes (each gets a button). getContext():
// the app's state right now. pageImages(): extra page pictures
// ({ name: base64 }), called at tap time.
export function createFeedback({ boardEl, pageEl, getContext, pageImages = () => ({}), logEvent = () => {} }) {
  let open = null; // { pane, box, shots, context }

  function close() {
    open?.box.remove();
    open?.btn.setAttribute("aria-expanded", "false");
    open = null;
  }

  async function send() {
    if (!open) return;
    const { pane, box, shots, context } = open;
    const note = box.querySelector("textarea").value;
    const status = box.querySelector(".feedback-status");
    const sendBtn = box.querySelector(".feedback-send");
    sendBtn.disabled = true;
    status.textContent = "Sending…";
    try {
      const images = await shots;
      const res = await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ record: feedbackRecord({ pane, note, context }), images }),
      });
      if (!res.ok) throw new Error(`server said ${res.status}`);
      const { id } = await res.json();
      logEvent(`feedback saved ${id}`);
      status.textContent = "Thanks! Saved.";
      setTimeout(close, 900);
    } catch (err) {
      status.textContent = `Not saved: ${err?.message ?? err}`;
      sendBtn.disabled = false;
    }
  }

  function start(pane, host, btn) {
    if (open) {
      const same = open.pane === pane;
      close();
      if (same) return;
    }
    // Take the pictures now, before the note box covers anything.
    const context = (() => {
      try {
        return getContext() ?? {};
      } catch (err) {
        return { contextError: String(err?.message ?? err) };
      }
    })();
    let extra = {};
    if (pane === "page") {
      try {
        extra = pageImages() ?? {};
      } catch {}
      const shown = imageBase64(pageEl.querySelector("img"));
      if (shown) extra = { pane: shown, ...extra };
    }
    const shots = screenshot(host).then((shot) => {
      const images = { ...extra };
      if (shot) images.screenshot = shot;
      for (const k of Object.keys(images)) if (!images[k]) delete images[k];
      return images;
    });

    const box = document.createElement("form");
    box.className = "feedback-box";
    box.innerHTML = `
      <textarea rows="3" maxlength="4000" placeholder="What went wrong, or what was good?" aria-label="Your feedback"></textarea>
      <div class="feedback-row">
        <span class="feedback-status" role="status"></span>
        <button type="button" class="feedback-cancel">Cancel</button>
        <button type="submit" class="feedback-send">Send</button>
      </div>`;
    box.addEventListener("submit", (e) => {
      e.preventDefault();
      send();
    });
    box.addEventListener("click", (e) => e.stopPropagation());
    box.querySelector(".feedback-cancel").addEventListener("click", close);
    box.addEventListener("keydown", (e) => {
      if (e.key === "Escape") close();
      if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) send();
    });
    host.appendChild(box);
    btn.setAttribute("aria-expanded", "true");
    open = { pane, box, btn, shots, context };
    box.querySelector("textarea").focus();
  }

  function addButton(pane, host, label) {
    if (!host) return null;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `feedback-btn feedback-${pane}`;
    btn.title = label;
    btn.setAttribute("aria-label", label);
    btn.setAttribute("aria-expanded", "false");
    btn.innerHTML = PENCIL;
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      start(pane, host, btn);
    });
    host.appendChild(btn);
    return btn;
  }

  const pageBody = pageEl?.querySelector(".page-pane-body") ?? pageEl;
  return {
    boardBtn: addButton("board", boardEl, "Send feedback about the board"),
    pageBtn: addButton("page", pageBody, "Send feedback about your page"),
    close,
  };
}
