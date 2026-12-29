#!/usr/bin/env python3
"""Agentic AI Africa: RSS intelligence and Telegram publishing."""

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

from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from html import escape, unescape
from itertools import zip_longest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit, urlunsplit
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

CHECK_INTERVAL = 30 * 60
MAX_ITEMS_PER_RUN = int(os.getenv("max_items_per_run") or "5")

ITEMS_PER_FEED = 8
REQUEST_TIMEOUT = 20
MAX_FEED_BYTES = 2 * 1024 * 1024

SSL_CONTEXT = ssl.create_default_context()
SSL_CONTEXT.load_verify_locations(cafile=certifi.where())

if not 1 <= MAX_ITEMS_PER_RUN <= 20:
    raise ValueError(
        "max_items_per_run must be between 1 and 20."
    )


# =============================================================================
# 2. CONTENT CATEGORIES AND STRUCTURED OUTPUT SCHEMA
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

REVIEW_CATEGORIES = ACTION_CATEGORIES | {
    "ai_business",
    "ai_governance",
    "public_sector_ai",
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
            "enum": [*CATEGORY_LABELS, "reject"],
        },
        "bullets": {
            "type": "array",
            "items": {"type": "string"},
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
    return "https://news.google.com/rss/search?" + urlencode({
        "q": query,
        "hl": f"en-{country}",
        "gl": country,
        "ceid": f"{country}:en",
    })


# Format:
# Topic name, maximum article age in days, list of RSS URLs.

FEED_GROUPS = [

    # Nigeria and African AI ecosystem
    ("Africa & Nigeria", 14, [
        google_news(
            '("AI" OR "artificial intelligence") '
            '("Nigeria" OR "Africa") when:7d',
            "NG",
        ),
        "https://techcabal.com/feed/",
        "https://disruptafrica.com/feed/",
    ]),

    # Agentic AI and enterprise implementation
    ("Agentic & enterprise AI", 14, [
        google_news(
            '("agentic AI" OR "AI agents" OR "LLM engineering") '
            'when:7d'
        ),
        google_news(
            '("enterprise AI" OR "AI agents") '
            '(deployment OR automation OR adoption) when:7d'
        ),
    ]),

    # Global industry, research and emerging trends
    ("Industry & trends", 14, [
        "https://techcrunch.com/category/artificial-intelligence/feed/",
        "https://huggingface.co/blog/feed.xml",
        google_news(
            '("AI models" OR "AI research" OR "multimodal AI" '
            'OR "AI trends") when:7d'
        ),
    ]),

    # Startups, funding, acquisitions and investments
    ("Startups & funding", 14, [
        google_news(
            '("AI startup" OR "AI startups" OR "artificial intelligence") '
            '(funding OR startups OR investment OR acquisition OR launch) '
            '(Nigeria OR Africa) when:14d',
            "NG",
        ),
        google_news(
            '("AI startup" OR "enterprise AI") '
            '(funding OR revenue OR acquisition OR expansion) when:7d'
        ),
    ]),

    # Courses, certifications, training and grants
    ("Training & grants", 30, [
        google_news(
            '("AI course" OR "AI bootcamp" OR "AI certification" '
            'OR "AI training") '
            '(free OR scholarship OR certificate OR voucher) when:30d'
        ),
        google_news(
            '("AI" OR "machine learning") '
            '(fellowship OR grant OR accelerator OR hackathon OR training) '
            '(Nigeria OR Africa) when:30d',
            "NG",
        ),
        google_news(
            '("AI" OR "Claude" OR "agentic AI") '
            '(course OR training OR certificate) '
            '(site:academy.openai.com OR site:academy.claude.com '
            'OR site:academy.langchain.com OR site:deeplearning.ai '
            'OR site:nitda.gov.ng) when:30d'
        ),
        google_news(
            '(NITDA OR NCAIR OR 3MTT OR "African Union" OR "Smart Africa") '
            '("digital skills" OR "AI" OR "technical training") '
            '(training OR certification OR scholarship OR fellowship) '
            'when:30d',
            "NG",
        ),
    ]),

    # AI jobs, remote roles and emerging engineering careers
    ("AI jobs", 14, [
        "https://weworkremotely.com/remote-jobs.rss",
        google_news(
            '("AI engineer" OR "machine learning" '
            'OR "AI agent developer" OR "LLM engineer") '
            '(remote OR jobs OR hiring) when:7d'
        ),
        google_news(
            '("forward deployed engineer" OR "forward-deployed engineer" '
            'OR "forward deployed AI engineer" OR "AI solutions engineer") '
            '("AI" OR "LLM" OR "agentic") '
            '(remote OR hiring OR jobs) when:14d'
        ),
        google_news(
            '("AI" OR "machine learning" OR "data science") '
            '(job OR hiring OR internship) '
            '(Nigeria OR Africa) when:14d',
            "NG",
        ),
    ]),

    # Government, governance and commercial opportunities
    ("Government, governance & contracts", 30, [
        google_news(
            '("AI" OR "artificial intelligence") '
            '(regulation OR governance OR strategy OR security) when:14d'
        ),
        google_news(
            '("AI" OR "artificial intelligence") '
            '(government OR procurement OR tender '
            'OR "implementation partner" OR "request for proposal" '
            'OR "expression of interest") '
            '(Nigeria OR Africa) when:30d',
            "NG",
        ),
        google_news(
            '("AI" OR "artificial intelligence") '
            '(site:nitda.gov.ng OR site:au.int '
            'OR site:bpp.gov.ng OR site:ndpc.gov.ng) when:30d',
            "NG",
        ),
    ]),

    # AI creator tools
    ("Creator tools", 14, [
        google_news(
            '("AI video" OR "AI image generation" '
            'OR "AI voice" OR "AI content creation") when:7d'
        ),
    ]),
]


# =============================================================================
# 4. KEYWORD FILTERING
# =============================================================================

# General funding, jobs, contracts and training keywords must not
# independently qualify unrelated stories.

RELEVANT_KW = [

    # CORE AI AND MACHINE LEARNING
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

    # AGENTIC AI AND ENGINEERING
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

    # AI MODELS, FRAMEWORKS AND DEVELOPMENT TOOLS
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

    # ENTERPRISE AI AND EMERGING TRENDS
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

    # AI STARTUPS, BUSINESS, FUNDING AND INVESTMENT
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

    # GOVERNMENT, POLICY, GOVERNANCE AND CONTRACTS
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

    # AI JOBS AND EMERGING CAREERS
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

    # TRAINING, CERTIFICATIONS AND OPPORTUNITIES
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

    # AFRICAN AND NIGERIAN AI ECOSYSTEM
    "nigerian ai",
    "african ai",
    "ai in africa",
    "ai in nigeria",
    "africa ai",
    "nigeria ai",

    # AI CONTENT CREATION AND CREATOR TOOLS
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


# General business and opportunity keywords.
# These require relevant institutional and technical context
# when no direct AI-specific keyword is present.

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


# Priority Nigerian and African institutions.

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


# Additional technology context.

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


# Unwanted content.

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
# 5. TEXT CLEANING, KEYWORDS AND LINK VALIDATION
# =============================================================================

def clean_text(value):
    value = unescape(str(value or ""))
    value = re.sub(r"<[^>]+>", " ", value)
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
    """Select AI content and relevant institutional opportunities."""

    if matches_keyword(text, RELEVANT_KW):
        return True

    return (
        matches_keyword(text, INSTITUTION_KW)
        and matches_keyword(text, CONTEXT_KW)
        and matches_keyword(text, TECH_CONTEXT_KW)
    )


# =============================================================================
# 6. PERSISTENT DUPLICATE DETECTION
# =============================================================================

def link_key(value):
    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def canonical_key(link):

    parsed = urlsplit(link)

    # Preserve query parameters because they can identify
    # different articles. Remove only the fragment.

    return link_key(
        urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path,
            parsed.query,
            "",
        ))
    )


