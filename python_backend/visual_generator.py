"""JS-visual generator — pure prompt + cleaning helpers.

Mirrors ``backend/visual-generator.js``. The agent supplies the
``generate(model, prompt) -> str`` callable so this module stays free of
the genai SDK.
"""
from __future__ import annotations

import os
import re
from typing import Awaitable, Callable

DEFAULT_VISUAL_MODEL = os.environ.get("GEMINI_VISUAL_MODEL", "gemini-flash-latest")


def js_prompt(concept: str) -> str:
    return (
        "You will write a self-contained ES module that exports "
        "`function init(container)`, which builds an interactive vanilla-JS+DOM/SVG "
        "visualization inside the given container element (about 480x320 px) to "
        "illustrate the following concept. Make it visually interesting and let "
        "the user interact with it (click, hover, drag, etc.) — the point is to "
        "let the user *do* the concept, not just read about it. Return a cleanup "
        "function that removes all event listeners, cancels any requestAnimationFrame "
        "loops, and clears the container.\n\n"
        "Hard rules:\n"
        "- Do NOT import anything (no `import`, no CDN URLs). The module runs offline.\n"
        "- Do NOT call fetch, do NOT use eval or new Function, do NOT touch "
        "document.body or window — use the container argument as the only mount point.\n"
        "- All state must be local to the closure inside init. No globals.\n"
        "- Use requestAnimationFrame (not setInterval). The cleanup MUST cancel via "
        "cancelAnimationFrame.\n"
        "- Avoid heavy compute, audio, or 3D canvas. Plain DOM or inline SVG is best.\n"
        "- The container is sized roughly 480x320 px. Lay things out within it.\n\n"
        "Output ONLY the raw JavaScript module code, no markdown fence, no "
        "explanation, no leading or trailing prose.\n\n"
        f"Concept: {concept}"
    )


def clean_js(raw: str | None) -> str:
    if not raw:
        return ""
    s = str(raw).strip()
    s = re.sub(r"^```[a-zA-Z0-9_-]*\s*\r?\n", "", s)
    s = re.sub(r"\r?\n```\s*$", "", s).strip()
    first_export = s.find("export ")
    if first_export > 0:
        prefix = s[:first_export]
        if "{" not in prefix and ";" not in prefix:
            s = s[first_export:]
    return s.strip()


def has_init_export(code: str | None) -> bool:
    if not isinstance(code, str) or not code:
        return False
    if re.search(r"export\s+function\s+init\s*\(", code):
        return True
    if re.search(r"export\s+const\s+init\s*=\s*(async\s+)?function\s*\(", code):
        return True
    if re.search(r"export\s+const\s+init\s*=\s*(async\s+)?\(", code):
        return True
    return False


GenerateFn = Callable[[str, str], Awaitable[str]]


async def generate_visual_module(
    generate: GenerateFn, paragraph_text: str, model: str = DEFAULT_VISUAL_MODEL
) -> str:
    if not isinstance(paragraph_text, str) or not paragraph_text.strip():
        raise TypeError("generate_visual_module: paragraph_text must be a non-empty string")
    prompt = js_prompt(paragraph_text)

    async def call_once() -> str:
        return clean_js(await generate(model, prompt))

    code = ""
    first_err: Exception | None = None
    try:
        code = await call_once()
    except Exception as err:  # noqa: BLE001
        first_err = err

    if first_err is not None or not has_init_export(code):
        try:
            code = await call_once()
        except Exception as err:  # noqa: BLE001
            raise RuntimeError(
                f"generate_visual_module: Gemini call failed twice "
                f"(first: {first_err}; second: {err})"
            ) from err
        if not has_init_export(code):
            raise RuntimeError(
                "generate_visual_module: model output missing `export ... init(` after retry"
            )

    return code


