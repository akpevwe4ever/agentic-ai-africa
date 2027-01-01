#!/usr/bin/env python3
"""Agentic AI Africa — AI-assisted editorial review."""

import argparse
import asyncio
import json
import os
import re
import tempfile

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from openai import AsyncOpenAI
import review_base as base
import source_freshness as sf
import verified_candidates as vc
import tavily_discovery as tavily


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = base.ROOT
DRAFTS = ROOT / "drafts"
CACHE = DRAFTS / "last_ai_response.json"

MODEL = os.getenv("linkedin_model") or "gpt-4o-mini"


# ============================================================
# 2. EDITORIAL TOPIC BANK
# ============================================================
# The LLM generates original articles from these topics.
# These are topic instructions, not prewritten posts.

TOPICS = {

    "monday": [

        "AI agent approval boundaries",
        "Evaluating a RAG system",
        "Choosing a workflow for an AI pilot",
        "Agent orchestration",
        "ERP and CRM integration",
        "AI observability",
        "Prompt injection defence",
        "Data quality for enterprise AI",
        "Reliable tool execution",
        "Testing agent workflows",
        "Managing agent memory",
        "Secure document retrieval",
        "Monitoring AI operating costs",
        "Human review of AI outputs",
        "AI deployment acceptance criteria",
        "AI incident response",
        "Using AI with sensitive business records",
        "Designing AI evaluations",
        "Choosing between workflows and agents",
        "Training enterprise AI users",

    ],

    "friday": [

        "Unit economics of AI services",
        "Build versus buy decisions",
        "Evaluating AI vendors",
        "Customer discovery for AI founders",
        "Assessing commercial value of an AI product",
        "AI skills for enterprise teams",
        "Enterprise AI procurement",
        "Responsible AI adoption in public services",
        "AI startup business models",
        "Commercial pilots in African markets",
        "Evaluating AI partnerships",
        "AI product pricing considerations",
        "Data readiness for growing businesses",
        "AI adoption in financial services",
        "AI infrastructure planning",
        "Linking AI projects to business objectives",
        "Local language AI product design",
        "Preparing for AI governance",
        "Measuring adoption and customer retention",
        "Scaling a validated AI pilot",

    ],

}


# ============================================================
# 3. GENERAL VALIDATION HELPERS
# ============================================================

def check(ok, message):
    base.check(ok, message)


def key(value):
    return base.bot.link_key(value)


def clean(summary):

    s = " ".join(summary.split())

    s = re.split(
        r"\[\s*\.{3}\s*\]|…|\.{3}|\bThe post\b",
        s,
        maxsplit=1
    )[0]

    ends = list(
        re.finditer(r"[.!?](?=\s|$)", s[:850])
    )

    return s[:ends[-1].end()] if ends else ""


def collect(seen, edition="monday", use_web=False):
    """Use publisher metadata, never search snippets, as editorial evidence."""
    candidates = base.collect(seen.copy())[:12]
    rows = []
    checked = set()
    used = set(seen)

    def verify(candidates):
        for candidate in candidates:
            url = candidate["link"]
            if url in checked:
                continue
            checked.add(url)
            try:
                host = sf.publisher_host(url)
                if not host:
                    continue
                item = vc.verify_web({"link": url, "topic": "agentic_ai"},
                                     base.bot.SSL_CONTEXT)
                summary = clean(item["summary"])
                keys = {key(url), base.bot.title_key(item["title"])}
                if len(summary) < 50 or keys & used:
                    continue
                used.update(keys)
                rows.append(dict(item, host=host, summary=summary,
                                 source=publisher_name(host)))
            except (ValueError, OSError):
                continue

    verify(candidates)
    if use_web and len(rows) < 2:
        api_key = os.getenv("TAVILY_API_KEY", "").strip()
        if api_key:
            try:
                verify(tavily.discover(api_key, "agentic_ai" if edition == "monday" else "africa_ai"))
            except tavily.TavilyUnavailable:
                print("Tavily unavailable; continuing with RSS or education.")
    print("Publisher-date checked editorial candidates:", len(rows))
    return rows[:8]


def publisher_name(host):
    return base.FEEDS.get(host, (host, ""))[0]


# ============================================================
# 4. DUPLICATE HISTORY
# ============================================================

def history():

    if base.HISTORY.exists():

        return set(
            json.loads(base.HISTORY.read_text())
        )

    return set()


