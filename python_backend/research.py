"""Source-gathering for the dynamic lesson builder.

Mirrors ``backend/research.js`` 1:1 so the JS and Python backends produce
equivalent grounding for the synthesis prompt. Wikipedia + arXiv +
OpenAlex are queried in parallel via httpx.AsyncClient.

All functions are designed to **never raise** in caller code — network
errors and bad responses are logged and returned as empty lists.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
from typing import Any, Awaitable, Callable, Iterable, Mapping
from urllib.parse import quote

import httpx

log = logging.getLogger(__name__)

WIKI_OPENSEARCH = "https://en.wikipedia.org/w/api.php"
WIKI_SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/"
ARXIV_QUERY = "https://export.arxiv.org/api/query"
OPENALEX_QUERY = "https://api.openalex.org/works"

DEFAULT_TIMEOUT_S = 8.0
ARXIV_TIMEOUT_S = float(os.environ.get("ARXIV_TIMEOUT_MS", "5000")) / 1000
OPENALEX_TIMEOUT_S = float(os.environ.get("OPENALEX_TIMEOUT_MS", "6000")) / 1000

# ---------- Source registry ----------
SOURCE_IDS: tuple[str, ...] = ("wikipedia", "arxiv", "openalex")
DEFAULT_SOURCES: tuple[str, ...] = SOURCE_IDS
SOURCE_LABELS: dict[str, str] = {
    "wikipedia": "Wikipedia",
    "arxiv": "arXiv",
    "openalex": "OpenAlex",
}


def normalize_source_ids(input_: Any) -> list[str]:
    """Drop unknown values, dedupe, lowercase. Default to all sources."""
    if not isinstance(input_, (list, tuple)):
        return list(DEFAULT_SOURCES)
    seen: set[str] = set()
    out: list[str] = []
    for raw in input_:
        if not isinstance(raw, str):
            continue
        sid = raw.lower().strip()
        if sid in SOURCE_IDS and sid not in seen:
            seen.add(sid)
            out.append(sid)
    return out if out else list(DEFAULT_SOURCES)


# ---------- Wikipedia ----------

def parse_open_search_titles(json_: Any) -> list[str]:
    """opensearch shape: [query, [titles], [descs], [urls]]."""
    if not isinstance(json_, list) or len(json_) < 4:
        return []
    titles = json_[1] if isinstance(json_[1], list) else []
    return [t for t in titles if isinstance(t, str) and t.strip()]


def parse_wikipedia_summary(json_: Any) -> dict | None:
    if not isinstance(json_, dict):
        return None
    title = json_.get("title")
    extract = json_.get("extract", "")
    if not isinstance(title, str) or not isinstance(extract, str) or not extract:
        return None
    content_urls = json_.get("content_urls") or {}
    desktop = content_urls.get("desktop") or {}
    mobile = content_urls.get("mobile") or {}
    url = desktop.get("page") or mobile.get("page") or (
        f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
    )
    return {"title": title, "extract": extract, "url": url}


async def search_wikipedia(client: httpx.AsyncClient, query: str, limit: int = 3) -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        return []
    try:
        params = {
            "action": "opensearch",
            "search": query,
            "limit": str(limit),
            "format": "json",
            "origin": "*",
        }
        resp = await client.get(
            WIKI_OPENSEARCH, params=params, timeout=DEFAULT_TIMEOUT_S
        )
        if resp.status_code != 200:
            return []
        titles = parse_open_search_titles(resp.json())
        if not titles:
            return []

        async def fetch_one(title: str) -> dict | None:
            try:
                r = await client.get(
                    WIKI_SUMMARY + quote(title), timeout=DEFAULT_TIMEOUT_S
                )
                if r.status_code != 200:
                    return None
                return parse_wikipedia_summary(r.json())
            except Exception:  # noqa: BLE001 — defensive: per-title failure shouldn't kill the rest
                return None

        results = await asyncio.gather(*(fetch_one(t) for t in titles))
        return [r for r in results if r is not None]
    except Exception as err:  # noqa: BLE001
        log.warning("[research] wikipedia error: %s", err)
        return []


# ---------- arXiv ----------

_TAG_RE_CACHE: dict[str, re.Pattern[str]] = {}


def _tag_re(tag: str) -> re.Pattern[str]:
    if tag not in _TAG_RE_CACHE:
        _TAG_RE_CACHE[tag] = re.compile(rf"<{tag}\b[^>]*>([\s\S]*?)</{tag}>")
    return _TAG_RE_CACHE[tag]


def _extract_tag_text(xml: str, tag: str) -> str:
    m = _tag_re(tag).search(xml)
    if not m:
        return ""
    return _decode_xml_entities(m.group(1)).strip()


def _decode_xml_entities(s: str) -> str:
    return (
        s.replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&apos;", "'")
    )


def _extract_alternate_link(xml: str) -> str:
    for m in re.finditer(r"<link\b([^>]*)/?>", xml):
        attrs = m.group(1) or ""
        if re.search(r'rel\s*=\s*"alternate"', attrs):
            href = re.search(r'href\s*=\s*"([^"]+)"', attrs)
            if href:
                return href.group(1)
    return ""


def _extract_authors(xml: str) -> list[str]:
    authors: list[str] = []
    for m in re.finditer(r"<author\b[\s\S]*?</author>", xml):
        name = _extract_tag_text(m.group(0), "name")
        if name:
            authors.append(name)
    return authors


def parse_arxiv_atom(xml: str) -> list[dict]:
    if not isinstance(xml, str) or not xml:
        return []
    out: list[dict] = []
    for m in re.finditer(r"<entry\b[\s\S]*?</entry>", xml):
        entry = m.group(0)
        title = _extract_tag_text(entry, "title")
        summary = _extract_tag_text(entry, "summary")
        url = _extract_alternate_link(entry) or _extract_tag_text(entry, "id")
        authors = _extract_authors(entry)
        if not title or not summary:
            continue
        out.append(
            {
                "title": re.sub(r"\s+", " ", title).strip(),
                "summary": re.sub(r"\s+", " ", summary).strip(),
                "url": url or "",
                "authors": authors,
            }
        )
    return out


async def search_arxiv(client: httpx.AsyncClient, query: str, max_results: int = 3) -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        return []
    try:
        params = {
            "search_query": f"all:{query}",
            "max_results": str(max_results),
        }
        resp = await client.get(ARXIV_QUERY, params=params, timeout=ARXIV_TIMEOUT_S)
        if resp.status_code != 200:
            return []
        return parse_arxiv_atom(resp.text)
    except httpx.TimeoutException:
        log.info(
            "[research] arxiv: timed out after %sms (lesson will use Wikipedia-only)",
            int(ARXIV_TIMEOUT_S * 1000),
        )
        return []
    except Exception as err:  # noqa: BLE001
        log.info("[research] arxiv: %s", err)
        return []


# ---------- OpenAlex ----------

def reconstruct_abstract(inverted_index: Any) -> str:
    """Rebuild plain text from OpenAlex's inverted-index abstract format."""
    if not isinstance(inverted_index, dict):
        return ""
    positions: list[tuple[int, str]] = []
    for word, pos_arr in inverted_index.items():
        if not isinstance(pos_arr, list):
            continue
        for p in pos_arr:
            if isinstance(p, int):
                positions.append((p, word))
    positions.sort(key=lambda x: x[0])
    return " ".join(w for _, w in positions)


