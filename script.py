#!/usr/bin/env python3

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

from html import escape, unescape
from itertools import zip_longest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import certifi
import feedparser

from dotenv import load_dotenv
from openai import AsyncOpenAI


# ==============================================================================
# 1. LOGGING AND CONFIGURATION
# ==============================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logging.getLogger("httpx").setLevel(logging.WARNING)

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

PROMPT_FILE = BASE_DIR / "prompts" / "ai_tracker.txt"

HISTORY_FILE = BASE_DIR / "processed_links.txt"

OPENAI_MODEL = os.getenv("openai_model") or "gpt-4o-mini"

CHECK_INTERVAL = 30 * 60

ITEMS_PER_FEED = 5

MAX_ITEMS_PER_RUN = int(
    os.getenv("max_items_per_run") or "10"
)

POST_DELAY = 3

REQUEST_TIMEOUT = 20

if not 1 <= MAX_ITEMS_PER_RUN <= 50:
    raise ValueError(
        "max_items_per_run must be between 1 and 50."
    )


# Secure SSL certificate verification.

SSL_CONTEXT = ssl.create_default_context(
    cafile=certifi.where()
)


# ==============================================================================
# 2. RSS FEEDS
# ==============================================================================

def google_news_feed(query, country="US"):

    return "https://news.google.com/rss/search?" + urlencode({

        "q": query,

        "hl": f"en-{country}",

        "gl": country,

        "ceid": f"{country}:en",

    })


RSS_FEEDS = [

    # --------------------------------------------------------------------------
    # AGENTIC AI, GLOBAL AI NEWS AND RESEARCH
    # --------------------------------------------------------------------------

    google_news_feed(
        '("agentic AI" OR "AI agents" OR "LLM engineering") when:7d'
    ),

    "https://techcrunch.com/category/artificial-intelligence/feed/",

    "https://huggingface.co/blog/feed.xml",


    # --------------------------------------------------------------------------
    # ENTERPRISE AI AND BUSINESS ADOPTION
    # --------------------------------------------------------------------------

    google_news_feed(
        '("agentic AI" OR "AI agents" OR "enterprise AI") '
        '("enterprise" OR "deployment" OR "adoption" OR "automation") when:7d'
    ),


    # --------------------------------------------------------------------------
    # NIGERIA AND AFRICA AI ECOSYSTEM
    # --------------------------------------------------------------------------

    google_news_feed(
        '("AI" OR "artificial intelligence") '
        '("Nigeria" OR "Africa") when:7d',
        country="NG",
    ),

    "https://techcabal.com/feed/",

    "https://disruptafrica.com/feed/",


    # --------------------------------------------------------------------------
    # AI FUNDING, INVESTMENT, REVENUE AND INDUSTRY GROWTH
    # --------------------------------------------------------------------------

    google_news_feed(
        '("AI" OR "artificial intelligence") '
        '("funding" OR "investment" OR "revenue" OR "acquisition" '
        'OR "growth") ("Nigeria" OR "Africa") when:7d',
        country="NG",
    ),

    google_news_feed(
        '("AI startup" OR "AI agents" OR "enterprise AI") '
        '("funding" OR "investment" OR "revenue" OR "acquisition") when:7d'
    ),


    # --------------------------------------------------------------------------
    # AI JOBS AND PROFESSIONAL OPPORTUNITIES
    # --------------------------------------------------------------------------

    "https://weworkremotely.com/remote-jobs.rss",

    google_news_feed(
        '("AI engineer" OR "machine learning" OR "AI developer") '
        '("remote jobs" OR "hiring" OR "fellowship") when:7d'
    ),

    google_news_feed(
        '("AI" OR "machine learning") ("Nigeria" OR "Africa") '
        '("jobs" OR "grant" OR "fellowship" OR "internship") when:7d',
        country="NG",
    ),


    # --------------------------------------------------------------------------
    # AI CONTENT CREATION AND CREATOR TOOLS
    # --------------------------------------------------------------------------

    google_news_feed(
        '("AI video" OR "AI content creation" OR "AI image generation" '
        'OR "AI voice") when:7d'
    ),


    # --------------------------------------------------------------------------
    # TEMPORARILY DISABLED FEEDS
    # --------------------------------------------------------------------------

    # "https://hnrss.org/newest?q=agentic+AI",

    # "https://remoteok.com/remote-jobs.rss",

]