def remember(keys):

    temp = base.HISTORY.with_suffix(".tmp")

    temp.write_text(
        json.dumps(sorted(history() | keys))
    )

    temp.replace(base.HISTORY)


def topic_for(edition, seen):

    return next(

        (
            t for t in TOPICS[edition]

            if key("education:" + t) not in seen
        ),

        ""

    )


# ============================================================
# 5. OPENAI STRUCTURED OUTPUT SCHEMA
# ============================================================

def schema():

    s = {"type": "string"}

    def obj(**fields):

        return {
            "type": "object",
            "properties": fields,
            "required": list(fields),
            "additionalProperties": False
        }

    def arr(item):

        return {
            "type": "array",
            "items": item
        }

    return obj(

        status={
            "type": "string",
            "enum": ["news", "education", "skip"]
        },

        headline=s,

        opening=s,

        evidence=arr(
            obj(
                id={"type": "integer"},
                fact=s,
                excerpt=s
            )
        ),

        sections=arr(
            obj(
                heading=s,
                body=s
            )
        ),

        example=s,

        action=s,

        visual_title=s,

        cards=arr(
            obj(
                label=s,
                detail=s
            )
        ),

    )


# ============================================================
# 6. ADVANCED OPENAI EDITORIAL GENERATION
# ============================================================

async def generate(rows, edition, topic):

    api_key = os.getenv("openai_api_key")

    check(api_key, "Missing openai_api_key.")

    prompt = (
        ROOT / "prompts" / "linkedin_editor.txt"
    ).read_text(encoding="utf-8")

    check(
        prompt.strip(),
        "Editorial prompt is empty."
    )

    items = [

        dict(
            id=i,
            source=x["source"],
            title=x["title"],
            summary=x["summary"],
            date=x["published"]
        )

        for i, x in enumerate(rows)

    ]

    data = dict(
        edition=edition,
        education_topic=topic,
        items=items
    )

    print(
        "Editorial model:",
        MODEL,
        "| Candidates:",
        len(items)
    )

    async with AsyncOpenAI(

        api_key=api_key,

        timeout=180,

        max_retries=0

    ) as client:

        response = await client.responses.create(

            model=MODEL,

            input=[

                {
                    "role": "developer",
                    "content": prompt
                },

                {
                    "role": "user",
                    "content": json.dumps(
                        data,
                        ensure_ascii=False
                    )
                },

            ],

            max_output_tokens=5000,

            store=False,

            text={

                "format": {

                    "type": "json_schema",

                    "name": "editorial_v6",

                    "strict": True,

                    "schema": schema(),

                }

            },

        )

    if response.usage:

        print(
            "Tokens: input =",
            response.usage.input_tokens,
            "| output =",
            response.usage.output_tokens
        )

    check(

        response.status == "completed"
        and response.output_text,

        "OpenAI response incomplete or refused. "
        "No automatic retry."

    )

    return json.loads(response.output_text)


# ============================================================
# 7. NUMERICAL VALIDATION
# ============================================================

def numbers(s):

    return set(
        re.findall(r"\d+(?:[,.]\d+)*", s)
    )


# ============================================================
# 8. EDITORIAL VALIDATION AND FORMATTING
# ============================================================

