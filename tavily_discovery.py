"""Bounded Tavily URL discovery. Search metadata never constitutes source proof."""
import json
import logging
import ssl
from collections import Counter
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, Request, build_opener

import certifi
import source_freshness as sf
import web_discovery as web

ENDPOINT = "https://api.tavily.com/search"
MAX_RESULTS = 8
MAX_CANDIDATES = 6
MAX_BYTES = 1_000_000
LOGGER = logging.getLogger(__name__)


class TavilyUnavailable(RuntimeError):
    """Sanitized failure: never include API keys, request bodies or search results."""


def payload_for(topic, now):
    if topic == "opportunity":
        raise TavilyUnavailable("No automatic grant or contract verifier is available")
    description, domains = web.TOPICS[topic]
    # Request only sources the independent verifier actually knows how to check.
    domains = sorted(set(domains) & (sf.PUBLISHERS | web.HOSTS))
    if not domains:
        raise ValueError("No supported discovery domains")
    days = 7 if topic == "job" else 3
    context = {
        "agentic_ai": "Original announcements and substantive news: ",
        "africa_ai": "Africa and Nigeria: recent original announcements and substantive news: ",
        "job": "Recently posted AI and data jobs in Nigeria, Africa, or worldwide remote: ",
        "training": "Recently announced online AI training open to Africa or globally: ",
    }[topic]
    return {
        "query": (context + description)[:400],
        "search_depth": "basic",
        "topic": "general",
        "start_date": (now.astimezone(sf.LAGOS).date() - timedelta(days=days)).isoformat(),
        "include_domains": domains,
        "max_results": MAX_RESULTS,
        "auto_parameters": False,
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
        "include_usage": True,
    }


def candidates_from_results(data, topic, domains):
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise TavilyUnavailable("Invalid Tavily result format")
    candidates, seen = [], set()
    rejected = Counter()
    for row in data["results"][:MAX_RESULTS]:
        try:
            if not isinstance(row, dict):
                raise ValueError("Invalid result")
            url = web.canonical_url(row.get("url"), domains)
            host = urlsplit(url).hostname
            if topic == "job":
                web.job_identity(url)
            elif not sf.publisher_host(url):
                raise ValueError("Unsupported publisher")
            if url in seen:
                rejected["duplicate_url"] += 1
                continue
            seen.add(url)
            # No search title, snippets, answer, publication date, eligibility,
            # or status are forwarded as evidence. Fetch official data next.
            candidates.append({"link": url, "source": host, "topic": topic,
                               "discovery_method": "tavily"})
        except (TypeError, ValueError, AttributeError):
            rejected["unsupported_url"] += 1
        if len(candidates) >= MAX_CANDIDATES:
            break
    LOGGER.info("Tavily discovery: returned=%d URL_candidates=%d discarded=%s",
                len(data["results"]), len(candidates), dict(rejected))
    return candidates


def discover(api_key, topic, now=None):
    """One basic Tavily request; no retry, extraction, LLM, or fallback provider."""
    key = (api_key or "").strip()
    if not key:
        raise TavilyUnavailable("TAVILY_API_KEY missing")
    now = now or datetime.now(timezone.utc)
    payload = payload_for(topic, now)
    opener = build_opener(web.NoRedirect(), HTTPSHandler(
        context=ssl.create_default_context(cafile=certifi.where())))
    request = Request(ENDPOINT, method="POST",
                      data=json.dumps(payload).encode("utf-8"),
                      headers={"Authorization": "Bearer " + key,
                               "Content-Type": "application/json",
                               "Accept": "application/json"})
    try:
        with opener.open(request, timeout=20) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise TavilyUnavailable("Tavily response too large")
        data = json.loads(raw)
    except HTTPError as exc:
        raise TavilyUnavailable(f"Tavily HTTP {exc.code}") from None
    except (OSError, ValueError, TypeError):
        raise TavilyUnavailable("Tavily network or response error") from None
    result = candidates_from_results(data, topic, payload["include_domains"])
    usage = data.get("usage")
    credits = usage.get("credits") if isinstance(usage, dict) else None
    LOGGER.info("Tavily topic=%s credits=%s", topic,
                credits if type(credits) is int and 0 <= credits <= 100 else "not reported")
    return result
