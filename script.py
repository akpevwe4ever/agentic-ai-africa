#!/usr/bin/env python3
"""
Agentic AI Africa Intelligence

AI-assisted RSS intelligence, opportunity monitoring
and Telegram publishing.

Features:
- Publisher-checked original publication dates (72-hour maximum)
- AI relevance filtering
- Persistent duplicate detection
- Tracking URL normalisation
- Cross-publisher headline fingerprinting
- Syndicated summary fingerprinting
- Structured OpenAI outputs
- Optional human editorial review
- Automated Telegram delivery
"""

import argparse
import asyncio
import hashlib
import json
import logging
import os
import re
import signal
import ssl
import time
import unicodedata

from datetime import date, datetime, timezone, timedelta
from zoneinfo import ZoneInfo

from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from html import escape, unescape
from http.client import HTTPException
from threading import Lock
from itertools import zip_longest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import (
    parse_qsl,
    urlencode,
    urlsplit,
    urlunsplit,
)
from urllib.request import (
    HTTPSHandler,
    HTTPRedirectHandler,
    Request,
    build_opener,
)

import certifi
import feedparser

from dotenv import load_dotenv
from openai import AsyncOpenAI

import web_discovery
import source_freshness
import verified_candidates
import tavily_discovery
from collections import Counter


# =============================================================================
# 1. CONFIGURATION
# =============================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpx2").setLevel(logging.WARNING)

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

PROMPT_FILE = BASE_DIR / "prompts" / "ai_tracker.txt"
HISTORY_FILE = BASE_DIR / "processed_links.txt"

OPENAI_MODEL = os.getenv("openai_model") or "gpt-4o-mini"
WEB_SEARCH_MODEL = os.getenv("web_search_model") or "gpt-6.2-sol"

CHECK_INTERVAL = 30 * 60

MAX_ITEMS_PER_RUN = int(
    os.getenv("max_items_per_run") or "3"
)

# Strict publication freshness.
MAX_ARTICLE_AGE_DAYS = 3

ITEMS_PER_FEED = 8
MAX_SCANNED_ENTRIES = 50

REQUEST_TIMEOUT = 20
MAX_FEED_BYTES = 2 * 1024 * 1024
GOOGLE_NEWS_INTERVAL = 1.0
TELEGRAM_READ_ATTEMPTS = 3
TELEGRAM_MAX_RETRY_WAIT = 10

SSL_CONTEXT = ssl.create_default_context()

SSL_CONTEXT.load_verify_locations(
    cafile=certifi.where()
)

if not 1 <= MAX_ITEMS_PER_RUN <= 20:
    raise ValueError(
        "max_items_per_run must be between 1 and 20."
    )


# =============================================================================
# 2. CONTENT CATEGORIES
# =============================================================================

CATEGORY_LABELS = {
    "agentic_ai": "🤖 Agentic AI & Engineering",
    "enterprise_ai": "🏢 Enterprise AI & Automation",
    "ai_industry": "🌐 AI Industry & Research",
    "ai_trends": "🔥 Emerging AI Trends",
    "africa_ai": "🌍 Africa & Nigeria AI Ecosystem",
    "ai_startups": "🚀 AI Startups & Innovation",
    "ai_business": "📈 AI Business, Funding & Investment",
    "ai_governance": "🛡️ AI Governance, Security & Regulation",
    "public_sector_ai": "🏛️ Government & Public Sector AI",
    "business_opportunity": "🤝 AI Contracts & Partnerships",
    "job": "💼 AI Job & Career Opportunity",
    "training": "🎓 AI Training, Courses & Certifications",
    "opportunity": "🏆 AI Grants, Fellowships & Scholarships",
    "creator_tools": "🎬 AI Creator Tools",
}

ACTION_CATEGORIES = {
    "job",
    "training",
    "opportunity",
    "business_opportunity",
}

UNKNOWN_LOCATION = (
    "Africa/Nigeria eligibility not confirmed; "
    "check the original listing."
)


ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": [
                *CATEGORY_LABELS,
                "reject",
            ],
        },
        "bullets": {
            "type": "array",
            "items": {
                "type": "string",
            },
        },
        "job_location": {
            "type": ["string", "null"],
        },
        "next_step": {
            "type": ["string", "null"],
        },
    },
    "required": [
        "category",
        "bullets",
        "job_location",
        "next_step",
    ],
    "additionalProperties": False,
}


# =============================================================================
# 3. RSS FEEDS
# =============================================================================

def google_news(query, country="US"):
    return (
        "https://news.google.com/rss/search?"
        + urlencode({
            "q": query,
            "hl": f"en-{country}",
            "gl": country,
            "ceid": f"{country}:en",
        })
    )


FEED_GROUPS = [

    # Nigeria and African AI ecosystem
    (
        "Africa & Nigeria",
        MAX_ARTICLE_AGE_DAYS,
        [
            google_news(
                '("AI" OR "artificial intelligence") '
                '("Nigeria" OR "Africa") when:3d',
                "NG",
            ),
            "https://techcabal.com/feed/",
            "https://disruptafrica.com/feed/",
        ],
    ),

    # Agentic and enterprise AI
    (
        "Agentic & enterprise AI",
        MAX_ARTICLE_AGE_DAYS,
        [
            google_news(
                '("agentic AI" OR "AI agents" '
                'OR "LLM engineering") when:3d'
            ),
            google_news(
                '("enterprise AI" OR "AI agents") '
                '(deployment OR automation OR adoption) when:3d'
            ),
        ],
    ),

    # AI industry, models and research
    (
        "Industry & trends",
        MAX_ARTICLE_AGE_DAYS,
        [
            "https://techcrunch.com/category/artificial-intelligence/feed/",
            "https://huggingface.co/blog/feed.xml",
            google_news(
                '("AI models" OR "AI research" '
                'OR "multimodal AI" OR "AI trends") when:3d'
            ),
        ],
    ),

    # Startups and business intelligence
    (
        "Startups & funding",
        MAX_ARTICLE_AGE_DAYS,
        [
            google_news(
                '("AI startup" OR "AI startups" '
                'OR "artificial intelligence") '
                '(funding OR startups OR investment '
                'OR acquisition OR launch) '
                '(Nigeria OR Africa) when:3d',
                "NG",
            ),
            google_news(
                '("AI startup" OR "enterprise AI") '
                '(funding OR revenue OR acquisition '
                'OR expansion) when:3d'
            ),
        ],
    ),

    # Training and grants
    (
        "Training & grants",
        MAX_ARTICLE_AGE_DAYS,
        [
            google_news(
                '("AI course" OR "AI bootcamp" '
                'OR "AI certification" OR "AI training") '
                '(free OR scholarship OR certificate '
                'OR voucher) when:3d'
            ),
            google_news(
                '("AI" OR "machine learning") '
                '(fellowship OR grant OR accelerator '
                'OR hackathon OR training) '
                '(Nigeria OR Africa) when:3d',
                "NG",
            ),
            google_news(
                '("AI" OR "Claude" OR "agentic AI") '
                '(course OR training OR certificate) '
                '(site:academy.openai.com '
                'OR site:academy.claude.com '
                'OR site:academy.langchain.com '
                'OR site:deeplearning.ai '
                'OR site:nitda.gov.ng) when:3d'
            ),
            google_news(
                '(NITDA OR NCAIR OR 3MTT '
                'OR "African Union" OR "Smart Africa") '
                '("digital skills" OR "AI" '
                'OR "technical training") '
                '(training OR certification '
                'OR scholarship OR fellowship) when:3d',
                "NG",
            ),
        ],
    ),

    # Jobs and engineering careers
    (
        "AI jobs",
        MAX_ARTICLE_AGE_DAYS,
        [
            "https://weworkremotely.com/remote-jobs.rss",
            google_news(
                '("AI engineer" OR "machine learning" '
                'OR "AI agent developer" OR "LLM engineer") '
                '(remote OR jobs OR hiring) when:3d'
            ),
            google_news(
                '("forward deployed engineer" '
                'OR "forward-deployed engineer" '
                'OR "forward deployed AI engineer" '
                'OR "AI solutions engineer") '
                '("AI" OR "LLM" OR "agentic") '
                '(remote OR hiring OR jobs) when:3d'
            ),
            google_news(
                '("AI" OR "machine learning" '
                'OR "data science") '
                '(job OR hiring OR internship) '
                '(Nigeria OR Africa) when:3d',
                "NG",
            ),
        ],
    ),

    # Government, regulation and procurement
    (
        "Government, governance & contracts",
        MAX_ARTICLE_AGE_DAYS,
        [
            google_news(
                '("AI" OR "artificial intelligence") '
                '(regulation OR governance OR strategy '
                'OR security) when:3d'
            ),
            google_news(
                '("AI" OR "artificial intelligence") '
                '(government OR procurement OR tender '
                'OR "implementation partner" '
                'OR "request for proposal" '
                'OR "expression of interest") '
                '(Nigeria OR Africa) when:3d',
                "NG",
            ),
            google_news(
                '("AI" OR "artificial intelligence") '
                '(site:nitda.gov.ng OR site:au.int '
                'OR site:bpp.gov.ng '
                'OR site:ndpc.gov.ng) when:3d',
                "NG",
            ),
        ],
    ),

    # Creator tools
    (
        "Creator tools",
        MAX_ARTICLE_AGE_DAYS,
        [
            google_news(
                '("AI video" OR "AI image generation" '
                'OR "AI voice" OR "AI content creation") '
                'when:3d'
            ),
        ],
    ),
]