def compose(d, rows, topic):

    status = d["status"]

    check(
        status in ("news", "education"),
        "Editorial withheld."
    )

    evidence = d["evidence"]

    check(

        1 <= len(evidence) <= 2
        if status == "news"
        else not evidence,

        "Invalid evidence count."

    )

    h = base.heading
    text = base.text

    title = text(d["headline"], 120)

    sections = d["sections"]

    check(
        2 <= len(sections) <= 3,
        "Two or three analytical sections required."
    )

    facts = []
    refs = []
    notes = []

    hosts = set()

    keys = {
        base.bot.title_key(title)
    }

    # --------------------------------------------------------
    # Validate sources and facts.
    # --------------------------------------------------------

    for n, e in enumerate(evidence, 1):

        i = e["id"]

        check(
            type(i) is int and 0 <= i < len(rows),
            "Invalid source ID."
        )

        x = rows[i]

        host = x["host"]

        check(

            host not in hosts
            and sf.publisher_host(x["link"]) == host,

            "Duplicate publisher or invalid URL."

        )

        quote = " ".join(e["excerpt"].split())

        check(

            25 <= len(quote) <= 250
            and quote in clean(x["summary"]),

            "Source excerpt missing or incomplete."

        )

        fact = text(e["fact"], 350)

        check(

            numbers(fact) <= numbers(quote),

            "Unsupported number in fact."

        )

        publisher = publisher_name(host)

        if publisher.casefold() not in fact.casefold():

            fact = f"{publisher} — {fact}"

        facts.append(f"• {fact} [{n}]")

        source_title = text(x["title"], 300)

        if len(source_title) > 180:

            source_title = (
                source_title[:177].rstrip() + "…"
            )

        refs.append(

            f"[{n}] {publisher} — "
            f"{source_title}\n{x['link']}"

        )

        notes.append(

            f"[{n}] {publisher} | "
            f"{x['published']}\n{quote}"

        )

        check(

            base.bot.title_key(title)
            != base.bot.title_key(x["title"]),

            "Copied source headline."

        )

        hosts.add(host)

        keys.update([

            key(x["link"]),

            base.bot.title_key(x["title"])

        ])

    # --------------------------------------------------------
    # Validate original editorial sections.
    # --------------------------------------------------------

    check(
        len(sections) == 2,
        "Exactly two analytical sections required."
    )

    opening = text(d["opening"], 550)

    analysis = [

        (
            text(s["heading"], 65),
            text(s["body"], 550)
        )

        for s in sections

    ]

    example = text(d["example"], 550)

    action = text(d["action"], 350)

    visual_title = text(
        d["visual_title"],
        95
    )

    cards = d["cards"]

    check(
        len(cards) == 3,
        "Exactly three visual cards required."
    )

    visual = [

        (
            text(c["label"], 55),
            text(c["detail"], 145)
        )

        for c in cards

    ]

    check(

        len({
            x[0].casefold()
            for x in analysis
        }) == len(analysis),

        "Repeated section heading."

    )

    prose = " ".join(

        [
            title,
            opening,
            example,
            action,
            visual_title
        ]

        + [
            v
            for pair in analysis + visual
            for v in pair
        ]

    )

    check(

        not numbers(prose),

        "Use numerical claims only in cited facts."

    )

    check(

        not re.search(
            r"https?://|www\.|t\.me/",
            prose,
            re.I
        ),

        "Unexpected link in editorial."

    )

    # --------------------------------------------------------
    # Format the public LinkedIn post.
    # --------------------------------------------------------

    parts = [

        h(title),

        opening

    ]

    if status == "news":

        parts.append(

            h(

                "What the sources report"
                if len(facts) > 1
                else "What the source reports"

            )

            + "\n"

            + "\n\n".join(facts)

        )

        parts.append(
            h("Our perspective")
        )

    else:

        check(
            bool(topic),
            "No unused educational topic."
        )

        keys.add(
            key("education:" + topic)
        )

    for heading, body in analysis:

        parts.append(

            h(heading)

            + "\n"

            + body

        )

    parts.extend([

        h("Illustrative use case")
        + "\n"
        + example,

        h("Practical next step")
        + "\n"
        + action

    ])

    if status == "news":

        parts.append(
            "References in the first comment."
        )

    parts.append(

        "#AgenticAIAfrica "
        "#EnterpriseAI "
        "#AgenticAI "
        "#AIEngineering"

    )

    post = "\n\n".join(parts)

    words = len(

        (

            " ".join(

                [opening, example, action]

                + facts

                + [
                    body
                    for _, body in analysis
                ]

            )

        ).split()

    )

    check(
        100 <= words <= 300,
        f"Editorial word count outside limits: {words}."
    )

    check(

        len(post.encode("utf-16-le")) <= 5600,

        "Editorial too long."

    )

    # --------------------------------------------------------
    # Source comment and private verification notes.
    # --------------------------------------------------------

    comment = (

        h("References")
        + "\n\n"
        + "\n\n".join(refs)

        if refs

        else
        "No source comment needed for this educational article."

    )

    review = (

        "Publisher-metadata-based commentary. "
        "Read the original articles before posting."

        + "\n\n"
        + "\n\n".join(notes)

        if refs

        else

        "AI-generated educational article. "
        "No current news claim or external citation.\n"

        "Topic: " + topic

        + "\nCheck technical accuracy before posting."

    )

    review += (

        "\n\nImage description: "

        + visual_title

        + ". "

        + " ".join(

            f"{label}. {detail}"

            for label, detail in visual

        )

    )

    return post, comment, review, keys


# ============================================================
# 9. SAVE JSON SAFELY
# ============================================================

def save_json(path, data):

    path.parent.mkdir(
        exist_ok=True,
        parents=True
    )

    temp = path.with_suffix(".tmp")

    temp.write_text(

        json.dumps(
            data,
            ensure_ascii=False,
            default=str
        ),

        encoding="utf-8"

    )

    temp.replace(path)