def title_key(title):

    name = unicodedata.normalize(
        "NFKC",
        title,
    ).casefold()

    normalized = " ".join(
        re.findall(r"\w+", name)
    )

    return link_key("title:" + normalized)


def load_processed_links(migrate=True):

    if not HISTORY_FILE.exists():
        return set()

    lines = HISTORY_FILE.read_text(
        encoding="utf-8"
    ).splitlines()

    keys = {
        line if re.fullmatch(r"[0-9a-f]{64}", line)
        else link_key(line)
        for line in (s.strip() for s in lines)
        if line
    }

    if migrate and any(
        s.strip() and not re.fullmatch(r"[0-9a-f]{64}", s.strip())
        for s in lines
    ):
        tmp = HISTORY_FILE.with_suffix(".tmp")

        tmp.write_text(
            "".join(k + "\n" for k in sorted(keys)),
            encoding="utf-8",
        )

        tmp.replace(HISTORY_FILE)

        logging.info(
            "Converted previous raw link history to SHA-256 IDs."
        )

    return keys


def remember(item, processed, delivered=False):

    keys = {
        link_key(item["link"]),
        canonical_key(item["link"]),
    }

    if delivered:
        keys.add(title_key(item["title"]))

    new = keys - processed

    if new:

        with HISTORY_FILE.open("a", encoding="utf-8") as file:

            file.write(
                "".join(k + "\n" for k in sorted(new))
            )

            file.flush()
            os.fsync(file.fileno())

        processed.update(new)


