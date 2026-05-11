"""Per-paragraph router: image (Wikimedia) vs interactive JS visual.

Mirrors ``backend/visual-router.js``. The agent supplies a single
``generate_with_tool(model, prompt, tool_decl) -> response`` callable so
this module stays SDK-agnostic; we only need the response's text and
function-call shape, normalized to a dict. The agent also supplies
``image_search(query, num)`` so tests can inject mocks.
"""
from __future__ import annotations

import json
from typing import Any, Awaitable, Callable

from .visual_generator import (
    DEFAULT_VISUAL_MODEL,
    clean_js,
    generate_visual_module,
    has_init_export,
)

TOOL_NAME = "searchWikimediaCommons"

# JSON-Schema-style declaration. The agent translates this to the SDK's
# native FunctionDeclaration before calling generate_content().
SEARCH_WIKIMEDIA_DECL: dict = {
    "name": TOOL_NAME,
    "description": (
        "Search Wikimedia Commons for a real-world photograph or media file that "
        "illustrates the concept. Call this when an actual photograph would teach "
        "the idea better than a custom-coded interactive diagram. Good fits: named "
        "animals, plants, people, places, artifacts, real artworks, historical events "
        "with iconic imagery, photographic phenomena (eclipse, aurora, microscope "
        "images), real equipment, geographic features. Bad fits: abstract math/"
        "algorithm/data-structure concepts, system or architecture diagrams, animated "
        "processes, anything best learned by interactive manipulation, or proprietary/"
        "branded subjects unlikely to be on Commons."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "query": {
                "type": "STRING",
                "description": (
                    "Focused image search query (3-8 words). Be specific: prefer "
                    "'monarch butterfly migration' over 'butterflies'."
                ),
            }
        },
        "required": ["query"],
    },
}


def build_router_prompt(paragraph_text: str) -> str:
    return "\n".join(
        [
            "You are illustrating a paragraph for a student-facing lesson. You have ONE tool:",
            f"- {TOOL_NAME}(query): use it when a real PHOTOGRAPH would teach the idea",
            "  better than a custom interactive diagram.",
            "",
            "If a real photo is the best fit, CALL THE TOOL with a focused query and stop.",
            "",
            "Otherwise, do NOT call the tool. Instead, output a self-contained ES module",
            "that exports `function init(container)` and builds an interactive",
            "vanilla-JS+DOM/SVG visualization inside the given container element",
            "(about 480x320 px) to illustrate the concept. Make it visually interesting",
            "and let the user interact with it (click, hover, drag, etc.). Return a",
            "cleanup function that removes all event listeners, cancels any",
            "requestAnimationFrame loops, and clears the container.",
            "",
            "Hard rules for the JS module:",
            "- No imports (no `import`, no CDN URLs). The module runs offline.",
            "- No fetch, no eval, no new Function, no document.body, no window.",
            "  Use the container argument as the only mount point.",
            "- All state must be local to the closure inside init. No globals.",
            "- Use requestAnimationFrame (not setInterval). Cleanup MUST cancel via",
            "  cancelAnimationFrame.",
            "- Avoid heavy compute, audio, or 3D canvas. Plain DOM or inline SVG is best.",
            "- The container is sized roughly 480x320 px.",
            "",
            "Output ONLY raw JS module code (no markdown fence, no commentary) — OR",
            f"call {TOOL_NAME}. Do not do both.",
            "",
            f"Paragraph: {paragraph_text}",
        ]
    )


def extract_tool_call(response: dict | None) -> dict | None:
    """Pull the first matching searchWikimediaCommons call from a normalized response."""
    if not isinstance(response, dict):
        return None
    fcs = response.get("function_calls")
    if isinstance(fcs, list):
        for fc in fcs:
            if isinstance(fc, dict) and fc.get("name") == TOOL_NAME:
                args = fc.get("args")
                if isinstance(args, dict):
                    return {"name": TOOL_NAME, "args": args}
    return None


def extract_response_text(response: dict | None) -> str:
    if not isinstance(response, dict):
        return ""
    text = response.get("text")
    return text if isinstance(text, str) else ""