# =============================================================================
# 4. KEYWORD FILTERING
# =============================================================================

RELEVANT_KW = [

    # Core AI and machine learning
    "ai",
    "artificial intelligence",
    "generative ai",
    "machine learning",
    "deep learning",
    "data science",
    "neural network",
    "neural networks",
    "foundation model",
    "foundation models",
    "large language model",
    "large language models",
    "llm",
    "llms",
    "small language model",
    "small language models",
    "multimodal",
    "multimodal ai",
    "ai-powered",

    # Agentic AI and engineering
    "agentic",
    "agentic ai",
    "agentic systems",
    "ai agent",
    "ai agents",
    "autonomous agent",
    "autonomous agents",
    "autonomous workflow",
    "autonomous workflows",
    "multi-agent",
    "multi agent",
    "multiagent",
    "agent orchestration",
    "agent framework",
    "agent frameworks",
    "agent memory",
    "agent evaluation",
    "ai engineering",
    "applied ai",
    "rag",
    "retrieval-augmented generation",
    "retrieval augmented generation",
    "mcp",
    "model context protocol",
    "a2a protocol",
    "agent-to-agent",
    "function calling",
    "tool calling",
    "prompt engineering",
    "context engineering",
    "fine-tuning",
    "fine tuning",
    "mlops",
    "llmops",
    "vector database",
    "vector databases",
    "embeddings",

    # Frameworks and model providers
    "langchain",
    "langgraph",
    "crewai",
    "autogen",
    "openai",
    "openai agents sdk",
    "chatgpt",
    "claude",
    "claude code",
    "anthropic",
    "gemini",
    "hugging face",
    "huggingface",
    "qwen",
    "deepseek",
    "copilot",
    "ollama",
    "llamaindex",
    "semantic kernel",
    "pydanticai",

    # Enterprise AI
    "enterprise ai",
    "enterprise agents",
    "ai adoption",
    "ai transformation",
    "ai infrastructure",
    "ai observability",
    "ai evaluation",
    "ai automation",
    "intelligent automation",
    "agentic automation",
    "ai deployment",
    "ai integration",
    "ai productivity",
    "ai use case",
    "ai use cases",
    "ai strategy",
    "ai readiness",
    "ai inference",
    "sovereign ai",
    "edge ai",
    "physical ai",
    "voice agent",
    "voice agents",
    "agentic workflow",
    "agentic workflows",
    "ai-native applications",

    # AI startups and business intelligence
    "ai startup",
    "ai startups",
    "artificial intelligence startup",
    "agentic ai startup",
    "african ai startup",
    "nigerian ai startup",
    "ai investment",
    "ai funding",
    "ai acquisition",
    "ai revenue",
    "ai ecosystem",
    "ai market",
    "ai industry",
    "ai business",
    "ai accelerator",
    "ai commercialization",
    "ai partnership",
    "ai entrepreneurship",

    # Governance and government
    "ai governance",
    "ai regulation",
    "ai policy",
    "national ai strategy",
    "responsible ai",
    "ai ethics",
    "ai safety",
    "ai security",
    "ai compliance",
    "ai legislation",
    "ai standards",
    "public sector ai",
    "government ai",
    "government artificial intelligence",
    "ai procurement",
    "ai tender",
    "ai contract",

    # Jobs and emerging engineering careers
    "ai engineer",
    "ai developer",
    "ai architect",
    "ai consultant",
    "machine learning engineer",
    "llm engineer",
    "agentic ai engineer",
    "applied ai engineer",
    "forward deployed engineer",
    "forward deployed engineering",
    "forward deployed ai engineer",
    "forward-deployed engineer",
    "forward-deployed engineering",
    "forward-deployed ai engineer",
    "ai solutions engineer",
    "ai research engineer",
    "ai internship",
    "ai researcher",

    # Training and professional development
    "free ai course",
    "ai course",
    "ai certification",
    "ai bootcamp",
    "ai training",
    "ai masterclass",
    "ai scholarship",
    "ai workshop",
    "ai fellowship",
    "ai grant",
    "ai hackathon",
    "ai mentorship",
    "ai education",
    "ai literacy",
    "ai skills",
    "ai capacity building",

    # Africa and Nigeria
    "nigerian ai",
    "african ai",
    "ai in africa",
    "ai in nigeria",
    "africa ai",
    "nigeria ai",

    # Creator tools
    "ai content creation",
    "ai video",
    "ai image",
    "ai audio",
    "voice ai",
    "text-to-video",
    "text-to-image",
    "ai video generation",
    "ai image generation",
    "ai music generation",
    "midjourney",
    "elevenlabs",
    "sora",
    "runway",
    "heygen",
    "kling",
    "ai creator tools",
    "synthetic media",
]


CONTEXT_KW = [
    "venture capital",
    "seed funding",
    "pre-seed funding",
    "series a",
    "series b",
    "series c",
    "funding round",
    "investment",
    "acquisition",
    "digital transformation",
    "request for proposal",
    "request for proposals",
    "expression of interest",
    "expressions of interest",
    "rfp",
    "rfq",
    "implementation partner",
    "call for partners",
    "call for applications",
    "call for proposals",
    "request for quotation",
    "tender",
    "procurement",
    "free certification",
    "certificate of completion",
    "certification voucher",
    "free course",
    "capacity building",
    "training",
    "bootcamp",
    "scholarship",
    "fellowship",
    "grant",
    "accelerator",
    "internship",
    "workshop",
    "hackathon",
]


INSTITUTION_KW = [
    "nitda",
    "ncair",
    "3mtt",
    "african union",
    "smart africa",
    "national information technology development agency",
    "national centre for artificial intelligence and robotics",
    "national center for artificial intelligence and robotics",
    "3 million technical talent",
    "african development bank",
]