def already_seen(item, processed):

    keys = {
        link_key(item["link"]),
        canonical_key(item["link"]),
        title_key(item["title"]),
    }

    return bool(keys & processed)


# =============================================================================
# 7. HTTPS SECURITY AND REDIRECT CONTROL
# =============================================================================

class SecureRedirect(HTTPRedirectHandler):

    def redirect_request(
        self, req, fp, code, msg, headers, newurl
    ):

        if not valid_link(newurl):
            raise ValueError("Unsafe RSS redirect")

        return super().redirect_request(
            req, fp, code, msg, headers, newurl
        )


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(
        self, req, fp, code, msg, headers, newurl
    ):

        raise ValueError(
            "Unexpected Telegram redirect"
        )


# =============================================================================
# 8. RSS FETCHING
# =============================================================================

def read_feed(url, max_age):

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

            raw = response.read(MAX_FEED_BYTES + 1)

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

        for entry in feed.entries[:ITEMS_PER_FEED]:

            title = clean_text(entry.get("title"))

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

            # Reject reliably dated stale content.
            # Unknown dates are not invented.

            date = (
                entry.get("published_parsed")
                or entry.get("updated_parsed")
            )

            published = None

            if date:

                stamp = timegm(date)

                if (
                    time.time() - stamp > max_age * 86400
                    or stamp > time.time() + 86400
                ):
                    continue

                published = time.strftime(
                    "%Y-%m-%d",
                    date,
                )

            source = clean_text(
                (entry.get("source") or {}).get("title")
                or feed.feed.get("title")
                or "RSS feed"
            )

            suffix = " - " + source

            if title.casefold().endswith(
                suffix.casefold()
            ):
                title = title[:-len(suffix)].strip()

            if title:

                items.append({
                    "title": title[:300],
                    "source": source[:160],
                    "summary": summary[:1400],
                    "link": link,
                    "published": published,
                })

        logging.info(
            "RSS loaded: %s (%d eligible entries)",
            url,
            len(items),
        )

        return True, items

    except HTTPError as exc:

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