# ============================================================
# 10. CREATE PREVIEW OR DELIVER TO TELEGRAM
# ============================================================

def finish(packet, preview, seen):

    d = packet["draft"]

    rows = packet["rows"]

    if d["status"] == "skip":

        print(
            "Editorial withheld. "
            "No draft was delivered."
        )

        return

    post, comment, review, keys = compose(

        d,

        rows,

        packet["topic"]

    )

    if keys & seen:

        print(
            "Editorial topic, headline or source "
            "already delivered."
        )

        return

    slot = key(

        f"linkedin:{packet['date']}:"
        f"{packet['edition']}"

    )

    with tempfile.TemporaryDirectory() as folder:

        image = Path(folder) / "graphic.png"

        base.graphic(d, image)

        if preview:

            dest = DRAFTS / datetime.now(

                ZoneInfo("Africa/Lagos")

            ).strftime(
                "%Y%m%d-%H%M%S-%f"
            )

            dest.mkdir(parents=True)

            for name, value in [

                ("post", post),

                ("comment", comment),

                ("review", review)

            ]:

                (dest / (name + ".txt")).write_text(

                    value,

                    encoding="utf-8"

                )

            (dest / "graphic.png").write_bytes(

                image.read_bytes()

            )

            save_json(

                dest / "meta.json",

                dict(
                    keys=sorted(keys),
                    slot=slot,
                    edition=packet["edition"]
                )

            )

            print("Preview saved in", dest)

            print("Nothing sent or published.")

        else:

            base.deliver(
                post,
                comment,
                review,
                image
            )

            remember(keys | {slot})

            print(
                "Private review delivered. "
                "No LinkedIn publication."
            )


# ============================================================
# 11. DELIVER A SAVED PREVIEW WITHOUT OPENAI
# ============================================================

def send_preview(value):

    folder = Path(value).resolve()

    check(

        folder.parent == DRAFTS.resolve(),

        "Select a folder inside drafts."

    )

    meta = json.loads(

        (folder / "meta.json").read_text(
            encoding="utf-8"
        )

    )

    keys = set(meta["keys"])

    if keys & history():

        print(
            "This content or source was already delivered."
        )

        return

    base.deliver(

        *[

            (folder / (n + ".txt")).read_text(
                encoding="utf-8"
            )

            for n in ("post", "comment", "review")

        ],

        folder / "graphic.png"

    )

    remember(keys | {meta["slot"]})

    print(

        "Private review delivered. "

        "No OpenAI call. "

        "No LinkedIn publication."

    )


# ============================================================
# 12. OFFLINE TESTING
# ============================================================

def self_test():

    d = dict(

        status="education",

        headline="Evaluating an enterprise AI pilot",

        opening=(
            "A team considering automation should first "
            "define its current workflow and the decision "
            "the pilot is intended to support."
        ),

        evidence=[],

        sections=[

            dict(

                heading="Set a baseline",

                body=(
                    "Document the effort involved in "
                    "completing the task, how exceptions "
                    "are resolved and which outcomes "
                    "a reviewer considers acceptable."
                )

            ),

            dict(

                heading="Test representative cases",

                body=(
                    "Include routine examples and difficult "
                    "inputs. Compare the proposed outputs "
                    "with expectations and review errors "
                    "before expanding the system."
                )

            ),

        ],

        example=(
            "Consider a fictional accounts team testing "
            "an assistant that extracts invoice fields. "
            "A reviewer checks the outputs against sample "
            "records before approving any workflow change."
        ),

        action=(
            "Document the acceptance criteria and decide "
            "who will review the pilot. Revisit the results "
            "before connecting the assistant to operational "
            "systems."
        ),

        visual_title="Evaluate an AI pilot",

        cards=[

            dict(
                label="Baseline",
                detail="Document the existing process."
            ),

            dict(
                label="Test",
                detail="Use representative fictional records."
            ),

            dict(
                label="Review",
                detail="Check quality before expanding."
            ),

        ],

    )

    topic = "Choosing a workflow for an AI pilot"

    fixture = dict(

        host="disruptafrica.com",

        title="Offline example",

        published="Test",

        source="Disrupt Africa",

        link="https://disruptafrica.com/example/",

        summary=(
            "A fictional team tested "
            "an AI workflow with staff."
        )

    )

    post, _, _, _ = compose(d, [], topic)

    check(

        "References in the first comment." not in post,

        "Invented references."

    )

    news = dict(

        d,

        status="news",

        evidence=[

            dict(
                id=0,
                fact=fixture["summary"],
                excerpt=fixture["summary"]
            )

        ]

    )

    check(

        "Disrupt Africa"
        in compose(news, [fixture], topic)[0],

        "Attribution failed."

    )

    # Reject an unsupported numerical claim.

    try:

        invalid = dict(

            news,

            evidence=[

                dict(
                    id=0,
                    fact="Tested with 999 staff.",
                    excerpt=fixture["summary"]
                )

            ]

        )

        compose(invalid, [fixture], topic)

    except ValueError:

        pass

    else:

        raise ValueError(
            "Unsupported number accepted."
        )

    check(

        clean(

            fixture["summary"]

            + " It represented 14 per cent of the [...]"

        )

        == fixture["summary"],

        "Truncated evidence retained."

    )

    with tempfile.TemporaryDirectory() as folder:

        base.graphic(

            d,

            Path(folder) / "graphic.png"

        )

    print(
        "Offline education, news, "
        "evidence and graphic tests passed."
    )

    print("No OpenAI or Telegram call.")