TECH_CONTEXT_KW = [
    "digital skills",
    "technology training",
    "technical skills",
    "technical training",
    "tech training",
    "software development",
    "digital technology",
    "digital literacy",
    "data analytics",
    "cloud computing",
    "emerging technology",
    "data engineering",
]


SKIP_KW = [
    "crypto",
    "cryptocurrency",
    "casino",
    "betting",
    "web3",
    "gambling",
    "forex",
    "sponsored",
]


# =============================================================================
# 5. CONTENT AND URL VALIDATION
# =============================================================================

def clean_text(value):
    value = unescape(str(value or ""))

    value = re.sub(
        r"<[^>]+>",
        " ",
        value,
    )

    return " ".join(value.split())


def valid_link(link):

    if not isinstance(link, str):
        return False

    if len(link) > 2048:
        return False

    if any(
        c.isspace() or ord(c) < 32 or ord(c) == 127
        for c in link
    ):
        return False

    try:
        parsed = urlsplit(link)

        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
        )

    except ValueError:
        return False


def matches_keyword(text, words):

    return any(
        re.search(
            r"(?<!\w)" + re.escape(word) + r"(?!\w)",
            text,
            re.I,
        )
        for word in words
    )


def is_relevant(text):

    if matches_keyword(text, RELEVANT_KW):
        return True

    return (
        matches_keyword(text, INSTITUTION_KW)
        and matches_keyword(text, CONTEXT_KW)
        and matches_keyword(text, TECH_CONTEXT_KW)
    )


# =============================================================================
# 6. ADVANCED PERSISTENT DUPLICATE DETECTION
# =============================================================================

TRACKING_PARAMS = {
    "fbclid",
    "gclid",
    "dclid",
    "msclkid",
    "mc_cid",
    "mc_eid",
    "igshid",
    "_hsenc",
    "_hsmi",
    "yclid",
    "gbraid",
    "wbraid",
    "gh_src",
}


STOP_WORDS = {
    "a", "an", "the", "of", "to",
    "for", "in", "on", "at", "by",
    "with", "and", "as", "from",
    "its", "is", "are",
}


EDITORIAL_FILLER = {
    "new",
    "latest",
    "officially",
    "today",
    "just",
}


VERB_VARIANTS = {
    "launches": "launch",
    "launched": "launch",
    "launching": "launch",
    "unveils": "launch",
    "unveiled": "launch",
    "releases": "launch",
    "released": "launch",
    "announces": "announce",
    "announced": "announce",
    "raises": "raise",
    "raised": "raise",
}


def link_key(value):
    """Generate a SHA-256 identifier."""

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def legacy_canonical_key(link):
    """Preserve compatibility with previously stored hashes."""

    parsed = urlsplit(link)

    return link_key(
        urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path,
            parsed.query,
            "",
        ))
    )


def canonical_key(link):
    """
    Remove known marketing tracking parameters.

    Retain article IDs and meaningful query parameters
    to avoid suppressing distinct articles.
    """

    parsed = urlsplit(link)

    pairs = [
        (key, value)
        for key, value in parse_qsl(
            parsed.query,
            keep_blank_values=True,
        )
        if not key.casefold().startswith("utm_")
        and key.casefold() not in TRACKING_PARAMS
    ]

    # Preserve repeated parameter value ordering.
    if len({key for key, _ in pairs}) == len(pairs):
        pairs.sort()

    host = parsed.netloc.lower()

    if host.endswith(":443"):
        host = host[:-4]

    return link_key(
        urlunsplit((
            parsed.scheme.lower(),
            host,
            parsed.path or "/",
            urlencode(pairs, doseq=True),
            "",
        ))
    )


def title_key(title):
    """Exact normalised headline fingerprint."""

    name = unicodedata.normalize(
        "NFKC",
        title,
    ).casefold()

    normalised = " ".join(
        re.findall(r"\w+", name)
    )

    return link_key(
        "title:" + normalised
    )


def story_words(text):
    """
    Conservatively normalise headline wording.

    Retain substantive words, names, numbers,
    qualifications and negations.
    """

    words = re.findall(
        r"\w+",
        unicodedata.normalize(
            "NFKC",
            text,
        ).casefold(),
    )

    return sorted(
        VERB_VARIANTS.get(word, word)
        for word in words
        if word not in STOP_WORDS
        and word not in EDITORIAL_FILLER
    )


def delivery_keys(item):
    """
    Generate fingerprints for successfully delivered stories.

    Identical normalised titles, substantially equivalent
    keyword-based headlines and identical long syndicated
    summaries can identify repeated stories.
    """

    # Generic job titles ("AI Engineer") and recurring course names are
    # not story identities. Match the exact verified listing URL instead.
    if item.get("verified_kind") == "job":
        board, job_id = web_discovery.job_identity(item["link"])
        return {link_key(f"greenhouse-job-v1:{board}:{job_id}")}
    if item.get("verified_kind") == "training":
        return {canonical_key(item["link"])}

    keys = {
        title_key(item["title"])
    }

    words = story_words(
        item["title"]
    )

    # Avoid fuzzy matching on short generic headlines.
    if len(words) >= 6 and len(set(words)) >= 5:

        keys.add(
            link_key(
                "story-v2:" + " ".join(words)
            )
        )

    summary = clean_text(
        item.get("summary", "")
    )

    summary_words = re.findall(
        r"\w+",
        unicodedata.normalize(
            "NFKC",
            summary,
        ).casefold(),
    )

    # Avoid matching short or generic RSS descriptions.
    if (
        len(summary_words) >= 24
        and len(set(summary_words)) >= 15
    ):

        keys.add(
            link_key(
                "summary-v2:"
                + " ".join(summary_words)
            )
        )

    return keys


def url_keys(item):

    link = item["link"]

    return {
        link_key(link),
        legacy_canonical_key(link),
        canonical_key(link),
    }


def item_keys(item):

    return url_keys(item) | delivery_keys(item)


def load_processed_links(migrate=True):
    """
    Read persistent processing history.

    Retain all existing identifiers and migrate
    older raw URL history when required.
    """

    if not HISTORY_FILE.exists():
        return set()

    lines = HISTORY_FILE.read_text(
        encoding="utf-8"
    ).splitlines()

    keys = {
        line
        if re.fullmatch(r"[0-9a-f]{64}", line)
        else link_key(line)
        for line in (
            value.strip()
            for value in lines
        )
        if line
    }

    if migrate and any(
        value.strip()
        and not re.fullmatch(
            r"[0-9a-f]{64}",
            value.strip(),
        )
        for value in lines
    ):

        tmp = HISTORY_FILE.with_suffix(".tmp")

        tmp.write_text(
            "".join(
                key + "\n"
                for key in sorted(keys)
            ),
            encoding="utf-8",
        )

        tmp.replace(HISTORY_FILE)

        logging.info(
            "Converted previous raw link history to SHA-256 IDs."
        )

    return keys


def remember(item, processed, delivered=False, *, uncertain=False):
    """
    Record successfully processed URLs.

    Cross-publisher story fingerprints are recorded
    after confirmed delivery, or a deliberately suppressed ambiguous send.
    An uncertain hold is not a claim of successful delivery.
    """

    keys = url_keys(item)

    if delivered or uncertain:
        keys |= delivery_keys(item)

    new = keys - processed

    if not new:
        return

    merged = processed | new

    tmp = HISTORY_FILE.with_suffix(".tmp")

    # Atomically replace processing history.
    with tmp.open(
        "w",
        encoding="utf-8",
    ) as file:

        file.write(
            "".join(
                key + "\n"
                for key in sorted(merged)
            )
        )

        file.flush()
        os.fsync(file.fileno())

    tmp.replace(HISTORY_FILE)

    processed.update(new)


