#!/usr/bin/env python3

"""
Agentic AI Africa - LinkedIn Editorial Intelligence

Standalone LinkedIn editorial application.

Features:
- Direct publisher RSS feeds
- Article URL validation
- Evidence-based editorial generation
- OpenAI Structured Outputs
- Professional LinkedIn formatting
- Bold-looking headings
- Separate source comments
- Private evidence verification
- Corporate PNG infographics
- Human editorial review
- Duplicate tracking
- Free offline testing

Uses the existing script.py infrastructure.
Does not require editorial_core.py.
"""

import argparse
import asyncio
import json
import logging
import os
import re
import tempfile

from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx

from openai import AsyncOpenAI
from PIL import Image, ImageDraw, ImageFont

import script as bot


# =============================================================================
# 1. APPLICATION CONFIGURATION
# =============================================================================

logging.getLogger("httpx").setLevel(logging.WARNING)

ROOT = Path(__file__).resolve().parent

HISTORY = ROOT / "linkedin_history.json"

WAT = ZoneInfo("Africa/Lagos")


# =============================================================================
# 2. DIRECT PUBLISHER RSS FEEDS
# =============================================================================

FEEDS = {

    "techcabal.com": (
        "TechCabal",
        "/feed/"
    ),

    "disruptafrica.com": (
        "Disrupt Africa",
        "/feed/"
    ),

    "techcrunch.com": (
        "TechCrunch",
        "/category/artificial-intelligence/feed/"
    ),

    "huggingface.co": (
        "Hugging Face",
        "/blog/feed.xml"
    ),
}


# =============================================================================
# 3. GENERAL VALIDATION
# =============================================================================

def check(ok, message):

    if not ok:
        raise ValueError(message)


# =============================================================================
# 4. DIRECT URL VALIDATION
# =============================================================================

def direct(url, host):

    if (
        not bot.valid_link(url)
        or len(url) > 350
        or "\\" in url
    ):
        return False

    parsed = urlsplit(url)

    return (

        parsed.hostname in (
            host,
            "www." + host
        )

        and parsed.path.strip("/") != ""

        and not parsed.fragment

        and parsed.path != FEEDS[host][1]

    )


# =============================================================================
# 5. VERIFY ARTICLE ACCESSIBILITY
# =============================================================================

def reachable(url, host):

    if not direct(url, host):
        return False

    try:

        with httpx.stream(

            "GET",

            url,

            verify=bot.SSL_CONTEXT,

            follow_redirects=False,

            timeout=12

        ) as response:

            content_type = response.headers.get(
                "content-type",
                ""
            ).lower()

            return (

                response.status_code == 200

                and "text/html" in content_type

            )

    except httpx.HTTPError:

        return False


# =============================================================================
# 6. COLLECT RSS ARTICLES
# =============================================================================

def collect(seen):

    batches = []

    for host, (name, path) in FEEDS.items():

        feed_url = "https://" + host + path

        ok, rows = bot.read_feed(
            feed_url,
            7
        )

        batch = []

        for item in rows if ok else []:

            parsed = urlsplit(
                item["link"]
            )

            # Remove tracking parameters when every
            # query parameter is a UTM parameter.

            if parsed.query and all(

                parameter.lower().startswith("utm_")

                for parameter in parsed.query.split("&")

            ):

                item = dict(

                    item,

                    link=parsed._replace(
                        query=""
                    ).geturl()

                )

            if (
                not direct(item["link"], host)
                or not item.get("published")
            ):
                continue

            if len(
                item["summary"].strip()
            ) < 50:
                continue

            keys = {

                bot.link_key(item["link"]),

                bot.title_key(item["title"])

            }

            if keys & seen:
                continue

            seen.update(keys)

            batch.append(

                dict(
                    item,
                    host=host,
                    source=name
                )

            )

        # Maximum three articles per publisher.

        batches.append(batch[:3])

    return list(
        bot.interleave(batches)
    )


# =============================================================================
# 7. SAFE TEXT PROCESSING
# =============================================================================

