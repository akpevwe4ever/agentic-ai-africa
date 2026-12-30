#!/usr/bin/env python3
"""Agentic AI Africa — private editorial draft workflow."""

import argparse
import asyncio
import json
import re
import sys
import tempfile

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import review_base as base


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = base.ROOT
DRAFTS = ROOT / "drafts"
CACHE = DRAFTS / "last_ai_response.json"

original_collect = base.collect


# ============================================================
# PREPARED EDUCATIONAL CONTENT
# ============================================================

GUIDES = {
    "monday": [
        (
            "How should an enterprise evaluate an AI pilot?",
            "Before automating a workflow, define what a useful result would look like.",
            [
                (
                    "Establish a baseline",
                    "Record current processing time, errors and review effort."
                ),
                (
                    "Test on examples",
                    "Use representative cases and include difficult exceptions."
                ),
                (
                    "Review the outcome",
                    "Compare quality and cost before expanding the pilot."
                ),
            ],
            "Begin with one bounded workflow and document the acceptance criteria."
        ),
        (
            "Where should an AI agent request approval?",
            "Consider an agent that prepares changes to supplier records. Define its permissions before deployment.",
            [
                (
                    "Limit access",
                    "Restrict access to the records required for the task."
                ),
                (
                    "Validate the proposal",
                    "Check the evidence and flag unresolved discrepancies."
                ),
                (
                    "Require approval",
                    "Ask an authorised person to approve any consequential change."
                ),
            ],
            "Test these controls with fictional records before connecting live business systems."
        ),
    ],

    "friday": [
        (
            "How can founders assess the value of an AI product?",
            "An impressive AI demonstration is only one part of evaluating a business opportunity.",
            [
                (
                    "Identify the problem",
                    "Estimate the cost of the existing workflow."
                ),
                (
                    "Validate customer demand",
                    "Ask prospective customers what they would pay to solve it."
                ),
                (
                    "Measure business value",
                    "Compare expected benefits with delivery and operating costs."
                ),
            ],
            "Use a small pilot to test these assumptions before expanding the product."
        ),
        (
            "What should businesses evaluate before buying an AI tool?",
            "A useful evaluation starts with the organisation's own needs and constraints.",
            [
                (
                    "Check the use case",
                    "Define the task and the quality of output required."
                ),
                (
                    "Assess integration",
                    "Identify data access, security and workflow requirements."
                ),
                (
                    "Estimate total cost",
                    "Include subscriptions, integration and ongoing review."
                ),
            ],
            "Compare candidate tools on the same representative tasks before committing."
        ),
    ],
}


# ============================================================
# VALIDATION HELPERS
# ============================================================

def check(ok, message):
    base.check(ok, message)


def clean(value):

    s = " ".join(value.split())

    s = re.split(
        r"\[\s*\.{3}\s*\]|…|\.{3}|\bThe post\b",
        s,
        maxsplit=1
    )[0]

    ends = list(
        re.finditer(r"[.!?](?=\s|$)", s[:850])
    )

    return s[:ends[-1].end()] if ends else ""


def collect(seen):

    return [
        dict(x, summary=s)
        for x in original_collect(seen)
        if len(s := clean(x["summary"])) >= 50
    ]


def numbers(s):

    return set(
        re.findall(r"\d+(?:[,.]\d+)*", s)
    )


# ============================================================
# SOURCE-BASED EDITORIAL GENERATION
# ============================================================

def news(d, rows):

    check(
        d["status"] == "ready",
        "Draft was withheld."
    )

    evidence = d["evidence"]

    check(
        1 <= len(evidence) <= 2,
        "One or two sources required."
    )

    facts = []
    links = []
    notes = []

    keys = set()
    hosts = set()

    for n, e in enumerate(evidence, 1):

        i = e["id"]

        check(
            type(i) is int and 0 <= i < len(rows),
            "Invalid source ID."
        )

        x = rows[i]

        host = x["host"]

        check(
            host not in hosts,
            "Duplicate publisher."
        )

        check(
            base.direct(x["link"], host),
            "Invalid publisher URL."
        )

        quote = " ".join(e["excerpt"].split())

        check(
            25 <= len(quote) <= 250
            and quote in clean(x["summary"]),
            "Evidence excerpt missing or incomplete."
        )

        fact = base.text(e["fact"], 350)

        check(
            numbers(fact) <= numbers(quote),
            "Unsupported numerical value."
        )

        publisher = base.FEEDS[host][0]

        # Automatically provide source attribution.

        if publisher.casefold() not in fact.casefold():

            fact = f"{publisher} — {fact}"

        facts.append(
            f"• {fact} [{n}]"
        )

        links.append(
            f"[{n}] {publisher} — "
            f"{base.text(x['title'], 300)}\n"
            f"{x['link']}"
        )

        notes.append(
            f"[{n}] {publisher} | "
            f"{x['published']}\n{quote}"
        )

        hosts.add(host)

        keys.update([
            base.bot.link_key(x["link"]),
            base.bot.title_key(x["title"])
        ])

        check(
            base.bot.title_key(d["headline"])
            != base.bot.title_key(x["title"]),
            "Headline repeats source."
        )

    h = base.heading

    title = (
        "What the source reports"
        if len(facts) == 1
        else "What the sources report"
    )

    post = "\n\n".join([
        h(base.text(d["headline"], 120)),

        base.text(d["opening"]),

        h(title) + "\n" + "\n\n".join(facts),

        h("Our perspective")
        + "\n"
        + base.text(d["analysis"], 900),

        h("A practical next step")
        + "\n"
        + base.text(d["action"]),

        "References in the first comment.",

        "#AgenticAIAfrica #EnterpriseAI #AgenticAI",
    ])

    comment = (
        h("References")
        + "\n\n"
        + "\n\n".join(links)
    )

    review = (
        "RSS-based editorial. Verify the full articles."
        + "\n\n"
        + "\n\n".join(notes)
    )

    return d, post, comment, review, keys