# ==============================================================================
# 3. KEYWORD FILTERS
# ==============================================================================

RELEVANT_KW = [

    # AI engineering and agentic AI

    "ai",
    "artificial intelligence",
    "agentic",
    "agent",
    "agents",
    "llm",
    "llms",
    "generative ai",
    "machine learning",
    "autonomous",
    "enterprise ai",
    "automation",
    "workflow",
    "orchestration",
    "mcp",
    "rag",
    "langchain",
    "langgraph",
    "crewai",
    "n8n",
    "autogen",
    "openai",
    "gemini",
    "claude",
    "anthropic",
    "hugging face",
    "qwen",
    "copilot",
    "inference",
    "data center",
    "infrastructure",

    # AI business, investment and enterprise growth

    "funding",
    "investment",
    "venture capital",
    "startup",
    "startups",
    "revenue",
    "acquisition",
    "growth",
    "enterprise",
    "adoption",

    # Career opportunities

    "job",
    "jobs",
    "hiring",
    "engineer",
    "developer",
    "remote",
    "fellowship",
    "grant",
    "grants",
    "internship",
    "hackathon",

    # Nigeria and Africa

    "nigeria",
    "nigerian",
    "lagos",
    "abuja",
    "africa",
    "african",
    "kenya",
    "south africa",
    "ghana",
    "egypt",

    # AI content creation

    "creator",
    "content creation",
    "video generation",
    "image generation",
    "text-to-video",
    "ai voice",
    "sora",
    "runway",
    "midjourney",
    "elevenlabs",
    "heygen",
    "kling",

]


SKIP_KW = [

    "crypto",
    "casino",
    "betting",
    "web3",
    "sponsored",
    "gambling",
    "forex",

]


# ==============================================================================
# 4. PERSISTENT DUPLICATE TRACKING
# ==============================================================================

def link_key(link):

    return hashlib.sha256(
        link.encode("utf-8")
    ).hexdigest()


def load_processed_links():

    if not HISTORY_FILE.exists():

        return set()

    old = [

        line.strip()

        for line in HISTORY_FILE.read_text(
            encoding="utf-8"
        ).splitlines()

        if line.strip()

    ]

    keys = {

        line

        if re.fullmatch(r"[0-9a-f]{64}", line)

        else link_key(line)

        for line in old

    }


    # Convert old raw URL history into SHA-256 identifiers.

    if any(
        not re.fullmatch(r"[0-9a-f]{64}", line)
        for line in old
    ):

        temp = HISTORY_FILE.with_suffix(".tmp")

        temp.write_text(

            "".join(
                k + "\n" for k in sorted(keys)
            ),

            encoding="utf-8",

        )

        temp.replace(HISTORY_FILE)

        logging.info(
            "Converted previous link history to SHA-256 IDs."
        )

    return keys


def mark_processed(link, processed):

    key = link_key(link)

    if key not in processed:

        with HISTORY_FILE.open(

            "a",

            encoding="utf-8",

        ) as file:

            file.write(key + "\n")

        processed.add(key)


def clean_text(value):

    return " ".join(

        unescape(

            re.sub(
                r"<[^>]+>",
                " ",
                str(value or ""),
            )

        ).split()

    )


def matches_keyword(text, keywords):

    return any(

        re.search(

            r"(?<!\w)" + re.escape(word) + r"(?!\w)",

            text,

            re.I,

        )

        for word in keywords

    )


# ==============================================================================
# 5. FETCH AND FILTER RSS FEEDS
# ==============================================================================

