"""Wikimedia Commons image search.

Mirrors ``backend/image-search.js`` 1:1. No API key — only a polite
User-Agent. Filters non-image MIME types, prefers thumbnail URLs over
full-size, sorts by Wikimedia's ``index`` for true search-rank order.
"""
from __future__ import annotations

import logging
import os
import re
from typing import Any

import httpx

log = logging.getLogger(__name__)

COMMONS_ENDPOINT = "https://commons.wikimedia.org/w/api.php"
COMMONS_TIMEOUT_S = float(os.environ.get("WIKIMEDIA_TIMEOUT_MS", "6000")) / 1000
USER_AGENT = os.environ.get(
    "WIKIMEDIA_USER_AGENT",
    "live-test-lesson-builder/0.1 (+https://github.com/anthropic/claude-code-live-test)",
)
THUMB_WIDTH = 480

_EXT_RE = re.compile(r"\.(jpe?g|png|gif|svg|webp|tiff?|bmp)$", re.IGNORECASE)


def clean_title(raw: Any) -> str:
    if not isinstance(raw, str):
        return ""
    s = raw.strip()
    if s.lower().startswith("file:"):
        s = s[5:]
    s = _EXT_RE.sub("", s)
    return s.replace("_", " ").strip()


def parse_wikimedia_response(json_: Any) -> list[dict]:
    if not isinstance(json_, dict):
        return []
    pages = (json_.get("query") or {}).get("pages")
    if not isinstance(pages, dict):
        return []
    page_list = [p for p in pages.values() if isinstance(p, dict)]
    page_list.sort(key=lambda p: p.get("index") if isinstance(p.get("index"), int) else 10**9)

    out: list[dict] = []
    for page in page_list:
        info_list = page.get("imageinfo")
        info = info_list[0] if isinstance(info_list, list) and info_list else None
        if not isinstance(info, dict):
            continue
        mime = info.get("mime", "")
        if not isinstance(mime, str) or not mime.startswith("image/"):
            continue
        full_url = info.get("url", "")
        thumb_url = info.get("thumburl", "")
        if not (isinstance(full_url, str) and full_url) and not (
            isinstance(thumb_url, str) and thumb_url
        ):
            continue

        ext = info.get("extmetadata") if isinstance(info.get("extmetadata"), dict) else {}
        license_obj = (ext or {}).get("LicenseShortName") or {}
        license_str = license_obj.get("value", "") if isinstance(license_obj, dict) else ""

        out.append(
            {
                "title": clean_title(page.get("title", "")),
                "url": thumb_url or full_url,
                "contextUrl": info.get("descriptionurl", "") if isinstance(info.get("descriptionurl"), str) else "",
                "thumbnailUrl": thumb_url if isinstance(thumb_url, str) else "",
                "width": info.get("thumbwidth")
                if isinstance(info.get("thumbwidth"), int)
                else (info.get("width") if isinstance(info.get("width"), int) else None),
                "height": info.get("thumbheight")
                if isinstance(info.get("thumbheight"), int)
                else (info.get("height") if isinstance(info.get("height"), int) else None),
                "mime": mime,
                "license": license_str if isinstance(license_str, str) else "",
            }
        )
    return out


async def search_wikimedia_images(
    query: str, num: int = 3, *, client: httpx.AsyncClient | None = None
) -> list[dict]:
    """Return up to ``num`` normalized image results. Never raises."""
    if not isinstance(query, str) or not query.strip():
        return []
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query.strip(),
        "gsrnamespace": "6",
        "gsrlimit": str(max(1, min(10, int(num)))),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": str(THUMB_WIDTH),
        "origin": "*",
    }
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        resp = await client.get(COMMONS_ENDPOINT, params=params, timeout=COMMONS_TIMEOUT_S)
        if resp.status_code != 200:
            log.info("[image-search] Wikimedia HTTP %s for %r", resp.status_code, query)
            return []
        return parse_wikimedia_response(resp.json())
    except httpx.TimeoutException:
        log.info("[image-search] %r timed out after %sms", query, int(COMMONS_TIMEOUT_S * 1000))
        return []
    except Exception as err:  # noqa: BLE001
        log.info("[image-search] %r: %s", query, err)
        return []
    finally:
        if own_client and client is not None:
            await client.aclose()