def text(value, limit=500):

    normalized = " ".join(
        value.split()
    )

    check(

        0 < len(normalized) <= limit,

        f"Text length {len(normalized)} outside 1–{limit}."

    )

    check(

        not re.search(

            r"https?://|www\.|t\.me/|[<>\[\]]",

            normalized,

            re.I

        ),

        "Unexpected link, markup or manual citation."

    )

    return normalized


# =============================================================================
# 8. OPENAI STRUCTURED OUTPUT SCHEMA
# =============================================================================

def schema(count):

    string = {
        "type": "string"
    }

    def obj(**fields):

        return {

            "type": "object",

            "properties": fields,

            "required": list(fields),

            "additionalProperties": False

        }

    def array(item):

        return {

            "type": "array",

            "items": item

        }

    return obj(

        status={

            "type": "string",

            "enum": [
                "ready",
                "skip"
            ]

        },

        headline=string,

        opening=string,

        analysis=string,

        action=string,

        evidence=array(

            obj(

                id={

                    "type": "integer",

                    "enum": list(range(count))

                },

                fact=string,

                excerpt=string

            )

        ),

        visual_title=string,

        cards=array(

            obj(

                label=string,

                detail=string

            )

        )

    )


# =============================================================================
# 9. GENERATE ORIGINAL EDITORIAL COMMENTARY
# =============================================================================

async def generate(rows, edition):

    items = [

        {

            "id": i,

            "source": item["source"],

            "title": item["title"],

            "summary": item["summary"][:850],

            "date": item["published"]

        }

        for i, item in enumerate(rows)

    ]

    key = os.getenv(
        "openai_api_key"
    )

    check(
        key,
        "Missing openai_api_key."
    )

    prompt = (

        ROOT

        / "prompts"

        / "linkedin_editor.txt"

    ).read_text(

        encoding="utf-8"

    ).strip()

    check(

        prompt,

        "Editorial prompt is empty."

    )

    # One OpenAI request.
    # No automatic paid retries.

    async with AsyncOpenAI(

        api_key=key,

        max_retries=0,

        timeout=60

    ) as client:

        response = await client.chat.completions.create(

            model=bot.OPENAI_MODEL,

            response_format={

                "type": "json_schema",

                "json_schema": {

                    "name": "editorial",

                    "strict": True,

                    "schema": schema(len(rows))

                }

            },

            messages=[

                {

                    "role": "system",

                    "content": prompt

                },

                {

                    "role": "user",

                    "content": json.dumps(

                        {

                            "edition": edition,

                            "items": items

                        },

                        ensure_ascii=False

                    )

                }

            ],

            max_completion_tokens=1000

        )

    choice = response.choices[0]

    check(

        choice.finish_reason == "stop"

        and choice.message.content,

        "Incomplete AI response."

    )

    return json.loads(
        choice.message.content
    )


# =============================================================================
# 10. PROFESSIONAL LINKEDIN HEADING FORMATTER
#
# Uses Unicode sans-serif bold characters.
# The body text remains ordinary readable text.
# =============================================================================

def heading(value):

    if os.getenv("LINKEDIN_PLAIN") == "1":

        return value

    output = []

    ranges = [

        ("A", "Z", 0x1D5D4),

        ("a", "z", 0x1D5EE),

        ("0", "9", 0x1D7EC)

    ]

    for character in value:

        for first, last, start in ranges:

            if first <= character <= last:

                character = chr(

                    start

                    + ord(character)

                    - ord(first)

                )

                break

        output.append(character)

    return "".join(output)


# =============================================================================
# 11. COMPOSE PROFESSIONAL LINKEDIN EDITORIAL
# =============================================================================

