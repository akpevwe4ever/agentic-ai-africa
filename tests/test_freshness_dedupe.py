"""
Agentic AI Africa Intelligence

Offline regression tests for:
- Article freshness
- URL duplicate detection
- Cross-publisher headline matching
- Syndicated summaries
- Persistent processing history
- Duplicate prevention across processing cycles

No live OpenAI or Telegram requests are required.
"""

import asyncio
import tempfile
import time
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from urllib.parse import parse_qs, urlsplit

import script


def item(
    title=(
        "Nvidia launches enterprise AI agent "
        "platform for finance teams"
    ),
    link="https://example.com/ai",
    summary="A company reports an enterprise AI release.",
):

    return {
        "title": title,
        "link": link,
        "summary": summary,
        "source": "Example",
        "published": "2026-12-30",
    }


# =============================================================================
# 1. FRESHNESS TESTS
# =============================================================================

class FreshnessTests(unittest.TestCase):

    def test_three_days_exact_boundary(self):

        now = 1800000000

        def entry(age):

            return {
                "published_parsed": time.gmtime(
                    now - age
                )
            }

        self.assertIsNotNone(
            script.fresh_publication(
                entry(72 * 3600),
                30,
                now,
            )
        )

        self.assertIsNone(
            script.fresh_publication(
                entry(72 * 3600 + 1),
                30,
                now,
            )
        )

        self.assertIsNone(
            script.fresh_publication(
                entry(-1),
                30,
                now,
            )
        )


    def test_unknown_or_updated_only_date_is_rejected(self):

        self.assertIsNone(
            script.fresh_publication(
                {},
                3,
                1800000000,
            )
        )

        self.assertIsNone(
            script.fresh_publication(
                {
                    "updated_parsed": time.gmtime(
                        1800000000
                    )
                },
                3,
                1800000000,
            )
        )


    def test_old_publication_with_fresh_update_is_rejected(self):

        now = 1800000000

        entry = {
            "published_parsed": time.gmtime(
                now - 4 * 86400
            ),
            "updated_parsed": time.gmtime(
                now - 60
            ),
        }

        self.assertIsNone(
            script.fresh_publication(
                entry,
                3,
                now,
            )
        )


    def test_all_searches_and_groups_have_three_day_limit(self):

        for _, max_age, urls in script.FEED_GROUPS:

            self.assertEqual(
                max_age,
                3,
            )

            for url in urls:

                if urlsplit(url).hostname == "news.google.com":

                    query = parse_qs(
                        urlsplit(url).query
                    )["q"][0]

                    self.assertIn(
                        "when:3d",
                        query,
                    )


    def test_rss_parser_selects_newest_and_drops_old_and_unknown(self):

        now = 1800000000

        def entry(title, age=None):

            row = {
                "title": title,
                "link": (
                    "https://example.com/"
                    + title.replace(" ", "-")
                ),
                "summary": "AI news",
            }

            if age is not None:

                row["published_parsed"] = time.gmtime(
                    now - age
                )

            return row

        rows = [
            entry("AI older", 7200),
            entry("AI unknown"),
            entry("AI stale", 4 * 86400),
            entry("AI newest", 60),
        ]

        response = Mock()

        response.__enter__ = Mock(
            return_value=response
        )

        response.__exit__ = Mock(
            return_value=False
        )

        response.read.return_value = b"<rss/>"

        opener = Mock()

        opener.open.return_value = response

        parsed = SimpleNamespace(
            entries=rows,
            feed={"title": "Example"},
        )

        with patch.object(
            script,
            "build_opener",
            return_value=opener,
        ), patch.object(
            script.feedparser,
            "parse",
            return_value=parsed,
        ), patch.object(
            script.time,
            "time",
            return_value=now,
        ):

            ok, found = script.read_feed(
                "https://example.com/feed",
                30,
            )

        self.assertTrue(ok)

        self.assertEqual(
            [
                row["title"]
                for row in found
            ],
            [
                "AI newest",
                "AI older",
            ],
        )

        self.assertNotIn(
            "_published_ts",
            found[0],
        )


# =============================================================================
# 2. DUPLICATE DETECTION TESTS
# =============================================================================