# ============================================================
# EDUCATIONAL FALLBACK
# ============================================================

def guide(edition, seen, reason):

    h = base.heading

    for title, opening, points, action in GUIDES[edition]:

        key = base.bot.link_key("guide:" + title)

        if key in seen:
            continue

        d = dict(
            visual_title=title,
            cards=[
                dict(label=label, detail=detail)
                for label, detail in points
            ]
        )

        post = "\n\n".join([

            h(title),

            opening,

            h("A practical framework"),

            "\n\n".join(
                f"• {label} — {detail}"
                for label, detail in points
            ),

            h("A practical next step")
            + "\n"
            + action,

            "Illustrative educational guidance.",

            "#AgenticAIAfrica #EnterpriseAI #AgenticAI",
        ])

        review = (
            "Educational fallback. "
            + reason
            + "\nNo current news claims or external "
              "article citations. Review before posting."
        )

        return (
            d,
            post,
            "No source comment needed for this educational guide.",
            review,
            {key}
        )

    return None


# ============================================================
# BUILD AND VALIDATE EDITORIAL CONTENT
# ============================================================

def build(d, rows, edition, seen, path):

    if d.get("status") == "ready":

        try:

            result = news(d, rows)

            base.graphic(result[0], path)

            return result

        except ValueError as exc:

            reason = "News validation withheld: " + str(exc)

            print(reason)

    else:

        reason = "Insufficient suitable news evidence."

        print(reason)

    result = guide(edition, seen, reason)

    if result:

        base.graphic(result[0], path)

        print("Using an original educational guide.")

    return result


# ============================================================
# DUPLICATE HISTORY
# ============================================================

def load_history():

    if base.HISTORY.exists():

        return set(
            json.loads(base.HISTORY.read_text())
        )

    return set()


def remember(keys):

    tmp = base.HISTORY.with_suffix(".tmp")

    tmp.write_text(
        json.dumps(
            sorted(load_history() | keys)
        )
    )

    tmp.replace(base.HISTORY)


# ============================================================
# SAVE PRIVATE LOCAL PREVIEW
# ============================================================

def save_preview(result, image, edition, slot):

    _, post, comment, review, keys = result

    dest = DRAFTS / datetime.now(
        ZoneInfo("Africa/Lagos")
    ).strftime("%Y%m%d-%H%M%S-%f")

    dest.mkdir(parents=True)

    for name, content in [
        ("post", post),
        ("comment", comment),
        ("review", review)
    ]:

        (dest / (name + ".txt")).write_text(
            content,
            encoding="utf-8"
        )

    (dest / "graphic.png").write_bytes(
        image.read_bytes()
    )

    (dest / "meta.json").write_text(

        json.dumps(
            dict(
                keys=sorted(keys),
                slot=slot,
                edition=edition
            )
        ),

        encoding="utf-8"
    )

    print("Preview saved in", dest)


# ============================================================
# SEND EXISTING PREVIEW WITHOUT ANOTHER AI REQUEST
# ============================================================

def send_preview(value):

    folder = Path(value).resolve()

    check(
        folder.parent == DRAFTS.resolve(),
        "Select a folder inside drafts."
    )

    meta = json.loads(
        (folder / "meta.json").read_text()
    )

    keys = set(meta["keys"]) | {meta["slot"]}

    if keys & load_history():

        print(
            "This preview or its source was already delivered."
        )

        return

    base.deliver(

        *[
            (folder / (name + ".txt")).read_text(
                encoding="utf-8"
            )
            for name in ("post", "comment", "review")
        ],

        folder / "graphic.png"

    )

    remember(keys)

    print(
        "Private review delivered. "
        "No OpenAI call. No LinkedIn publication."
    )


# ============================================================
# OFFLINE TESTS
# ============================================================