def compose(draft, rows):

    check(

        draft["status"] == "ready",

        "Insufficient related evidence. Draft withheld."

    )

    evidence = draft["evidence"]

    check(

        len(evidence) == 2,

        "Two sources required."

    )

    selected = []
    facts = []
    references = []
    notes = []

    for number, entry in enumerate(
        evidence,
        1
    ):

        source_id = entry["id"]

        check(

            type(source_id) is int

            and 0 <= source_id < len(rows),

            "Invalid source ID."

        )

        item = rows[source_id]

        check(

            direct(
                item["link"],
                item["host"]
            ),

            "Invalid publisher URL."

        )

        # Verify that the supporting excerpt exists
        # in the original supplied RSS summary.

        quote = " ".join(
            entry["excerpt"].split()
        )

        summary = " ".join(
            item["summary"][:850].split()
        )

        check(

            25 <= len(quote) <= 250

            and quote in summary,

            "Evidence excerpt missing from RSS summary."

        )

        name = FEEDS[
            item["host"]
        ][0]

        check(

            name.casefold()
            in entry["fact"].casefold(),

            "Missing publisher attribution."

        )

        facts.append(

            f"{text(entry['fact'], 350)} [{number}]"

        )

        references.append(

            f"[{number}] {name} — "

            f"{text(item['title'], 300)}\n"

            f"{item['link']}"

        )

        notes.append(

            f"[{number}] {name} | {item['published']}\n"

            f"{quote}"

        )

        selected.append(item)

    # Confirm source diversity.

    check(

        len({

            item["host"]

            for item in selected

        }) == 2,

        "Publishers must differ."

    )

    title = text(

        draft["headline"],

        120

    )

    check(

        all(

            bot.title_key(title)

            != bot.title_key(item["title"])

            for item in selected

        ),

        "Headline repeats source."

    )

    # -------------------------------------------------------------------------
    # PROFESSIONAL LINKEDIN POST
    # -------------------------------------------------------------------------

    post = "\n\n".join([

        heading(title),

        text(draft["opening"]),

        heading("What the sources report")

        + "\n"

        + "\n\n".join(

            "• " + fact

            for fact in facts

        ),

        heading("Our perspective")

        + "\n"

        + text(
            draft["analysis"],
            900
        ),

        heading("A practical next step")

        + "\n"

        + text(
            draft["action"]
        ),

        "Sources in the first comment.",

        "#AgenticAIAfrica #EnterpriseAI #AgenticAI"

    ])

    # -------------------------------------------------------------------------
    # FIRST LINKEDIN COMMENT
    # -------------------------------------------------------------------------

    comment = (

        heading("Sources")

        + "\n\n"

        + "\n\n".join(references)

    )

    # -------------------------------------------------------------------------
    # ACCESSIBLE IMAGE DESCRIPTION
    # -------------------------------------------------------------------------

    notes.append(

        "Suggested image description\n"

        + draft["visual_title"]

        + " "

        + " ".join(

            card["label"]

            + ". "

            + card["detail"]

            for card in draft["cards"]

        )

    )

    # Conservative post-length controls.

    check(

        len(post.encode("utf-16-le")) <= 5600,

        "Post too long."

    )

    check(

        len(comment.encode("utf-16-le")) <= 2400,

        "Comment too long."

    )

    return (

        post,

        comment,

        "\n\n".join(notes),

        selected

    )


# =============================================================================
# 12. CORPORATE INFOGRAPHIC GENERATOR
#
# Resolution: 1200 x 1200
# Format: PNG
# Brand colours: Navy, corporate blue, light grey
# =============================================================================