def fetch_new_items(processed):

    batches = []

    seen = set(processed)

    loaded = 0


    # Rotate source priority to improve coverage across categories.

    offset = int(
        time.time() // CHECK_INTERVAL
    ) % len(RSS_FEEDS)

    feeds = RSS_FEEDS[offset:] + RSS_FEEDS[:offset]


    for feed_url in feeds:

        batch = []

        batches.append(batch)

        try:

            request = Request(

                feed_url,

                headers={
                    "User-Agent": "AgenticAIAfricaRSS/1.0"
                },

            )

            with urlopen(

                request,

                timeout=REQUEST_TIMEOUT,

                context=SSL_CONTEXT,

            ) as response:

                feed = feedparser.parse(
                    response.read()
                )

            if not feed.entries:

                logging.warning(
                    "No RSS entries: %s",
                    feed_url,
                )

                continue

            loaded += 1

            logging.info(

                "RSS loaded: %s (%d entries)",

                feed_url,

                len(feed.entries),

            )


            for entry in feed.entries[:ITEMS_PER_FEED]:

                title = clean_text(
                    entry.get("title")
                )

                link = str(
                    entry.get("link", "")
                ).strip()

                summary = clean_text(
                    entry.get(
                        "summary",
                        entry.get("description")
                    )
                )

                key = link_key(link)


                if not title or not link or key in seen:

                    continue

                if "\n" in link or "\r" in link:

                    continue

                parsed = urlsplit(link)

                if (
                    parsed.scheme not in ("http", "https")
                    or not parsed.netloc
                ):

                    continue

                text = f"{title} {summary}"

                if matches_keyword(text, SKIP_KW):

                    continue

                if not matches_keyword(text, RELEVANT_KW):

                    continue


                source = clean_text(

                    (entry.get("source") or {}).get("title")

                    or feed.feed.get("title")

                    or "AI & Tech Feed"

                )


                # Remove repeated source names from titles.

                suffix = " - " + source

                if (
                    source
                    and title.casefold().endswith(
                        suffix.casefold()
                    )
                ):

                    title = title[:-len(suffix)].strip()


                batch.append({

                    "title": title,

                    "source": source,

                    "link": link,

                    "summary": summary[:1800],

                })

                seen.add(key)


        except Exception as exc:

            logging.warning(

                "RSS error for %s: %s",

                feed_url,

                exc,

            )


    # Interleave items from different RSS sources.

    items = [

        item

        for row in zip_longest(*batches)

        for item in row

        if item is not None

    ]

    logging.info(

        "Loaded %d/%d feeds; found %d candidates.",

        loaded,

        len(feeds),

        len(items),

    )

    if not loaded:

        raise RuntimeError(

            "No usable RSS feeds. "
            "Check internet connectivity and certificates."

        )

    return items


# ==============================================================================
# 6. OPENAI CONTENT CLASSIFICATION
# ==============================================================================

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