def self_test():

    a = "A fictional company tests an AI workflow with staff."

    b = "A fictional supplier launches a tool for 100 teams."

    rows = [

        dict(
            host=host,
            title="Example " + str(i),
            published="Test",
            link="https://" + host + "/example/",
            summary=s
        )

        for i, (host, s) in enumerate(

            zip(
                ["disruptafrica.com", "techcrunch.com"],
                [a, b]
            )
        )
    ]

    d = dict(

        base.SAMPLE,

        status="ready",

        headline="Evaluate an AI workflow",

        opening="Define the task.",

        analysis="Use representative examples.",

        action="Ask a reviewer to assess the results.",

        evidence=[
            dict(id=0, fact=a, excerpt=a),
            dict(id=1, fact=b, excerpt=b)
        ]

    )

    with tempfile.TemporaryDirectory() as folder:

        image = Path(folder) / "graphic.png"

        result = build(
            d, rows, "friday", set(), image
        )

        check(
            "Disrupt Africa — " + a in result[1],
            "Attribution failed."
        )

        check(
            "TechCrunch — " + b in result[1],
            "Attribution failed."
        )

        # Verify single-source editorial generation.

        single = dict(
            d,
            evidence=d["evidence"][:1]
        )

        check(
            base.heading("What the source reports")
            in news(single, rows)[1],
            "Single source failed."
        )

        # Verify incomplete evidence removal.

        check(
            clean(
                a + " It accounted for 14 per cent of the [...]"
            ) == a,
            "Incomplete sentence retained."
        )

        # Verify unsupported number rejection.

        invalid = dict(

            d,

            evidence=[
                dict(
                    id=1,
                    fact="999 teams.",
                    excerpt=b
                )
            ]
        )

        try:

            news(invalid, rows)

        except ValueError:

            pass

        else:

            raise ValueError(
                "Unsupported number accepted."
            )

        # Test educational guide generation and duplicates.

        for edition in GUIDES:

            seen = set()

            for _ in GUIDES[edition]:

                result = build(
                    dict(status="skip"),
                    [],
                    edition,
                    seen,
                    image
                )

                check(
                    result is not None
                    and image.is_file(),
                    "Guide failed."
                )

                seen.update(result[4])

            check(
                guide(edition, seen, "Test") is None,
                "Guide repeated."
            )

    print(
        "Offline tests passed. "
        "No OpenAI or Telegram call."
    )


# ============================================================
# MAIN APPLICATION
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

    args = p.parse_args()

    # Offline tests.

    if args.self_test:

        self_test()

        return

    # Existing Telegram connection tools.

    if args.test or args.discover:

        await base.main()

        return

    # Deliver an already-generated preview.

    if args.send_preview:

        send_preview(args.send_preview)

        return

    # Free source and URL checks.

    if args.evidence or args.check_links:

        for x in collect(set()):

            ok = base.reachable(
                x["link"],
                x["host"]
            )

            print(
                "OK" if ok else "BLOCKED",
                x["source"],
                x["link"]
            )

            if ok and args.evidence:

                print(x["summary"])

        print("No OpenAI call.")

        return

    # Nigeria business timezone.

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

    seen = load_history()

    # Replay a previous AI response without additional cost.

    if args.replay:

        check(
            CACHE.is_file(),
            "No saved AI preview response."
        )

        packet = json.loads(
            CACHE.read_text(encoding="utf-8")
        )

        print(
            "Replaying preview saved:",
            packet["saved_at"]
        )

        d = packet["draft"]

        rows = packet["rows"]

        edition = packet["edition"]

        print("No OpenAI call.")

    else:

        slot = base.bot.link_key(
            f"linkedin:{now.date()}:{edition}"
        )

        if not args.preview and slot in seen:

            print("Already delivered today.")

            return

        rows = [

            x

            for x in collect(
                set()
                if args.preview
                else seen.copy()
            )

            if base.reachable(
                x["link"],
                x["host"]
            )
        ]

        # Call OpenAI only when source evidence is available.

        d = (
            await base.generate(rows, edition)
            if rows
            else dict(status="skip")
        )

        if args.preview:

            DRAFTS.mkdir(exist_ok=True)

            tmp = CACHE.with_suffix(".tmp")

            tmp.write_text(

                json.dumps(

                    dict(
                        saved_at=now.isoformat(),
                        edition=edition,
                        rows=rows,
                        draft=d
                    ),

                    ensure_ascii=False,

                    default=str

                ),

                encoding="utf-8"

            )

            tmp.replace(CACHE)

            print("Preview response saved locally.")

    slot = base.bot.link_key(
        f"linkedin:{now.date()}:{edition}"
    )

    # Build final editorial and visual.

    with tempfile.TemporaryDirectory() as folder:

        image = Path(folder) / "graphic.png"

        result = build(
            d,
            rows,
            edition,
            seen,
            image
        )

        if result is None:

            print(
                "No suitable draft or unused educational "
                "guide. Nothing sent."
            )

            return

        # Local preview mode.

        if args.preview or args.replay:

            save_preview(
                result,
                image,
                edition,
                slot
            )

            print("Nothing sent or published.")

        # Private Telegram delivery mode.

        else:

            _, post, comment, review, keys = result

            if keys & seen:

                print("Content already delivered.")

                return

            base.deliver(
                post,
                comment,
                review,
                image
            )

            remember(keys | {slot})

            print(
                "Private review delivered. "
                "Nothing published on LinkedIn."
            )


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except Exception as exc:

        print(
            str(exc)
            if type(exc) is ValueError
            else type(exc).__name__
        )

        raise SystemExit(1) from None