class DeduplicationTests(unittest.TestCase):

    def setUp(self):

        self.tmp = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.tmp.cleanup
        )

        self.path = (
            Path(self.tmp.name)
            / "processed_links.txt"
        )

        self.history_patch = patch.object(
            script,
            "HISTORY_FILE",
            self.path,
        )

        self.history_patch.start()

        self.addCleanup(
            self.history_patch.stop
        )


    def test_tracking_and_fragment_variants(self):

        original = item(
            link=(
                "https://example.com/article"
                "?id=12&utm_source=rss#top"
            )
        )

        history = set()

        script.remember(
            original,
            history,
            delivered=True,
        )

        changed = item(
            title="Entirely different title",
            link=(
                "https://example.com/article"
                "?fbclid=aaa&id=12"
            ),
        )

        self.assertTrue(
            script.already_seen(
                changed,
                script.load_processed_links(),
            )
        )

        self.assertNotEqual(
            script.canonical_key(
                "https://example.com/article?id=12"
            ),
            script.canonical_key(
                "https://example.com/article?id=13"
            ),
        )


    def test_old_hashes_still_work(self):

        row = item(
            link=(
                "https://example.com/article"
                "?utm_source=rss"
            )
        )

        old = {
            script.legacy_canonical_key(
                row["link"]
            )
        }

        self.assertTrue(
            script.already_seen(
                row,
                old,
            )
        )

        self.assertTrue(
            script.already_seen(
                row,
                {
                    script.title_key(
                        row["title"]
                    )
                },
            )
        )


    def test_rearranged_headline_across_sources(self):

        history = set()

        script.remember(
            item(),
            history,
            delivered=True,
        )

        alternative = item(
            (
                "Enterprise AI agent platform for "
                "finance teams unveiled by Nvidia"
            ),
            "https://other.example/second",
        )

        self.assertTrue(
            script.already_seen(
                alternative,
                script.load_processed_links(),
            )
        )


    def test_distinct_entities_and_amounts_do_not_match(self):

        history = set()

        row = item(
            (
                "Acme raises 20 million dollars "
                "to expand enterprise AI services"
            )
        )

        script.remember(
            row,
            history,
            delivered=True,
        )

        self.assertFalse(
            script.already_seen(
                item(
                    (
                        "Acme raises 30 million dollars "
                        "to expand enterprise AI services"
                    ),
                    "https://example.com/b",
                ),
                history,
            )
        )

        self.assertFalse(
            script.already_seen(
                item(
                    (
                        "Other raises 20 million dollars "
                        "to expand enterprise AI services"
                    ),
                    "https://example.com/c",
                ),
                history,
            )
        )


    def test_syndicated_substantial_summary(self):

        summary = (
            "The company reported a new enterprise product "
            "this morning and described how finance teams "
            "can review invoices securely while staff retain "
            "authority over approvals and customer records."
        )

        history = set()

        script.remember(
            item(summary=summary),
            history,
            delivered=True,
        )

        self.assertTrue(
            script.already_seen(
                item(
                    "Different headline",
                    "https://other.example/report",
                    summary,
                ),
                history,
            )
        )


    def test_rejection_does_not_mark_story_globally(self):

        history = set()

        row = item()

        script.remember(
            row,
            history,
        )

        self.assertTrue(
            script.already_seen(
                row,
                history,
            )
        )

        duplicate = item(
            link="https://elsewhere.example/ai"
        )

        self.assertFalse(
            script.already_seen(
                duplicate,
                history,
            )
        )


    def test_history_remains_hash_only_and_durable(self):

        old = script.link_key(
            "https://example.com/old"
        )

        self.path.write_text(
            old + "\n",
            encoding="utf-8",
        )

        history = script.load_processed_links()

        script.remember(
            item(),
            history,
            delivered=True,
        )

        self.assertIn(
            old,
            script.load_processed_links(),
        )

        for line in self.path.read_text().splitlines():

            self.assertRegex(
                line,
                r"^[0-9a-f]{64}$",
            )


# =============================================================================
# 3. PROCESSING AND DELIVERY TESTS
# =============================================================================

class DeliveryTests(unittest.IsolatedAsyncioTestCase):

    async def test_same_story_publishes_only_once_in_cycle_and_next_run(self):

        first = item()

        second = item(
            (
                "Enterprise AI agent platform for "
                "finance teams unveiled by Nvidia"
            ),
            "https://other.example/second",
        )

        for candidate in (first, second):
            candidate.update(original_date_checked=True, verified_kind="news",
                             original_published_at=script.datetime.now(script.timezone.utc).isoformat())

        result = {
            "category": "enterprise_ai",
            "bullets": [
                "One fact.",
                "Another fact.",
            ],
            "job_location": None,
            "next_step": None,
        }

        async def no_delay(coroutine, timeout):

            coroutine.close()

        with tempfile.TemporaryDirectory() as directory:

            with patch.object(
                script,
                "HISTORY_FILE",
                Path(directory) / "processed_links.txt",
            ), patch.object(
                script,
                "fetch_new_items",
                return_value=[first, second],
            ), patch.object(
                script,
                "analyze_with_ai",
                new=AsyncMock(
                    return_value=result
                ),
            ) as analyze, patch.object(
                script,
                "send_to_telegram",
                new=AsyncMock(),
            ) as send, patch.object(
                script.asyncio,
                "wait_for",
                side_effect=no_delay,
            ):

                await script.process_feeds(
                    "fake",
                    "@public",
                    None,
                    None,
                    "",
                    set(),
                    asyncio.Event(),
                    False,
                )

                await script.process_feeds(
                    "fake",
                    "@public",
                    None,
                    None,
                    "",
                    script.load_processed_links(),
                    asyncio.Event(),
                    False,
                )

                self.assertEqual(
                    send.await_count,
                    1,
                )

                self.assertEqual(
                    analyze.await_count,
                    1,
                )


if __name__ == "__main__":

    unittest.main()