def parse_open_alex(json_: Any) -> list[dict]:
    if not isinstance(json_, dict):
        return []
    results = json_.get("results")
    if not isinstance(results, list):
        return []
    out: list[dict] = []
    for w in results:
        if not isinstance(w, dict):
            continue
        title = w.get("display_name", "")
        if not isinstance(title, str) or not title.strip():
            continue
        summary = reconstruct_abstract(w.get("abstract_inverted_index"))
        url = ""
        doi = w.get("doi")
        if isinstance(doi, str) and doi:
            url = doi if doi.startswith("http") else f"https://doi.org/{doi}"
        elif isinstance(w.get("id"), str):
            url = w["id"]
        authors: list[str] = []
        for a in w.get("authorships") or []:
            name = (a or {}).get("author", {}).get("display_name")
            if isinstance(name, str) and name.strip():
                authors.append(name)
        out.append(
            {"title": title.strip(), "summary": summary, "url": url, "authors": authors}
        )
    return out


async def search_open_alex(client: httpx.AsyncClient, query: str, per_page: int = 3) -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        return []
    try:
        params: dict[str, str] = {"search": query.strip(), "per-page": str(per_page)}
        mailto = os.environ.get("OPENALEX_MAILTO")
        if mailto:
            params["mailto"] = mailto
        resp = await client.get(
            OPENALEX_QUERY, params=params, timeout=OPENALEX_TIMEOUT_S
        )
        if resp.status_code != 200:
            return []
        return parse_open_alex(resp.json())
    except httpx.TimeoutException:
        log.info("[research] openalex: timed out after %sms", int(OPENALEX_TIMEOUT_S * 1000))
        return []
    except Exception as err:  # noqa: BLE001
        log.info("[research] openalex: %s", err)
        return []


# ---------- Orchestrator ----------

ProviderFn = Callable[[httpx.AsyncClient, str], Awaitable[list[dict]]]


async def gather_sources(
    query: str,
    *,
    sources: Iterable[str] | None = None,
    providers: Mapping[str, ProviderFn] | None = None,
    client: httpx.AsyncClient | None = None,
) -> dict[str, list[dict]]:
    """Fetch the requested sources in parallel.

    Mirrors ``gatherSources(query, {sources, providers})`` from the JS port.
    Each leg degrades to ``[]`` on error so a partial result is still
    returned. The return dict always has every key in SOURCE_IDS.
    """
    ids = normalize_source_ids(sources)
    default_providers: dict[str, ProviderFn] = {
        "wikipedia": search_wikipedia,
        "arxiv": search_arxiv,
        "openalex": search_open_alex,
    }
    provider_map = providers or default_providers

    own_client = client is None
    if own_client:
        # See agent.py for why a User-Agent is required (Wikimedia 403's
        # default httpx UA as of late 2025).
        ua = os.environ.get(
            "WIKIMEDIA_USER_AGENT",
            "live-test-lesson-builder/0.1 (+https://github.com/anthropic/claude-code-live-test)",
        )
        client = httpx.AsyncClient(
            headers={"User-Agent": ua, "Accept": "application/json"}
        )
    try:
        async def call(sid: str) -> tuple[str, list[dict]]:
            fn = provider_map.get(sid)
            if fn is None:
                return sid, []
            try:
                return sid, await fn(client, query)
            except Exception as err:  # noqa: BLE001 — provider isolation
                log.info("[research] %s failed: %s", sid, err)
                return sid, []

        results = await asyncio.gather(*(call(sid) for sid in ids))
    finally:
        if own_client:
            await client.aclose()

    out: dict[str, list[dict]] = {sid: [] for sid in SOURCE_IDS}
    for sid, payload in results:
        if sid in SOURCE_IDS and isinstance(payload, list):
            out[sid] = payload
    return out