# ============================================================
# 13. MAIN APPLICATION
# ============================================================

async def main():

    p = argparse.ArgumentParser()

    modes = p.add_mutually_exclusive_group()

    for name in (

        "preview",

        "replay",

        "self-test",

        "test",

        "discover",

        "check-links",

        "evidence"

    ):

        modes.add_argument(
            "--" + name,
            action="store_true"
        )

    modes.add_argument("--send-preview")

    p.add_argument(

        "--edition",

        choices=["auto", "monday", "friday"],

        default="auto"

    )

    p.add_argument(

        "--education-only",

        action="store_true"

    )

    p.add_argument("--web-search", action="store_true",
                   help="Allow one Tavily request if RSS evidence is sparse")
    args = p.parse_args()

    if args.self_test:

        self_test()

        return

    if args.test or args.discover:

        await base.main()

        return

    if args.send_preview:

        send_preview(args.send_preview)

        return

    if args.evidence or args.check_links:

        for x in collect(set()):

            ok = True  # collect already checked the original publisher

            print(

                "OK" if ok else "BLOCKED",

                x["link"]

            )

            if ok and args.evidence:

                print(x["summary"])

        return

    seen = history()

    # --------------------------------------------------------
    # Replay an existing AI response without another request.
    # --------------------------------------------------------

    if args.replay:

        check(
            CACHE.is_file(),
            "No saved response."
        )

        packet = json.loads(

            CACHE.read_text(
                encoding="utf-8"
            )

        )

        check(

            packet.get("version") == 6,

            "Old preview. Generate a new v6 preview once."

        )

        print(
            "Replaying saved response. No OpenAI request."
        )

        finish(packet, True, seen)

        return

    # --------------------------------------------------------
    # Determine editorial edition and check duplicates.
    # --------------------------------------------------------

    now = datetime.now(
        ZoneInfo("Africa/Lagos")
    )

    edition = args.edition

    if edition == "auto":

        edition = (

            "monday"

            if now.weekday() == 0

            else "friday"

        )

    slot = key(
        f"linkedin:{now.date()}:{edition}"
    )

    if not args.preview and slot in seen:

        print("Already delivered today.")

        return

    topic = topic_for(
        edition,
        seen
    )

    # --------------------------------------------------------
    # Gather validated source candidates.
    # --------------------------------------------------------

    rows = (

        []

        if args.education_only

        else collect(seen, edition, args.web_search)

    )

    if not rows and not topic:

        print(
            "No usable source or unused educational topic."
        )

        return

    # --------------------------------------------------------
    # One OpenAI call for either news or education.
    # --------------------------------------------------------

    draft = await generate(

        rows,

        edition,

        topic

    )

    packet = dict(

        version=6,

        date=str(now.date()),

        edition=edition,

        model=MODEL,

        topic=topic,

        rows=rows,

        draft=draft

    )

    save_json(CACHE, packet)

    print("AI response saved locally.")

    finish(
        packet,
        args.preview,
        seen
    )


# ============================================================
# 14. ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except Exception as exc:

        if type(exc) is ValueError:

            print(str(exc))

        else:

            print(

                "Workflow stopped:",

                type(exc).__name__,

                getattr(exc, "status_code", "")

            )

        raise SystemExit(1) from None