def image_to_js_module(image: dict, alt_fallback: str = "") -> str:
    """Wrap a Wikimedia image as a JS ES module that exports init(container)."""
    if not isinstance(image, dict) or not isinstance(image.get("url"), str) or not image["url"]:
        raise TypeError("image_to_js_module: image must have a string `url`")
    url = image["url"]
    context_url = image.get("contextUrl") or url
    title = image.get("title") or alt_fallback or "Illustration"
    alt = title[:200]
    credit = f"Source: {title}" if image.get("title") else "Image source"

    # json.dumps gives us a JS-safe string literal (escapes quotes, unicode, etc).
    return (
        "// Auto-generated image-visual module (image-search tool result).\n"
        "export function init(container) {\n"
        "  while (container.firstChild) container.removeChild(container.firstChild);\n"
        "\n"
        "  const wrap = document.createElement(\"a\");\n"
        f"  wrap.href = {json.dumps(context_url)};\n"
        "  wrap.target = \"_blank\";\n"
        "  wrap.rel = \"noopener noreferrer\";\n"
        f"  wrap.title = {json.dumps(credit)};\n"
        "  wrap.style.cssText =\n"
        "    \"display:flex;align-items:center;justify-content:center;width:100%;height:100%;text-decoration:none;background:#fff;\";\n"
        "\n"
        "  const img = document.createElement(\"img\");\n"
        f"  img.src = {json.dumps(url)};\n"
        f"  img.alt = {json.dumps(alt)};\n"
        "  img.referrerPolicy = \"no-referrer\";\n"
        "  img.loading = \"lazy\";\n"
        "  img.style.cssText = \"max-width:100%;max-height:100%;display:block;object-fit:contain;\";\n"
        "\n"
        "  wrap.appendChild(img);\n"
        "  container.appendChild(wrap);\n"
        "\n"
        "  return function cleanup() {\n"
        "    if (wrap.parentNode === container) container.removeChild(wrap);\n"
        "  };\n"
        "}\n"
    )


GenerateFn = Callable[[str, str], Awaitable[str]]
GenerateWithToolFn = Callable[[str, str, dict], Awaitable[dict]]
ImageSearchFn = Callable[[str, int], Awaitable[list[dict]]]


async def route_visual(
    *,
    generate: GenerateFn,
    generate_with_tool: GenerateWithToolFn,
    image_search: ImageSearchFn,
    paragraph_text: str,
    model: str = DEFAULT_VISUAL_MODEL,
) -> dict:
    """Single-call routing decision: image vs JS visual.

    Returns ``{"kind": "image" | "js", "code": str, "meta": dict}``.
    """
    if not isinstance(paragraph_text, str) or not paragraph_text.strip():
        raise TypeError("route_visual: paragraph_text must be a non-empty string")

    # One routing call: model can either invoke the tool or emit JS.
    try:
        response = await generate_with_tool(model, build_router_prompt(paragraph_text), SEARCH_WIKIMEDIA_DECL)
    except Exception as err:  # noqa: BLE001
        code = await generate_visual_module(generate, paragraph_text, model)
        return {"kind": "js", "code": code, "meta": {"reason": "router-call-failed", "error": str(err)}}

    tool_call = extract_tool_call(response)
    if tool_call:
        query = str(tool_call.get("args", {}).get("query", "")).strip()
        if query:
            try:
                images = await image_search(query, 3)
            except Exception as err:  # noqa: BLE001
                images = []
                _meta_err = err  # captured but routing falls through to JS path
            if isinstance(images, list) and images:
                code = image_to_js_module(images[0], paragraph_text)
                return {"kind": "image", "code": code, "meta": {"query": query, "image": images[0]}}

    # No usable tool call — try the inline text as JS module first.
    text = extract_response_text(response)
    cleaned = clean_js(text)
    if has_init_export(cleaned):
        return {"kind": "js", "code": cleaned, "meta": {"reason": "router-inline-js"}}

    # Last-resort: dedicated JS-only call (with retry).
    code = await generate_visual_module(generate, paragraph_text, model)
    return {"kind": "js", "code": code, "meta": {"reason": "router-fallback"}}