def graphic(draft, path):

    image = Image.new(

        "RGB",

        (1200, 1200),

        "#F2F7FA"

    )

    draw = ImageDraw.Draw(image)

    navy = "#10263F"

    blue = "#006C99"

    # Automatic text fitting.

    def write(

        content,

        x,

        y,

        width,

        height,

        size,

        color,

        bold=False

    ):

        filename = (

            "DejaVuSans-Bold.ttf"

            if bold else

            "DejaVuSans.ttf"

        )

        mac = (

            "/System/Library/Fonts/Supplemental/Arial"

            + (" Bold" if bold else "")

            + ".ttf"

        )

        for pt in range(size, 23, -2):

            try:

                face = ImageFont.truetype(
                    filename,
                    pt
                )

            except OSError:

                try:

                    face = ImageFont.truetype(
                        mac,
                        pt
                    )

                except OSError:

                    face = ImageFont.load_default(
                        size=pt
                    )

            lines = [""]

            for word in content.split():

                candidate = (

                    lines[-1]

                    + " "

                    + word

                ).strip()

                if (

                    lines[-1]

                    and draw.textlength(

                        candidate,

                        font=face

                    ) > width

                ):

                    lines.append(word)

                else:

                    lines[-1] = candidate

            block = "\n".join(lines)

            a, b, c, z = draw.multiline_textbbox(

                (0, 0),

                block,

                font=face,

                spacing=9

            )

            if (

                c - a <= width

                and z - b <= height

            ):

                draw.multiline_text(

                    (x - a, y - b),

                    block,

                    font=face,

                    fill=color,

                    spacing=9

                )

                return

        raise ValueError(

            "Graphic text does not fit."

        )

    # -------------------------------------------------------------------------
    # CORPORATE HEADER
    # -------------------------------------------------------------------------

    draw.rectangle(

        (0, 0, 1200, 12),

        fill=blue

    )

    write(

        "AGENTIC AI AFRICA",

        72,

        62,

        1056,

        48,

        38,

        navy,

        True

    )

    # -------------------------------------------------------------------------
    # MAIN INFOGRAPHIC HEADLINE
    # -------------------------------------------------------------------------

    write(

        text(
            draft["visual_title"],
            95
        ),

        72,

        152,

        1056,

        165,

        64,

        navy,

        True

    )

    cards = draft["cards"]

    check(

        len(cards) == 3

        and len({

            card["label"].casefold()

            for card in cards

        }) == 3,

        "Three distinct graphic points required."

    )

    # -------------------------------------------------------------------------
    # THREE EDITORIAL INSIGHT CARDS
    # -------------------------------------------------------------------------

    for index, card in enumerate(cards):

        y = 355 + 234 * index

        draw.rounded_rectangle(

            (65, y, 1135, y + 210),

            24,

            fill="white"

        )

        draw.rounded_rectangle(

            (65, y + 22, 76, y + 188),

            5,

            fill=blue

        )

        write(

            text(
                card["label"],
                55
            ),

            110,

            y + 30,

            977,

            54,

            41,

            blue,

            True

        )

        write(

            text(
                card["detail"],
                145
            ),

            110,

            y + 102,

            977,

            91,

            34,

            navy

        )

    # -------------------------------------------------------------------------
    # CORPORATE FOOTER
    # -------------------------------------------------------------------------

    draw.rectangle(

        (0, 1080, 1200, 1200),

        fill=navy

    )

    write(

        "Enterprise AI   /   Agentic Systems   /   Capacity Building",

        72,

        1125,

        1060,

        45,

        30,

        "white",

        True

    )

    image.save(path)


# =============================================================================
# 13. FREE SAMPLE INFOGRAPHIC
# =============================================================================

SAMPLE = {

    "visual_title": (

        "Where should an AI agent stop?"

    ),

    "cards": [

        {

            "label": "Read",

            "detail": (

                "Give the agent access only to the records "

                "needed for this task."

            )

        },

        {

            "label": "Recommend",

            "detail": (

                "Ask it to explain the proposed change "

                "and flag missing evidence."

            )

        },

        {

            "label": "Request approval",

            "detail": (

                "Let an authorised person review the change "

                "before execution."

            )

        }

    ]

}


# =============================================================================
# 14. PRIVATE TELEGRAM EDITORIAL DELIVERY
# =============================================================================