def fetch_new_items(processed):

    # Rotate topic priorities every half-hour.
    # This helps prevent one topic from dominating.

    slot = int(time.time() // CHECK_INTERVAL)

    offset = slot % len(FEED_GROUPS)

    groups = (
        FEED_GROUPS[offset:]
        + FEED_GROUPS[:offset]
    )

    group_batches = []

    loaded = 0
    total = 0

    with ThreadPoolExecutor(max_workers=6) as pool:

        all_futures = []

        for name, max_age, urls in groups:

            n = slot % len(urls)

            urls = urls[n:] + urls[:n]

            total += len(urls)

            futures = [
                pool.submit(read_feed, url, max_age)
                for url in urls
            ]

            all_futures.append((name, futures))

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

        seen.update({
            link_key(item["link"]),
            canonical_key(item["link"]),
        })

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
# 9. OPENAI RESPONSE VALIDATION
# =============================================================================

def validate_analysis(result):

    if (
        not isinstance(result, dict)
        or set(result) != set(ANALYSIS_SCHEMA["required"])
    ):

        raise ValueError(
            "Invalid response fields."
        )

    category = result["category"]
    bullets = result["bullets"]
    location = result["job_location"]
    step = result["next_step"]

    if (
        category not in [*CATEGORY_LABELS, "reject"]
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
        not isinstance(x, str)
        or not x.strip()
        or len(x) > 350
        for x in bullets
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

    # Prevent model-generated text from adding external links.

    fields = bullets + [
        x for x in (location, step)
        if x is not None
    ]

    if any(
        re.search(
            r"https?://|www\.|t\.me/",
            x,
            re.I,
        )
        for x in fields
    ):

        raise ValueError(
            "Unexpected URL in model-generated text."
        )

    return result


# =============================================================================
# 10. OPENAI INTELLIGENCE ANALYSIS
# =============================================================================

async def analyze_with_ai(item, client, prompt):

    try:

        response = await client.chat.completions.create(

            model=OPENAI_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": prompt,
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

        result = json.loads(message.content)

        return validate_analysis(result)

    except Exception as exc:

        status = getattr(
            exc,
            "status_code",
            "unknown",
        )

        raise RuntimeError(
            f"OpenAI response failed validation or request: "
            f"{type(exc).__name__}, HTTP={status}. Cycle stopped."
        ) from None


# =============================================================================
# 11. TELEGRAM MESSAGE FORMATTING
# =============================================================================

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

    if item.get("published"):

        lines.append(
            f"<i>📅 RSS date: "
            f"{escape(item['published'])}</i>"
        )

    if review:

        lines.append(
            "<b>⚠️ Editorial review required "
            "before public sharing.</b>"
        )

    lines.append("")

    lines.extend(
        "• " + escape(x.strip())
        for x in analysis["bullets"]
    )

    # Africa & Remote Check appears ONLY for job posts.

    if category == "job":

        lines.extend([
            "",
            "<b>Africa &amp; Remote Check:</b>",
            escape(analysis["job_location"]),
        ])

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
        item["link"],
        quote=True,
    )

    lines.extend([
        "",
        f'🔗 <a href="{safe_link}">{label}</a>',
        "<i>AI-assisted RSS summary. "
        "Confirm details at the source.</i>",
        "⚡ <i>Agentic AI Africa Intelligence</i>",
    ])

    return "\n".join(lines)


# =============================================================================
# 12. TELEGRAM BOT API AND ERROR HANDLING
# =============================================================================

def telegram_request(token, method, payload=None):

    if not re.fullmatch(
        r"\d+:[A-Za-z0-9_-]+",
        token,
    ):

        raise ValueError(
            "Invalid Telegram token format."
        )

    request = Request(

        f"https://api.telegram.org/bot{token}/{method}",

        data=json.dumps(
            payload or {}
        ).encode("utf-8"),

        headers={
            "Content-Type": "application/json"
        },

        method="POST",
    )

    try:

        opener = build_opener(
            HTTPSHandler(context=SSL_CONTEXT),
            NoRedirect(),
        )

        with opener.open(
            request,
            timeout=REQUEST_TIMEOUT,
        ) as response:

            result = json.load(response)

    except HTTPError as exc:

        raise RuntimeError(
            f"Telegram HTTP {exc.code}; "
            "check bot permissions and channel."
        ) from None

    except URLError as exc:

        reason = str(exc.reason).replace(
            token,
            "[REDACTED]",
        )

        raise RuntimeError(
            f"Telegram connection failed: {reason}"
        ) from None

    except Exception as exc:

        raise RuntimeError(
            f"Telegram connection failed: "
            f"{type(exc).__name__}"
        ) from None

    if not result.get("ok"):

        raise RuntimeError(
            "Telegram rejected the request."
        )

    return result["result"]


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
                "is_disabled": True
            },
        },
    )


# =============================================================================
# 13. SINGLE RSS PROCESSING CYCLE
# =============================================================================