def already_seen(item, processed):
    """Check existing URL, title and story fingerprints."""

    return bool(
        item_keys(item) & processed
    )


# =============================================================================
# 7. HTTPS SECURITY AND REDIRECT CONTROL
# =============================================================================

class SecureRedirect(HTTPRedirectHandler):

    def redirect_request(
        self,
        req,
        fp,
        code,
        msg,
        headers,
        newurl,
    ):

        if not valid_link(newurl):
            raise ValueError("Unsafe RSS redirect")

        original_host = source_freshness.publisher_host(req.full_url)
        if original_host and source_freshness.publisher_host(newurl) != original_host:
            raise ValueError("Direct publisher feed redirected outside its domain")

        return super().redirect_request(
            req,
            fp,
            code,
            msg,
            headers,
            newurl,
        )


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(
        self,
        req,
        fp,
        code,
        msg,
        headers,
        newurl,
    ):

        raise ValueError(
            "Unexpected Telegram redirect"
        )


# =============================================================================
# 8. STRICT ARTICLE FRESHNESS
# =============================================================================

def fresh_publication(entry, max_age, now=None):
    """
    Require a recent RSS-reported publication date for discovery only.

    Reject:
    - Missing publication dates
    - Updated-only dates
    - Future publication dates
    - Articles older than the maximum allowed age
    """

    date = entry.get("published_parsed")

    if not date:
        return None

    try:

        stamp = timegm(date)

    except (
        TypeError,
        ValueError,
        OverflowError,
    ):

        return None

    now = time.time() if now is None else now

    age = now - stamp

    allowed_age = (
        min(
            max_age,
            MAX_ARTICLE_AGE_DAYS,
        )
        * 86400
    )

    if not 0 <= age <= allowed_age:
        return None

    return (
        stamp,
        time.strftime(
            "%Y-%m-%d",
            date,
        ),
    )


# =============================================================================
# 9. RSS FETCHING
# =============================================================================

def read_feed(url, max_age, on_rate_limit=None):

    opener = build_opener(
        HTTPSHandler(context=SSL_CONTEXT),
        SecureRedirect(),
    )

    req = Request(
        url,
        headers={
            "User-Agent": "AgenticAIAfricaRSS/2.0"
        },
    )

    try:

        with opener.open(
            req,
            timeout=REQUEST_TIMEOUT,
        ) as response:

            raw = response.read(
                MAX_FEED_BYTES + 1
            )

        if len(raw) > MAX_FEED_BYTES:

            raise ValueError(
                "RSS response exceeds size limit"
            )

        feed = feedparser.parse(raw)

        if not feed.entries:

            logging.warning(
                "No RSS entries: %s",
                url,
            )

            return False, []

        items = []

        now = time.time()

        for entry in feed.entries[:MAX_SCANNED_ENTRIES]:

            title = clean_text(
                entry.get("title")
            )

            summary = clean_text(
                entry.get("summary")
                or entry.get("description")
            )

            link = str(
                entry.get("link", "")
            ).strip()

            if not title or not valid_link(link):
                continue

            text = f"{title} {summary}"

            if matches_keyword(text, SKIP_KW):
                continue

            if not is_relevant(text):
                continue

            publication = fresh_publication(
                entry,
                max_age,
                now,
            )

            if publication is None:
                continue

            stamp, published = publication

            source = clean_text(
                (entry.get("source") or {}).get("title")
                or feed.feed.get("title")
                or "RSS feed"
            )

            suffix = " - " + source

            if title.casefold().endswith(
                suffix.casefold()
            ):

                title = title[
                    :-len(suffix)
                ].strip()

            if title:

                items.append({
                    "title": title[:300],
                    "source": source[:160],
                    "summary": summary[:1400],
                    "link": link,
                    "published": published,
                    "_published_ts": stamp,
                })

        # Select the newest eligible articles.
        items.sort(
            key=lambda item: item["_published_ts"],
            reverse=True,
        )

        items = items[:ITEMS_PER_FEED]

        for item in items:
            item.pop("_published_ts", None)

        logging.info(
            "RSS loaded: %s (%d eligible entries)",
            url,
            len(items),
        )

        return True, items

    except HTTPError as exc:

        if exc.code == 429 and on_rate_limit is not None:
            on_rate_limit()

        logging.warning(
            "RSS HTTP %s: %s",
            exc.code,
            url,
        )

        return False, []

    except URLError as exc:

        logging.warning(
            "RSS connection error: %s (%s)",
            url,
            exc.reason,
        )

        return False, []

    except Exception as exc:

        logging.warning(
            "RSS error: %s (%s)",
            url,
            type(exc).__name__,
        )

        return False, []


def interleave(batches):

    return [
        item
        for row in zip_longest(*batches)
        for item in row
        if item is not None
    ]


class GoogleNewsGate:
    """Pace one host; stop remaining requests to it after a 429 in this cycle."""

    def __init__(self):
        self.lock = Lock()
        self.next_start = 0.0
        self.blocked = False

    def block(self):
        self.blocked = True
        logging.warning("Google News rate-limited; holding remaining Google News feeds this cycle.")

    def read(self, url, max_age):
        with self.lock:
            if self.blocked:
                return False, []
            delay = self.next_start - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_start = time.monotonic() + GOOGLE_NEWS_INTERVAL
            return read_feed(url, max_age, on_rate_limit=self.block)


def fetch_rss_candidates(processed, feed_groups=None):

    feed_groups = FEED_GROUPS if feed_groups is None else feed_groups

    # Rotate topic priorities every half-hour.
    slot = int(
        time.time() // CHECK_INTERVAL
    )

    offset = slot % len(feed_groups)

    groups = (
        feed_groups[offset:]
        + feed_groups[:offset]
    )

    group_batches = []

    loaded = 0
    total = 0
    google_gate = GoogleNewsGate()

    with ThreadPoolExecutor(
        max_workers=6
    ) as pool:

        all_futures = []

        for name, max_age, urls in groups:

            n = slot % len(urls)

            urls = urls[n:] + urls[:n]

            total += len(urls)

            futures = [
                pool.submit(
                    google_gate.read if urlsplit(url).hostname == "news.google.com" else read_feed,
                    url,
                    max_age,
                )
                for url in urls
            ]

            all_futures.append(
                (name, futures)
            )

        for name, futures in all_futures:

            batches = []

            for future in futures:

                ok, items = future.result()

                loaded += int(ok)

                batches.append([
                    dict(item, topic=name)
                    for item in items
                ])

            group_batches.append(
                interleave(batches)
            )

    seen = set(processed)

    items = []

    for item in interleave(group_batches):

        if already_seen(item, seen):
            continue

        items.append(item)

        # Deduplicate URL variants during discovery.
        seen.update(
            url_keys(item)
        )

    logging.info(
        "Loaded %d/%d feeds; %d new candidates.",
        loaded,
        total,
        len(items),
    )

    if not loaded:

        raise RuntimeError(
            "No usable RSS feeds. "
            "Check internet and certificates."
        )

    return items


# =============================================================================
# 10. OPENAI RESPONSE VALIDATION
# =============================================================================