ANALYSIS_SCHEMA = {

    "type": "object",

    "properties": {

        "category": {

            "type": "string",

            "enum": list(CATEGORY_LABELS) + ["reject"],

        },

        "bullets": {

            "type": "array",

            "items": {
                "type": "string"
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


async def analyze_with_ai(
    item,
    client,
    prompt,
):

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


        message = response.choices[0].message

        if (
            getattr(message, "refusal", None)
            or not message.content
        ):

            raise ValueError(
                "OpenAI returned no usable analysis."
            )

        result = json.loads(message.content)


    except Exception as exc:

        status = getattr(

            exc,

            "status_code",

            "unknown",

        )

        raise RuntimeError(

            f"OpenAI analysis failed: "
            f"{type(exc).__name__}, HTTP status={status}. "
            "Stopping this cycle to avoid repeated paid requests."

        ) from None


    category = result["category"]


    # Reject irrelevant content.

    if category == "reject":

        logging.info(

            "Rejected by AI: %s",

            item["title"],

        )

        return None


    # Check that accepted content has a usable summary.

    if category not in CATEGORY_LABELS or not any(

        isinstance(s, str) and s.strip()

        for s in result["bullets"]

    ):

        raise RuntimeError(

            "OpenAI response lacks a usable category or summary."

        )

    return result


# ==============================================================================
# 7. CATEGORY-AWARE TELEGRAM MESSAGE FORMATTING
# ==============================================================================

def format_message(item, analysis):

    category = analysis["category"]

    lines = [

        f"<b>{escape(CATEGORY_LABELS[category])}</b>",

        f"<b>{escape(item['title'][:250])}</b>",

        f"<i>📡 Source: {escape(item['source'][:160])}</i>",

        "",

    ]


    # Display up to three concise summary bullets.

    for bullet in analysis["bullets"][:3]:

        if bullet.strip():

            lines.append(

                "• " + escape(bullet.strip()[:350])

            )


    # --------------------------------------------------------------------------
    # AFRICA & REMOTE CHECK — ONLY FOR JOB POSTS
    # --------------------------------------------------------------------------

    if category == "job":

        location = analysis["job_location"] or (

            "Africa/Nigeria eligibility not confirmed; "
            "check the original listing."

        )

        lines.extend([

            "",

            "<b>Africa &amp; Remote Check:</b>",

            escape(location[:350]),

        ])


    # Display a next step only when useful.

    if analysis["next_step"]:

        lines.extend([

            "",

            "<b>Next Step:</b>",

            escape(analysis["next_step"][:250]),

        ])


    # Choose the link label according to the content category.

    label = (

        "Read / Apply Here"

        if category in ("job", "opportunity")

        else "Read Full Story"

    )

    link = escape(

        item["link"],

        quote=True,

    )

    lines.extend([

        "",

        f'🔗 <a href="{link}">{label}</a>',

        "⚡ <i>Agentic AI Africa</i>",

    ])

    return "\n".join(lines)


# ==============================================================================
# 8. OFFICIAL TELEGRAM BOT API
# ==============================================================================

def telegram_request(
    token,
    method,
    payload=None,
):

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

        with urlopen(

            request,

            timeout=REQUEST_TIMEOUT,

            context=SSL_CONTEXT,

        ) as response:

            result = json.load(response)


    except HTTPError as exc:

        try:

            detail = json.loads(

                exc.read()

            ).get(

                "description",

                "Request rejected",

            )

        except (ValueError, OSError, AttributeError):

            detail = "Request rejected"

        raise RuntimeError(

            f"Telegram HTTP {exc.code}: "
            f"{str(detail).replace(token, '[redacted]')}"

        ) from None


    except (URLError, OSError, TimeoutError) as exc:

        raise RuntimeError(

            f"Telegram connection failed: {type(exc).__name__}"

        ) from None


    if not result.get("ok"):

        detail = str(

            result.get(
                "description",
                "Unknown error"
            )

        ).replace(

            token,

            "[redacted]",

        )

        raise RuntimeError(

            f"Telegram API error: {detail}"

        )

    return result["result"]


async def send_to_telegram(
    token,
    channel,
    message,
):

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


# ==============================================================================
# 9. PROCESS ONE RSS CYCLE
# ==============================================================================

async def process_feeds(

    token,

    channel,

    client,

    prompt,

    processed,

    stop,

    dry_run=False,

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

    logging.info(

        "Analyzing up to %d items this cycle.",

        limit,

    )


    for item in items[:limit]:

        if stop.is_set():

            break


        # Stop the cycle if OpenAI is unavailable.

        analysis = await analyze_with_ai(

            item,

            client,

            prompt,

        )


        # Record deliberately rejected items.

        if analysis is None:

            if not dry_run:

                mark_processed(

                    item["link"],

                    processed,

                )

            continue


        message = format_message(

            item,

            analysis,

        )


        # Preview mode does not publish or change history.

        if dry_run:

            print("\n" + "=" * 60)

            print(

                unescape(

                    re.sub(r"<[^>]+>", "", message)

                )

            )

            print("Link:", item["link"])

            continue


        # Publish accepted content.

        try:

            await send_to_telegram(

                token,

                channel,

                message,

            )

        except RuntimeError as exc:

            logging.error(

                "Telegram delivery failed: %s",

                exc,

            )

            raise


        # Save link only after successful publication.

        mark_processed(

            item["link"],

            processed,

        )

        logging.info(

            "✅ Sent to Telegram: %s",

            item["title"],

        )


        try:

            await asyncio.wait_for(

                stop.wait(),

                timeout=POST_DELAY,

            )

        except asyncio.TimeoutError:

            pass


# ==============================================================================
# 10. MAIN PROGRAM
# ==============================================================================

async def main():

    parser = argparse.ArgumentParser()

    modes = parser.add_mutually_exclusive_group()

    modes.add_argument(

        "--test",

        action="store_true",

        help="Send one Telegram test message",

    )

    modes.add_argument(

        "--dry-run",

        action="store_true",

        help="Preview up to 3 items without posting",

    )

    modes.add_argument(

        "--once",

        action="store_true",

        help="Run one RSS cycle and stop",

    )

    args = parser.parse_args()


    # Load Telegram credentials.

    token = os.getenv(

        "telegram_bot_token",

        "",

    ).strip()

    raw_channel = (

        os.getenv("telegram_channel_username")

        or os.getenv("telegram_channel")

        or ""

    ).strip()

    channel = (

        int(raw_channel)

        if raw_channel.lstrip("-").isdigit()

        else raw_channel

    )

    logging.info(

        "🚀 Starting Agentic AI Africa — OpenAI Edition"

    )


    # Authenticate Telegram unless in preview mode.

    if not args.dry_run:

        if not token or not channel:

            raise ValueError(

                "Set telegram_bot_token and "
                "telegram_channel_username in .env."

            )

        bot = await asyncio.to_thread(

            telegram_request,

            token,

            "getMe",

        )

        logging.info(

            "✅ Telegram bot authenticated: @%s",

            bot["username"],

        )


    # Telegram test mode.

    if args.test:

        await asyncio.to_thread(

            telegram_request,

            token,

            "sendMessage",

            {

                "chat_id": channel,

                "text": (
                    "✅ Agentic AI Africa Bot "
                    "is connected successfully."
                ),

            },

        )

        logging.info(

            "✅ Test message delivered."

        )

        return


    # Load the OpenAI API key.

    api_key = os.getenv(

        "openai_api_key",

        "",

    ).strip()

    if not api_key:

        raise ValueError(

            "Set openai_api_key in .env or GitHub Actions secrets."

        )


    # Load AI editorial instructions.

    prompt = PROMPT_FILE.read_text(

        encoding="utf-8"

    ).strip()

    if not prompt:

        raise ValueError(

            "AI prompt file is empty."

        )


    # Preview mode never modifies persistent history.

    processed = (

        set()

        if args.dry_run

        else load_processed_links()

    )

    stop = asyncio.Event()

    loop = asyncio.get_running_loop()


    # Graceful shutdown.

    def shutdown(*_):

        logging.warning("Shutting down...")

        loop.call_soon_threadsafe(stop.set)

    signal.signal(signal.SIGINT, shutdown)

    signal.signal(signal.SIGTERM, shutdown)


    # Initialize ONLY OpenAI.

    async with AsyncOpenAI(

        api_key=api_key,

        timeout=40,

        max_retries=0,

    ) as client:

        logging.info(

            "OpenAI model: %s",

            OPENAI_MODEL,

        )

        while not stop.is_set():

            await process_feeds(

                token,

                channel,

                client,

                prompt,

                processed,

                stop,

                args.dry_run,

            )


            # Stop after single-cycle or preview execution.

            if args.once or args.dry_run:

                break


            # Otherwise, repeat after the configured interval.

            try:

                await asyncio.wait_for(

                    stop.wait(),

                    timeout=CHECK_INTERVAL,

                )

            except asyncio.TimeoutError:

                pass


    logging.info(

        "Bot stopped successfully."

    )


# ==============================================================================
# 11. START APPLICATION
# ==============================================================================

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