async def process_feeds(
    token,
    channel,
    review_channel,
    client,
    prompt,
    processed,
    stop,
    dry_run,
):

    items = await asyncio.to_thread(
        fetch_new_items,
        processed,
    )

    limit = (
        min(3, MAX_ITEMS_PER_RUN)
        if dry_run
        else MAX_ITEMS_PER_RUN
    )

    attempts = 0
    published = 0
    reviewed = 0
    rejected = 0

    logging.info(
        "AI analysis limit: %d",
        limit,
    )

    for item in items:

        if stop.is_set():
            break

        if attempts >= limit:
            break

        if already_seen(item, processed):
            continue

        attempts += 1

        analysis = await analyze_with_ai(
            item,
            client,
            prompt,
        )

        if analysis is None:

            rejected += 1

            logging.info(
                "Rejected: %s",
                item["title"],
            )

            if not dry_run:

                remember(
                    item,
                    processed,
                )

            continue

        review = bool(
            review_channel
            and analysis["category"] in REVIEW_CATEGORIES
        )

        message = format_message(
            item,
            analysis,
            review,
        )

        if dry_run:

            print(
                "\n" + unescape(
                    re.sub(r"<[^>]+>", "", message)
                )
            )

            print(
                "Original link:",
                item["link"],
            )

            continue

        # Failed deliveries are not marked processed.
        # The next execution may retry them.

        destination = (
            review_channel
            if review
            else channel
        )

        await send_to_telegram(
            token,
            destination,
            message,
        )

        remember(
            item,
            processed,
            delivered=True,
        )

        reviewed += int(review)
        published += int(not review)

        logging.info(
            "Delivered (%s): %s",
            "review" if review else "public",
            item["title"],
        )

        try:

            await asyncio.wait_for(
                stop.wait(),
                timeout=2,
            )

        except asyncio.TimeoutError:
            pass

    logging.info(
        "Cycle completed: "
        "analyzed=%d public=%d review=%d rejected=%d preview=%s",
        attempts,
        published,
        reviewed,
        rejected,
        dry_run,
    )


# =============================================================================
# 14. TELEGRAM CHANNEL VALIDATION
# =============================================================================

def channel_value(value):

    value = (value or "").strip()

    if not value:
        return None

    if re.fullmatch(r"-?\d+", value):
        return int(value)

    if re.fullmatch(r"@[A-Za-z0-9_]{5,32}", value):
        return value

    raise ValueError(
        "Use a Telegram @channel_username "
        "or numeric chat ID."
    )


# =============================================================================
# 15. MAIN APPLICATION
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

    args = parser.parse_args()

    # RSS-only connectivity test.

    if args.feeds_only:

        processed = load_processed_links(
            migrate=False
        )

        items = await asyncio.to_thread(
            fetch_new_items,
            processed,
        )

        for item in items[:10]:

            print(
                f'{item["topic"]}: {item["title"]}'
            )

        return

    # Telegram environment configuration.

    token = os.getenv(
        "telegram_bot_token",
        "",
    ).strip()

    channel = channel_value(
        os.getenv("telegram_channel_username")
        or os.getenv("telegram_channel")
    )

    review_channel = channel_value(
        os.getenv("telegram_review_channel")
    )

    if channel and channel == review_channel:

        raise ValueError(
            "The review channel must be distinct "
            "from the public channel."
        )

    if not args.dry_run:

        if not token or channel is None:

            raise ValueError(
                "Configure telegram_bot_token "
                "and telegram_channel_username."
            )

        bot = await asyncio.to_thread(
            telegram_request,
            token,
            "getMe",
        )

        logging.info(
            "Telegram bot authenticated: @%s",
            bot["username"],
        )

    # Telegram-only connectivity test.

    if args.test:

        await asyncio.to_thread(
            telegram_request,
            token,
            "sendMessage",
            {
                "chat_id": channel,
                "text": (
                    "✅ Agentic AI Africa Intelligence "
                    "is connected."
                ),
            },
        )

        logging.info(
            "Test message delivered."
        )

        return

    # OpenAI environment configuration.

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

    processed = (
        set()
        if args.dry_run
        else load_processed_links()
    )

    stop = asyncio.Event()

    loop = asyncio.get_running_loop()

    # Graceful shutdown.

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

    # Initialize OpenAI and start monitoring.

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

        while not stop.is_set():

            await process_feeds(
                token,
                channel,
                review_channel,
                client,
                prompt,
                processed,
                stop,
                args.dry_run,
            )

            if args.once or args.dry_run:
                break

            try:

                await asyncio.wait_for(
                    stop.wait(),
                    timeout=CHECK_INTERVAL,
                )

            except asyncio.TimeoutError:
                pass

    logging.info(
        "Agentic AI Africa stopped."
    )


# =============================================================================
# 16. APPLICATION ENTRY POINT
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