def validate_analysis(result):

    if (
        not isinstance(result, dict)
        or set(result)
        != set(ANALYSIS_SCHEMA["required"])
    ):

        raise ValueError(
            "Invalid response fields."
        )

    category = result["category"]
    bullets = result["bullets"]
    location = result["job_location"]
    step = result["next_step"]

    if (
        category not in [
            *CATEGORY_LABELS,
            "reject",
        ]
        or not isinstance(bullets, list)
    ):

        raise ValueError(
            "Invalid category or bullets."
        )

    if category == "reject":

        if (
            bullets
            or location is not None
            or step is not None
        ):

            raise ValueError(
                "Rejected item contains unexpected text."
            )

        return None

    if not 2 <= len(bullets) <= 3:

        raise ValueError(
            "Expected two or three short, nonempty bullets."
        )

    if any(
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 350
        for value in bullets
    ):

        raise ValueError(
            "Expected two or three short, nonempty bullets."
        )

    if category == "job":

        if (
            not isinstance(location, str)
            or not location.strip()
            or len(location) > 350
        ):

            raise ValueError(
                "Job eligibility text missing or too long."
            )

    elif location is not None:

        raise ValueError(
            "job_location must be null for non-jobs."
        )

    if step is not None:

        if (
            not isinstance(step, str)
            or not step.strip()
            or len(step) > 250
        ):

            raise ValueError(
                "Invalid next_step."
            )

    fields = bullets + [
        value
        for value in (location, step)
        if value is not None
    ]

    if any(
        re.search(
            r"https?://|www\.|t\.me/",
            value,
            re.I,
        )
        for value in fields
    ):

        raise ValueError(
            "Unexpected URL in model-generated text."
        )

    return result


# RSS discovery uses direct publisher feeds. Optional search sources join after independent verification.
def fetch_new_items(processed):
    groups = [
        (name, age, [url for url in urls if source_freshness.publisher_host(url)])
        for name, age, urls in FEED_GROUPS
    ]
    groups = [group for group in groups if group[2]]
    candidates = fetch_rss_candidates(processed, groups)
    accepted = []
    rejected = Counter()
    # Fixed budget: no paid model calls and no more than 16 publisher checks.
    # Group interleaving in the RSS collector retains African and global coverage.
    total_checked = 0
    for item in candidates:
        if len(accepted) >= min(MAX_ITEMS_PER_RUN * 2, 12) or total_checked >= 16:
            break
        host = source_freshness.publisher_host(item["link"])
        if not host:
            rejected["untrusted_publisher"] += 1
            continue
        total_checked += 1
        try:
            stamp = source_freshness.verify_article(item["link"], SSL_CONTEXT, timeout=8)
        except source_freshness.SourceRejected as exc:
            rejected[str(exc)] += 1
            continue
        accepted.append(dict(
            item,
            source=host,
            rss_reported_date=item.get("published"),
            published=stamp.astimezone(ZoneInfo("Africa/Lagos")).date().isoformat(),
            original_published_at=stamp.isoformat(),
            original_date_checked=True,
            verified_kind="news",
        ))
    logging.info("Original source check: examined=%d accepted=%d rejected=%s",
                 total_checked, len(accepted), dict(rejected))
    return accepted


# =============================================================================
# 11. OPENAI INTELLIGENCE ANALYSIS
# =============================================================================

async def analyze_with_ai(item, client, prompt):

    try:

        response = await client.chat.completions.create(

            model=OPENAI_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": (prompt + "\nEditorial date in Lagos: " +
                                datetime.now(ZoneInfo("Africa/Lagos")).date().isoformat() +
                                "\nThe RSS-reported date is only a discovery hint. The publisher publication date is not the event date. Reject recycled stories without a supported new development; never present an older event as new merely because of a newer publication date."),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        item,
                        ensure_ascii=False,
                    ),
                },
            ],

            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "rss_analysis",
                    "strict": True,
                    "schema": ANALYSIS_SCHEMA,
                },
            },

            max_completion_tokens=500,
        )

        usage = getattr(
            response,
            "usage",
            None,
        )

        if usage:

            logging.info(
                "OpenAI tokens: input=%s output=%s total=%s",
                usage.prompt_tokens,
                usage.completion_tokens,
                usage.total_tokens,
            )

        choice = response.choices[0]

        message = choice.message

        if (
            choice.finish_reason != "stop"
            or getattr(message, "refusal", None)
            or not message.content
        ):

            raise ValueError(
                "Incomplete or refused AI response."
            )

        result = json.loads(
            message.content
        )

        return validate_analysis(result)

    except Exception as exc:

        status = getattr(
            exc,
            "status_code",
            "unknown",
        )

        raise RuntimeError(
            "OpenAI response failed validation or request: "
            f"{type(exc).__name__}, HTTP={status}. "
            "Cycle stopped."
        ) from None


# =============================================================================
# 12. TELEGRAM MESSAGE FORMATTING
# =============================================================================

def explicit_deadline(item):
    """Only extract unambiguous labelled ISO dates; other dates require review."""
    if item.get("discovery_method") in {"web_search", "tavily", "google_jobs"} or item.get("verified_kind") in {"job", "training"}:
        value = item.get("application_deadline")
        return date.fromisoformat(value) if value else None
    matches = set(re.findall(
        r"\b(?:application deadline|registration deadline|closing date|applications close|deadline)"
        r"\s*[:–—-]?\s*(?:on\s+)?(\d{4}-\d{2}-\d{2})\b",
        f"{item.get('title', '')} {item.get('summary', '')}", re.I,
    ))
    if len(matches) == 1:
        try:
            return date.fromisoformat(matches.pop())
        except ValueError:
            pass
    return None


def format_message(item, analysis, review=False):

    if not valid_link(item["link"]):

        raise ValueError(
            "Invalid article link"
        )

    category = analysis["category"]

    lines = [
        f"<b>{escape(CATEGORY_LABELS[category])}</b>",
        f"<b>{escape(item['title'][:300])}</b>",
        f"<i>📡 Source: {escape(item['source'][:160])}</i>",
    ]

    method = item.get("discovery_method", "rss")
    web = method in {"web_search", "tavily"}
    checked = item.get("original_date_checked") is True
    kind = item.get("verified_kind")
    if item.get("published"):
        date_label = (
            "Employer original posting date (WAT)" if checked and kind == "job" else
            "Publisher publication date (WAT)" if checked else
            "Source date (unverified)" if web else
            "RSS date (unverified)"
        )
        lines.append(f"<i>{date_label}: {escape(item['published'])}</i>")

    if method in {"web_search", "tavily", "google_jobs"}:
        discovery = {"web_search": "Web search (OpenAI)", "tavily": "Web search (Tavily)",
                     "google_jobs": "Google Jobs"}[method]
        lines.append(f"<i>Discovery: {discovery} — original source checked</i>" if checked
                     else f"<i>Discovery: {discovery} — unverified</i>")
    if item.get("verification_note"):
        lines.append(escape(item["verification_note"]))

    if review:

        lines.append(
            "<b>⚠️ Editorial review required "
            "before public sharing.</b>"
        )

    lines.append("")

    lines.extend(
        "• " + escape(value.strip())
        for value in analysis["bullets"]
    )

    if category == "job":

        lines.extend([
            "",
            "<b>Africa &amp; Remote Check:</b>",
            escape(analysis["job_location"]),
        ])

    if category in ACTION_CATEGORIES:
        confirmed_date = explicit_deadline(item)
        if confirmed_date or web or kind == "job":
            deadline = confirmed_date.isoformat() if confirmed_date else "Not specified by source"
            lines.extend(["", "<b>Application deadline:</b>", escape(deadline)])

    if analysis["next_step"]:

        lines.extend([
            "",
            "<b>Next Step:</b>",
            escape(analysis["next_step"]),
        ])

    if category in ACTION_CATEGORIES:

        label = "Read / Apply Here"

    else:

        label = "Read Full Story"

    safe_link = escape(
        item.get("registration_url", item["link"]),
        quote=True,
    )

    lines.extend([
        "",
        f'🔗 <a href="{safe_link}">{label}</a>',
        ("<i>Source-checked listing. Confirm requirements at the original source.</i>"
         if kind in {"job", "training"} else
         "<i>Publisher date checked. AI-assisted summary; confirm details at the source.</i>"
         if checked else
         "<i>Unverified research. Do not treat as a confirmed opportunity.</i>"),
        "⚡ <i>Agentic AI Africa Intelligence</i>",
    ])

    return "\n".join(lines)