def deliver(

    post,

    comment,

    notes,

    path

):

    token = os.getenv(

        "telegram_bot_token",

        ""

    ).strip()

    chat = os.getenv(

        "linkedin_review_chat_id",

        ""

    ).strip()

    check(

        token

        and re.fullmatch(
            r"-100\d+",
            chat
        ),

        "Check private channel credentials."

    )

    info = bot.telegram_request(

        token,

        "getChat",

        {
            "chat_id": chat
        }

    )

    check(

        info.get("type") == "channel"

        and not info.get("username")

        and not info.get("active_usernames"),

        "Private channel required."

    )

    def send(message):

        bot.telegram_request(

            token,

            "sendMessage",

            {

                "chat_id": chat,

                "text": message,

                "link_preview_options": {

                    "is_disabled": True

                }

            }

        )

    # MESSAGE 1: PRIVATE VERIFICATION NOTES

    send(

        "PRIVATE REVIEW ONLY — Check each excerpt "

        "against the article. "

        "Next messages are the post and first comment."

        "\n\n"

        + notes

    )

    # MESSAGE 2: ORIGINAL PNG DOCUMENT

    with open(path, "rb") as file:

        response = httpx.post(

            f"https://api.telegram.org/bot{token}/sendDocument",

            data={

                "chat_id": chat

            },

            files={

                "document": (

                    "graphic.png",

                    file,

                    "image/png"

                )

            },

            verify=bot.SSL_CONTEXT,

            timeout=40,

            follow_redirects=False

        )

    check(

        response.status_code == 200

        and response.json().get("ok"),

        "Telegram document upload failed."

    )

    # MESSAGE 3: FORMATTED LINKEDIN EDITORIAL

    send(post)

    # MESSAGE 4: FIRST LINKEDIN COMMENT

    send(comment)


# =============================================================================
# 15. MAIN APPLICATION
# =============================================================================