# =============================================================================
# 13. TELEGRAM BOT API
# =============================================================================

class TelegramRateLimited(RuntimeError):
    """The API has asked us to defer further sends."""


class TelegramDeliveryUncertain(RuntimeError):
    """A send was attempted but Telegram did not confirm its outcome."""


def telegram_retry_after(result, headers=None):
    """Read bounded, explicit flood-control delay. Do not truncate longer waits."""
    params = result.get("parameters") if isinstance(result, dict) else None
    value = params.get("retry_after") if isinstance(params, dict) else None
    if type(value) is not int and headers is not None:
        header = headers.get("Retry-After")
        if isinstance(header, str) and re.fullmatch(r"[0-9]{1,6}", header):
            value = int(header)
    return value if type(value) is int and 1 <= value <= TELEGRAM_MAX_RETRY_WAIT else None


def telegram_request(token, method, payload=None):
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]+", token):
        raise ValueError("Invalid Telegram token format.")
    if method not in {"getMe", "getChat", "sendMessage"}:
        raise ValueError("Unsupported Telegram operation.")

    sending = method == "sendMessage"
    attempts = 1 if sending else TELEGRAM_READ_ATTEMPTS
    request = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(payload or {}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    for attempt in range(attempts):
        delay = None
        outcome_uncertain = False
        rate_limited = False
        try:
            opener = build_opener(HTTPSHandler(context=SSL_CONTEXT), NoRedirect())
            with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
                raw = response.read(262145)
            if len(raw) > 262144:
                raise ValueError("Telegram response size invalid.")
            result = json.loads(raw)
            if not isinstance(result, dict) or type(result.get("ok")) is not bool:
                raise ValueError("Telegram response invalid.")
            if result["ok"]:
                if not isinstance(result.get("result"), dict):
                    raise ValueError("Telegram result invalid.")
                if sending and type(result["result"].get("message_id")) is not int:
                    raise ValueError("Telegram message confirmation invalid.")
                return result["result"]
            code = result.get("error_code")
            message = "Telegram rejected the request."
            if type(code) is int:
                message = f"Telegram API error {code}."
                if code == 429:
                    rate_limited = True
                    delay = telegram_retry_after(result)
                elif code >= 500 or code == 408:
                    delay = 2 ** attempt
                    outcome_uncertain = True
        except HTTPError as exc:
            message = f"Telegram HTTP {exc.code}."
            if exc.code == 429:
                rate_limited = True
                try:
                    raw = exc.read(32769)
                    details = json.loads(raw) if len(raw) <= 32768 else {}
                except (OSError, ValueError, HTTPException):
                    details = {}
                delay = telegram_retry_after(details, exc.headers)
            elif exc.code >= 500 or exc.code == 408:
                delay = 2 ** attempt
                outcome_uncertain = True
            exc.close()
        except (OSError, ValueError, HTTPException) as exc:
            message = f"Telegram connection/response failed ({type(exc).__name__})."
            outcome_uncertain = True
            reason = exc.reason if isinstance(exc, URLError) else exc
            # Certificate problems are not solved by retrying or disabling TLS.
            if not isinstance(reason, ssl.SSLCertVerificationError):
                delay = 2 ** attempt

        # Never automatically retry sendMessage, even on rate limiting.
        if sending and rate_limited:
            raise TelegramRateLimited(message + " Further sends deferred.") from None
        if sending and outcome_uncertain:
            raise TelegramDeliveryUncertain(message + " Delivery unconfirmed; not retried.") from None
        if delay is not None and not sending and attempt + 1 < attempts:
            logging.warning("Telegram %s temporarily unavailable; retrying read-only request in %ds.", method, delay)
            time.sleep(delay)
            continue
        raise RuntimeError(message) from None


async def send_to_telegram(token, channel, message):

    await asyncio.to_thread(

        telegram_request,

        token,

        "sendMessage",

        {
            "chat_id": channel,
            "text": message,
            "parse_mode": "HTML",
            "link_preview_options": {
                "is_disabled": True,
            },
        },
    )


# =============================================================================
# 14. SINGLE RSS PROCESSING CYCLE
# =============================================================================

def research_topic(now):
    # A calendar-day rotation varies even with a fixed publication hour.
    topics = ("agentic_ai", "africa_ai", "job", "training")
    return topics[now.astimezone(ZoneInfo("Africa/Lagos")).date().toordinal() % len(topics)]


def collect_google_jobs(processed, now):
    """One optional SerpApi search; only direct employer records can enter."""
    import google_jobs
    key = (os.getenv("SERPAPI_API_KEY") or "").strip()
    if not key:
        logging.warning("Google Jobs enabled but SERPAPI_API_KEY is missing; no search.")
        return []
    query = tuple(google_jobs.QUERIES)[now.astimezone(ZoneInfo("Africa/Lagos")).date().toordinal()
                                      % len(google_jobs.QUERIES)]
    rows = google_jobs.search_jobs(key, query)
    accepted = []
    rejected = Counter()
    for candidate in verified_candidates.direct_job_candidates(rows):
        if url_keys(candidate) & processed:
            continue
        try:
            item = verified_candidates.verify_job(candidate, now)
            if not already_seen(item, processed):
                accepted.append(item)
        except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
            reason = str(exc) if isinstance(exc, source_freshness.SourceRejected) else type(exc).__name__
            rejected[reason] += 1
    logging.info("Google Jobs verification: returned=%d accepted=%d rejected=%s",
                 len(rows), len(accepted), dict(rejected))
    return accepted


def opportunity_analysis(item):
    """Deterministic source facts, not an LLM inference about availability."""
    if item["verified_kind"] == "job":
        return {
            "category": "job", "bullets": [
                f"{item['source']} lists this role in {item['job_location_checked']}.",
                "The official employer listing was returned during the check.",
            ],
            "job_location": f"Employer-stated location: {item['job_location_checked']}. Work authorisation is not guaranteed.",
            "next_step": "Review the employer's requirements and apply only through the direct employer link.",
        }
    return {
        "category": "training", "bullets": [
            f"Online event starts {item['training_start']}; provider-stated eligible region: {item['training_region']}.",
            f"Registration fee: {item['training_cost']}.",
        ],
        "job_location": None,
        "next_step": "Check registration and certification terms on the official provider page.",
    }


def verified_for_delivery(item, now=None):
    # Evidence markers are only produced by independent verification adapters.
    kind = item.get("verified_kind")
    if item.get("original_date_checked") is not True or kind not in {"news", "job", "training"}:
        return False
    now = now or datetime.now(timezone.utc)
    try:
        stamp = source_freshness.parse_publication(item["original_published_at"])
        if not timedelta(0) <= now - stamp <= timedelta(days=7 if kind == "job" else 3):
            return False
        deadline = item.get("application_deadline")
        if deadline and date.fromisoformat(deadline) < now.astimezone(ZoneInfo("Africa/Lagos")).date():
            return False
        for key in ("application_deadline_at", "training_start_at"):
            if item.get(key) and source_freshness.parse_publication(item[key]) <= now:
                return False
    except (ValueError, TypeError, KeyError, OverflowError):
        return False
    return True


async def collect_verified_web(client, topic, provider, processed, now):
    """Select exactly one discovery provider, then share the original-source gate."""
    if provider == "tavily":
        candidates = await asyncio.to_thread(
            tavily_discovery.discover, os.getenv("TAVILY_API_KEY"), topic, now)
    elif provider == "openai":
        candidates = await asyncio.wait_for(
            web_discovery.discover(client, WEB_SEARCH_MODEL, topic), timeout=110)
    else:
        raise ValueError("Unsupported web search provider")
    research, rejected = [], Counter()
    for candidate in candidates[:tavily_discovery.MAX_CANDIDATES if provider == "tavily" else 3]:
        try:
            if url_keys(candidate) & processed:
                rejected["previously_processed"] += 1
                continue
            item = await asyncio.to_thread(
                verified_candidates.verify_web, candidate, SSL_CONTEXT, now)
            item["discovery_method"] = "tavily" if provider == "tavily" else "web_search"
            if item["verified_kind"] == "news" and not is_relevant(f"{item['title']} {item['summary']}"):
                rejected["irrelevant"] += 1
                continue
            if already_seen(item, processed):
                rejected["previously_processed"] += 1
                continue
            research.append(item)
        except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
            reason = str(exc) if isinstance(exc, source_freshness.SourceRejected) else type(exc).__name__
            rejected[reason] += 1
        if len(research) >= 3:
            break
    logging.info("Web original-source verification: provider=%s accepted=%d rejected=%s",
                 provider, len(research), dict(rejected))
    return research


async def process_feeds(
    token, channel, review_channel, client, prompt, processed, stop, dry_run,
    *, web_search=False, web_only=False, web_topic=None, google_jobs=False,
    preview_to_review=False, web_provider="openai",
):
    if dry_run:
        processed = set(processed)
    if preview_to_review and (not dry_run or not review_channel):
        raise ValueError("Private preview requires explicit preview mode and a dedicated channel.")

    now = datetime.now(timezone.utc)
    rss, research, jobs = [], [], []
    rss_failed = False
    if not web_only:
        try:
            rss = await asyncio.to_thread(fetch_new_items, processed)
        except RuntimeError:
            rss_failed = True
            logging.warning("Publisher RSS unavailable; independent discovery can continue.")
            if not (web_search or google_jobs):
                raise
    if web_search:
        try:
            research = await collect_verified_web(
                client, web_topic or research_topic(now), web_provider, processed, now)
        except Exception as exc:
            # Tavily diagnostics are deliberately sanitized; never log raw provider output.
            reason = str(exc) if isinstance(exc, tavily_discovery.TavilyUnavailable) else type(exc).__name__
            logging.warning("Web discovery unavailable (%s); other sources continue.", reason)
            if web_only and not google_jobs:
                raise RuntimeError("Web-only preview failed; no publication.") from None
    if google_jobs:
        try:
            jobs = await asyncio.to_thread(collect_google_jobs, processed, now)
        except Exception as exc:
            logging.warning("Google Jobs unavailable (%s); other sources continue.", type(exc).__name__)
    if rss_failed and not (research or jobs):
        raise RuntimeError("Publisher RSS unavailable and no verified alternative candidates.")

    # Shared history, rotate source priority, and deduplicate across discovery methods.
    batches = [rss, research, jobs]
    slot = now.astimezone(ZoneInfo("Africa/Lagos")).date().toordinal() % len(batches)
    items = interleave(batches[slot:] + batches[:slot])
    limit = min(3, MAX_ITEMS_PER_RUN)
    attempts = published = reviewed = rejected = ai_calls = withheld = 0
    editor_available = True
    logging.info("Unified cycle: rss=%d web=%d jobs=%d; candidate limit=%d",
                 len(rss), len(research), len(jobs), limit)
    for item in items:
        if stop.is_set() or attempts >= limit:
            break
        if already_seen(item, processed):
            logging.info("Skipped previously delivered or processed story.")
            continue
        if not verified_for_delivery(item):
            withheld += 1
            logging.info("Withheld candidate: independent source proof unavailable.")
            continue

        attempts += 1
        kind = item["verified_kind"]
        if kind in {"job", "training"}:
            analysis = opportunity_analysis(item)
        else:
            if not editor_available:
                withheld += 1
                continue
            ai_calls += 1
            try:
                analysis = await analyze_with_ai(item, client, prompt)
            except RuntimeError:
                editor_available = False
                withheld += 1
                logging.warning("Editorial API unavailable; remaining verified jobs and training may continue without model calls.")
                continue
        if analysis is None:
            rejected += 1
            logging.info("Rejected candidate by editorial relevance.")
            if not dry_run:
                remember(item, processed)
            continue

        # A recent article alone does not prove a job, grant, contract or course
        # is accepting applications. Only supported structured proof can pass.
        if kind == "news" and analysis["category"] in ACTION_CATEGORIES:
            withheld += 1
            logging.info("Withheld opportunity: no supported independent application verification.")
            if not dry_run:
                remember(item, processed)
            continue
        if not verified_for_delivery(item):
            withheld += 1
            logging.info("Withheld candidate: source date or deadline no longer valid.")
            continue
        message = format_message(item, analysis, review=preview_to_review)
        if dry_run:
            print("\n" + unescape(re.sub(r"<[^>]+>", "", message)))
            print("Original link:", item["link"])
            if preview_to_review:
                await send_to_telegram(token, review_channel, "<b>PRIVATE TEST PREVIEW — not published</b>\n" + message)
                reviewed += 1
            processed.update(item_keys(item))
            continue

        # Live automatic delivery has precisely one destination: the public channel.
        try:
            await send_to_telegram(token, channel, message)
        except TelegramRateLimited:
            logging.warning("Telegram flood control; stopping cycle without recording unaccepted send.")
            raise
        except TelegramDeliveryUncertain:
            remember(item, processed, uncertain=True)
            logging.error("Unconfirmed Telegram delivery; candidate held by hash. Check Telegram manually.")
            raise
        remember(item, processed, delivered=True)
        published += 1
        logging.info("Delivered (public): %s", item["title"])
        try:
            await asyncio.wait_for(stop.wait(), timeout=2)
        except asyncio.TimeoutError:
            pass

    logging.info("Cycle completed: analyzed=%d AI_calls=%d public=%d review=%d rejected=%d withheld=%d preview=%s",
                 attempts, ai_calls, published, reviewed, rejected, withheld, dry_run)


# =============================================================================
# 15. TELEGRAM CHANNEL VALIDATION
# =============================================================================

def channel_value(value):

    value = (
        value or ""
    ).strip()

    if not value:
        return None

    if re.fullmatch(
        r"-?\d+",
        value,
    ):

        return int(value)

    if re.fullmatch(
        r"@[A-Za-z0-9_]{5,32}",
        value,
    ):

        return value

    raise ValueError(
        "Use a Telegram @channel_username "
        "or numeric chat ID."
    )


# =============================================================================
# 16. MAIN APPLICATION
# =============================================================================

async def main():

    parser = argparse.ArgumentParser(
        description="Agentic AI Africa Intelligence"
    )

    mode = parser.add_mutually_exclusive_group()

    mode.add_argument(
        "--test",
        action="store_true",
        help="One public Telegram test; no AI",
    )

    mode.add_argument(
        "--feeds-only",
        action="store_true",
        help="Check RSS without AI or posting",
    )

    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview up to three paid AI analyses",
    )

    mode.add_argument(
        "--once",
        action="store_true",
        help="Run one cycle then exit",
    )

    mode.add_argument("--verify-sources", action="store_true",
                      help="Check publisher dates without AI, Telegram or history writes")
    mode.add_argument("--verify-tavily", action="store_true",
                      help="One Tavily search plus original-source checks; no OpenAI, Telegram or history writes")
    mode.add_argument("--test-review", action="store_true",
                      help="Send one private Telegram connectivity test; no AI")
    mode.add_argument("--review-preview", action="store_true",
                      help="Send up to three previews privately; no history writes")
    parser.add_argument("--web-search", action="store_true",
                        help="Enable bounded live web discovery for this run")
    parser.add_argument("--web-only", action="store_true",
                        help="Skip RSS for a web-only preview")
    parser.add_argument("--web-provider", choices=("openai", "tavily"),
                        default=os.getenv("WEB_SEARCH_PROVIDER") or "openai",
                        help="Choose one web provider; no automatic paid fallback")
    parser.add_argument("--web-topic", choices=sorted(web_discovery.TOPICS))
    parser.add_argument("--google-jobs", action="store_true",
                        help="One optional SerpApi search; verify direct employer listings")
    args = parser.parse_args()
    preview = args.dry_run or args.review_preview
    if args.web_search and args.web_provider not in {"openai", "tavily"}:
        parser.error("WEB_SEARCH_PROVIDER must be openai or tavily")
    if args.verify_tavily and (args.web_search or args.web_only or args.google_jobs):
        parser.error("--verify-tavily is a standalone source check; only --web-topic may be added")
    if args.google_jobs and not (args.once or preview):
        parser.error("--google-jobs requires --once, --dry-run or --review-preview")
    if args.web_only and not (preview and args.web_search):
        parser.error("--web-only requires --web-search and a preview mode")
    if args.web_topic and not (args.web_search or args.verify_tavily):
        parser.error("--web-topic requires --web-search or --verify-tavily")
    if args.web_search and (args.test or args.test_review or args.feeds_only or args.verify_sources or not (preview or args.once)):
        parser.error("--web-search requires --once, --dry-run or --review-preview")

    if args.verify_tavily:
        now = datetime.now(timezone.utc)
        try:
            items = await collect_verified_web(
                None, args.web_topic or research_topic(now), "tavily",
                load_processed_links(migrate=False), now)
        except tavily_discovery.TavilyUnavailable as exc:
            raise RuntimeError(str(exc)) from None
        for item in items:
            print(f'{item["published"]} | {item["verified_kind"]} | {item["title"]} | {item["link"]}')
        print(f"Tavily source-checked candidates: {len(items)}")
        print("One Tavily search. No OpenAI, Telegram or history writes.")
        return

    if args.verify_sources:
        items = await asyncio.to_thread(fetch_new_items, load_processed_links(migrate=False))
        for item in items:
            print(f'{item["published"]} | {item["title"]} | {item["link"]}')
        print(f"Publisher-date checked candidates: {len(items)}")
        print("No AI, Telegram or history writes.")
        return

    # RSS-only connectivity test; not a publication readiness check.
    if args.feeds_only:

        processed = load_processed_links(
            migrate=False
        )

        items = await asyncio.to_thread(
            fetch_rss_candidates,
            processed,
        )

        print("RSS connectivity only; original publication dates NOT checked.")
        for item in items[:10]:

            print(
                f'{item["topic"]}: {item["title"]}'
            )

        return

    if not (args.once or args.dry_run or args.review_preview or args.test or args.test_review):
        parser.error("Choose --once for one intentional live cycle, or --verify-sources for a free date check.")

    # Telegram configuration.
    token = os.getenv(
        "telegram_bot_token",
        "",
    ).strip()

    channel = channel_value(
        os.getenv("telegram_channel_username")
        or os.getenv("telegram_channel")
    )

    private_requested = args.test_review or args.review_preview
    review_channel = channel_value(os.getenv("telegram_review_channel")) if private_requested else None
    if private_requested and review_channel is None:
        raise ValueError("Configure a dedicated telegram_review_channel; LinkedIn review is not a fallback.")

    if not args.dry_run:
        if not token or channel is None:
            raise ValueError("Configure telegram_bot_token and telegram_channel_username.")
        bot = await asyncio.to_thread(telegram_request, token, "getMe")
        logging.info("Telegram bot authenticated: @%s", bot["username"])
        public_chat = await asyncio.to_thread(telegram_request, token, "getChat", {"chat_id": channel})
        if (public_chat.get("type") != "channel"
                or (isinstance(channel, int) and not (public_chat.get("username") or public_chat.get("active_usernames")))):
            raise RuntimeError("Configure the public Telegram channel, not a private destination.")
        channel = public_chat["id"]
        if private_requested:
            private_chat = await asyncio.to_thread(telegram_request, token, "getChat", {"chat_id": review_channel})
            if (channel == private_chat["id"] or private_chat.get("type") != "channel"
                    or private_chat.get("username") or private_chat.get("active_usernames")):
                raise RuntimeError("Private channel validation failed; no message sent.")
            linkedin = channel_value(os.getenv("linkedin_review_chat_id"))
            if linkedin is not None:
                linkedin_chat = await asyncio.to_thread(telegram_request, token, "getChat", {"chat_id": linkedin})
                if linkedin_chat["id"] == private_chat["id"]:
                    raise RuntimeError("Use a separate research channel, not the LinkedIn editorial channel.")
            review_channel = private_chat["id"]

    # Telegram connectivity test.
    if args.test or args.test_review:

        await asyncio.to_thread(

            telegram_request,

            token,

            "sendMessage",

            {
                "chat_id": review_channel if args.test_review else channel,
                "text": ("✅ PRIVATE REVIEW TEST — Agentic AI Africa Intelligence."
                         if args.test_review else
                         "✅ Agentic AI Africa Intelligence is connected."),
            },
        )

        logging.info(
            "Test message delivered."
        )

        return

    # OpenAI configuration.
    api_key = os.getenv(
        "openai_api_key",
        "",
    ).strip()

    if not api_key:

        raise ValueError(
            "Set openai_api_key in .env "
            "or GitHub Actions secrets."
        )

    prompt = PROMPT_FILE.read_text(
        encoding="utf-8"
    ).strip()

    if not prompt:

        raise ValueError(
            "Prompt file is empty."
        )

    # Load the existing history even for previews.
    processed = load_processed_links(
        migrate=not preview
    )

    stop = asyncio.Event()

    loop = asyncio.get_running_loop()

    def shutdown(*_):

        loop.call_soon_threadsafe(
            stop.set
        )

    signal.signal(
        signal.SIGINT,
        shutdown,
    )

    signal.signal(
        signal.SIGTERM,
        shutdown,
    )

    async with AsyncOpenAI(
        api_key=api_key,
        timeout=40,
        max_retries=0,
    ) as client:

        logging.info(
            "OpenAI model=%s; max analyses=%d",
            OPENAI_MODEL,
            MAX_ITEMS_PER_RUN,
        )

        if not stop.is_set():
            await process_feeds(
                token, channel, review_channel, client, prompt, processed,
                stop, preview, web_search=args.web_search, web_only=args.web_only,
                web_topic=args.web_topic, google_jobs=args.google_jobs, preview_to_review=args.review_preview,
                web_provider=args.web_provider,
            )

    logging.info(
        "Agentic AI Africa stopped."
    )


# =============================================================================
# 17. APPLICATION ENTRY POINT
# =============================================================================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        pass

    except Exception as exc:

        logging.error(
            "Bot stopped: %s",
            exc,
        )

        raise SystemExit(1)