async def main():

    # Confirm compatibility with the existing Telegram script.

    required = (

        "valid_link read_feed interleave "

        "link_key title_key SSL_CONTEXT "

        "OPENAI_MODEL telegram_request"

    )

    missing = [

        name

        for name in required.split()

        if not hasattr(bot, name)

    ]

    check(

        not missing,

        "Missing in script.py: "

        + ", ".join(missing)

    )

    parser = argparse.ArgumentParser(

        description="Agentic AI Africa Editorial Intelligence"

    )

    modes = parser.add_mutually_exclusive_group()

    for name in (

        "discover",

        "test",

        "self-test",

        "check-links",

        "preview"

    ):

        modes.add_argument(

            "--" + name,

            action="store_true"

        )

    parser.add_argument(

        "--edition",

        choices=[

            "auto",

            "monday",

            "friday"

        ],

        default="auto"

    )

    args = parser.parse_args()

    # -------------------------------------------------------------------------
    # PRIVATE CHANNEL DISCOVERY
    # -------------------------------------------------------------------------

    if args.discover:

        token = os.environ["telegram_bot_token"]

        updates = bot.telegram_request(

            token,

            "getUpdates",

            {
                "timeout": 0
            }

        )

        for update in updates:

            item = update.get(

                "channel_post",

                {}

            ).get(

                "chat",

                {}

            )

            if (

                item.get("type") == "channel"

                and not item.get("username")

            ):

                print(

                    item["title"],

                    item["id"]

                )

        return

    now = datetime.now(WAT)

    edition = args.edition

    if edition == "auto":

        edition = (

            "monday"

            if now.weekday() == 0

            else "friday"

        )

    with tempfile.TemporaryDirectory() as folder:

        image = Path(folder) / "graphic.png"

        # ---------------------------------------------------------------------
        # FREE OFFLINE AND TELEGRAM FORMATTING TESTS
        # ---------------------------------------------------------------------

        if args.self_test or args.test:

            graphic(

                SAMPLE,

                image

            )

            check(

                not direct(

                    "https://news.google.com/rss/articles/a",

                    "techcabal.com"

                ),

                "Google redirect accepted."

            )

            check(

                not direct(

                    "https://techcabal.com.example.org/a",

                    "techcabal.com"

                ),

                "Wrong domain accepted."

            )

            # Fictional test evidence.
            # No actual publisher claims are made.

            rows = [

                {

                    "host": host,

                    "title": "Example report",

                    "published": "Test",

                    "summary": (

                        "An illustrative offline example for testing."

                    ),

                    "link": (

                        "https://" + host + "/example"

                    )

                }

                for host in list(FEEDS)[:2]

            ]

            example = dict(

                SAMPLE,

                status="ready",

                headline=(

                    "Where should an AI agent stop?"

                ),

                opening=(

                    "A supplier requests a change to its bank details."

                ),

                analysis=(

                    "The agent could compare the records while "

                    "a reviewer decides whether to proceed."

                ),

                action=(

                    "Test the approval step with fictional records."

                ),

                evidence=[

                    {

                        "id": i,

                        "fact": (

                            FEEDS[item["host"]][0]

                            + " is a test placeholder."

                        ),

                        "excerpt": item["summary"]

                    }

                    for i, item in enumerate(rows)

                ]

            )

            post, comment, notes, _ = compose(

                example,

                rows

            )

            check(

                "https://" not in post

                and "[2] Disrupt Africa" in comment,

                "Formatting failed."

            )

            print(post)

            if args.test:

                deliver(

                    post,

                    "Test comment only. No articles cited.",

                    "TEST ONLY. Do not publish.",

                    image

                )

            print(

                "Checks passed. No OpenAI call."

            )

            return

        # ---------------------------------------------------------------------
        # FREE PUBLISHER URL TEST
        # ---------------------------------------------------------------------

        if args.check_links:

            hosts = set()

            for item in collect(set()):

                ok = reachable(

                    item["link"],

                    item["host"]

                )

                print(

                    "OK" if ok else "BLOCKED",

                    item["link"]

                )

                if ok:

                    hosts.add(item["host"])

            check(

                len(hosts) >= 2,

                "Fewer than two reachable publishers."

            )

            return

        # ---------------------------------------------------------------------
        # DUPLICATE PROTECTION
        # ---------------------------------------------------------------------

        seen = (

            set(

                json.loads(

                    HISTORY.read_text()

                )

            )

            if HISTORY.exists()

            else set()

        )

        slot = bot.link_key(

            f"linkedin:{now.date()}:{edition}"

        )

        if slot in seen and not args.preview:

            print(

                "Already delivered today."

            )

            return

        # ---------------------------------------------------------------------
        # COLLECT AND VERIFY PUBLISHER ARTICLES
        # ---------------------------------------------------------------------

        rows = collect(

            set()

            if args.preview

            else seen.copy()

        )

        check(

            len({

                item["host"]

                for item in rows

            }) >= 2,

            "Too few publishers. No API call."

        )

        # Confirm article availability before OpenAI usage.

        rows = [

            item

            for item in rows

            if reachable(

                item["link"],

                item["host"]

            )

        ]

        check(

            len({

                item["host"]

                for item in rows

            }) >= 2,

            "Too few working links. No API call."

        )

        # ---------------------------------------------------------------------
        # GENERATE ORIGINAL EDITORIAL
        # ---------------------------------------------------------------------

        draft = await generate(

            rows,

            edition

        )

        if draft.get("status") == "skip":

            print(

                "Insufficient related evidence. "

                "No draft created."

            )

            return

        post, comment, notes, selected = compose(

            draft,

            rows

        )

        graphic(

            draft,

            image

        )

        # ---------------------------------------------------------------------
        # PRIVATE LOCAL PREVIEW
        # ---------------------------------------------------------------------

        if args.preview:

            destination = (

                ROOT

                / "drafts"

                / now.strftime("%Y%m%d-%H%M%S")

            )

            destination.mkdir(

                parents=True

            )

            for name, content in [

                ("post", post),

                ("comment", comment),

                ("review", notes)

            ]:

                (

                    destination

                    / (name + ".txt")

                ).write_text(

                    content,

                    encoding="utf-8"

                )

            (

                destination

                / "graphic.png"

            ).write_bytes(

                image.read_bytes()

            )

            print(

                "Preview saved in",

                destination

            )

            return

        # ---------------------------------------------------------------------
        # PRIVATE TELEGRAM DELIVERY
        # ---------------------------------------------------------------------

        deliver(

            post,

            comment,

            notes,

            image

        )

        # Save successful deliveries.

        seen.add(slot)

        for item in selected:

            seen.update([

                bot.link_key(item["link"]),

                bot.title_key(item["title"])

            ])

        temp = HISTORY.with_suffix(".tmp")

        temp.write_text(

            json.dumps(sorted(seen))

        )

        temp.replace(HISTORY)

        print(

            "Private review delivered. "

            "LinkedIn unchanged."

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

        # Avoid exposing credentials in public logs.

        print(

            str(exc)

            if type(exc) is ValueError

            else type(exc).__name__

        )

        raise SystemExit(1) from None