"""Offline original-source checks; zero live services or credentials."""
import asyncio
import unittest
import sys
from pathlib import Path
from urllib.request import Request
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import script
import source_freshness as sf

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
URL = "https://techcrunch.com/ai-new/"
OLD_URL = "https://techcrunch.com/2026/10/17/old-ai/"
RECENT = "2026-12-31T12:00:00Z"


def meta(value, key="article:published_time"):
    return f'<html><head><meta property="{key}" content="{value}"></head></html>'


class PublisherMetadataTests(unittest.TestCase):
    def test_recent_original_date_passes(self):
        self.assertEqual(sf.page_date(meta(RECENT), URL, NOW).date().isoformat(), "2026-12-31")

    def test_october_article_rejected_despite_recent_rss(self):
        with self.assertRaisesRegex(sf.SourceRejected, "stale_original_date"):
            sf.page_date(meta("2026-10-17T12:00:00Z"), OLD_URL, NOW)

    def test_republished_url_conflicts(self):
        with self.assertRaisesRegex(sf.SourceRejected, "conflicting_url_date"):
            sf.page_date(meta(RECENT), OLD_URL, NOW)

    def test_recent_modified_only_rejected(self):
        with self.assertRaisesRegex(sf.SourceRejected, "original_date_missing"):
            sf.page_date(meta(RECENT, "article:modified_time"), URL, NOW)

    def test_jsonld_original_date_passes(self):
        html = '<script type="application/ld+json">{"@type":"NewsArticle","datePublished":"2026-12-31T12:00:00Z","dateModified":"2027-01-01T10:00:00Z"}</script>'
        self.assertEqual(sf.page_date(html, URL, NOW).date().isoformat(), "2026-12-31")

    def test_jsonld_old_original_new_modified_rejected(self):
        html = '<script type="application/ld+json">{"@type":"NewsArticle","datePublished":"2026-10-17T12:00:00Z","dateModified":"2026-12-31T12:00:00Z"}</script>'
        with self.assertRaisesRegex(sf.SourceRejected, "stale_original_date"):
            sf.page_date(html, URL, NOW)

    def test_conflicting_metadata_rejected(self):
        html = meta(RECENT) + '<script type="application/ld+json">{"@type":"NewsArticle","datePublished":"2026-10-17T12:00:00Z"}</script>'
        with self.assertRaisesRegex(sf.SourceRejected, "conflicting_original_dates"):
            sf.page_date(html, URL, NOW)

    def test_future_invalid_and_naive_date_rejected(self):
        for value, reason in [
            ("2027-01-02", "future_original_date"),
            ("2026-12-31T15:00:00", "invalid_original_date"),
            ("December 31", "invalid_original_date"),
        ]:
            with self.subTest(value=value), self.assertRaisesRegex(sf.SourceRejected, reason):
                sf.page_date(meta(value), URL, NOW)

    def test_exact_72_hours(self):
        self.assertIsNotNone(sf.page_date(meta("2026-12-29T12:00:00Z"), URL, NOW))
        with self.assertRaisesRegex(sf.SourceRejected, "stale_original_date"):
            sf.page_date(meta("2026-12-29T11:59:59Z"), URL, NOW)

    def test_date_only_conservative(self):
        with self.assertRaisesRegex(sf.SourceRejected, "stale_original_date"):
            sf.page_date(meta("2026-12-29"), URL, NOW)

    def test_explicit_time_disagrees_with_new_metadata(self):
        html = meta(RECENT) + '<time itemprop="datePublished" datetime="2026-10-17T12:00:00Z">October 17</time>'
        with self.assertRaisesRegex(sf.SourceRejected, "conflicting_original_dates"):
            sf.page_date(html, URL, NOW)

    def test_direct_feed_cross_domain_redirect_rejected(self):
        req = Request("https://techcrunch.com/category/artificial-intelligence/feed/")
        with self.assertRaisesRegex(ValueError, "outside its domain"):
            script.SecureRedirect().redirect_request(req, None, 302, "", {}, "https://example.com/rss")

    def test_google_news_and_lookalike_urls_blocked(self):
        for url in [
            "https://news.google.com/rss/articles/example",
            "https://techcrunch.com.evil.example/article",
            "https://techcrunch.com@evil.example/article",
            "https://techcrunch.com:8443/article",
            "http://techcrunch.com/article",
            "https://techcrunch.com/",
        ]:
            with self.subTest(url=url):
                self.assertIsNone(sf.publisher_host(url))
                with patch.object(sf, "build_opener") as opener:
                    with self.assertRaisesRegex(sf.SourceRejected, "untrusted_publisher"):
                        sf.verify_article(url, script.SSL_CONTEXT)
                    opener.assert_not_called()

    def test_redirect_blocked(self):
        with self.assertRaisesRegex(sf.SourceRejected, "redirect_unverified"):
            sf.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.com")

    def test_other_article_metadata_not_used(self):
        html = '<script type="application/ld+json">{"@type":"NewsArticle","url":"https://techcrunch.com/other/","datePublished":"2026-12-31T12:00:00Z"}</script>'
        with self.assertRaisesRegex(sf.SourceRejected, "original_date_missing"):
            sf.page_date(html, URL, NOW)

    def test_conflicting_canonical_page_rejected(self):
        html = '<head><link rel="canonical" href="https://techcrunch.com/other/"><meta property="article:published_time" content="' + RECENT + '"></head>'
        with self.assertRaisesRegex(sf.SourceRejected, "conflicting_canonical_url"):
            sf.page_date(html, URL, NOW)


def candidate(url=URL):
    return {"title": "AI engineering update", "summary": "AI news", "link": url,
            "source": "Example feed", "published": "2026-12-31", "topic": "Industry"}


class DiscoveryTests(unittest.TestCase):
    def test_checked_publisher_date_replaces_feed_date(self):
        with patch.object(script, "fetch_rss_candidates", return_value=[candidate()]) as rss, patch.object(
            sf, "verify_article", return_value=datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
        ):
            item = script.fetch_new_items(set())[0]
        self.assertEqual(item["published"], "2026-12-30")
        self.assertEqual(item["rss_reported_date"], "2026-12-31")
        self.assertTrue(item["original_date_checked"])
        for _, _, urls in rss.call_args.args[1]:
            self.assertTrue(all(sf.publisher_host(url) for url in urls))

    def test_google_wrapper_not_even_fetched(self):
        with patch.object(script, "fetch_rss_candidates", return_value=[candidate("https://news.google.com/rss/articles/sample")]), patch.object(sf, "verify_article") as verify:
            self.assertEqual(script.fetch_new_items(set()), [])
        verify.assert_not_called()

    def test_all_stale_or_unverifiable_rejected(self):
        with patch.object(script, "fetch_rss_candidates", return_value=[candidate(OLD_URL)]), patch.object(
            sf, "verify_article", side_effect=sf.SourceRejected("stale_original_date")
        ):
            self.assertEqual(script.fetch_new_items(set()), [])

    def test_fixed_publisher_check_budget(self):
        items = [candidate(f"https://techcrunch.com/article-{i}/") for i in range(30)]
        with patch.object(script, "fetch_rss_candidates", return_value=items), patch.object(
            sf, "verify_article", side_effect=sf.SourceRejected("original_date_missing")
        ) as verify:
            self.assertEqual(script.fetch_new_items(set()), [])
            self.assertEqual(verify.call_count, 16)


class ScheduleTests(unittest.TestCase):
    def test_workflow_schedule_and_spend_cap(self):
        workflow = (Path(script.__file__).parent / ".github/workflows/agentic-ai.yml").read_text()
        self.assertIn("cron: '15 8 * * 1,3,5'", workflow)
        self.assertEqual(workflow.count("cron:"), 1)
        self.assertIn('max_items_per_run: "3"', workflow)
        self.assertIn('args+=(--web-search)', workflow)
        self.assertIn('args+=(--google-jobs)', workflow)
        self.assertIn("secrets.SERPAPI_API_KEY", workflow)
        self.assertNotIn("LINKEDIN_REVIEW_CHAT_ID", workflow)
        self.assertNotIn("telegram_review_channel:", workflow)
        self.assertNotIn("python google_jobs.py", workflow)


class NoSpendOnStaleTests(unittest.IsolatedAsyncioTestCase):
    async def test_verify_sources_preview_needs_no_paid_api_or_telegram(self):
        with patch.object(sys, "argv", ["script.py", "--verify-sources"]), patch.object(
            script, "load_processed_links", return_value=set()
        ) as history, patch.object(script, "fetch_new_items", return_value=[]), patch.object(
            script, "AsyncOpenAI"
        ) as ai, patch.object(script, "telegram_request") as telegram:
            await script.main()
        history.assert_called_once_with(migrate=False)
        ai.assert_not_called()
        telegram.assert_not_called()

    async def test_bare_command_does_not_start_polling(self):
        with patch.object(sys, "argv", ["script.py"]), patch.object(script, "AsyncOpenAI") as ai:
            with self.assertRaises(SystemExit):
                await script.main()
        ai.assert_not_called()

    async def test_old_original_never_reaches_model_or_telegram(self):
        with patch.object(script, "fetch_rss_candidates", return_value=[candidate(OLD_URL)]), patch.object(
            sf, "verify_article", side_effect=sf.SourceRejected("stale_original_date")
        ), patch.object(script, "analyze_with_ai", new_callable=AsyncMock) as ai, patch.object(
            script, "send_to_telegram", new_callable=AsyncMock
        ) as telegram, patch.object(script, "remember") as remember:
            await script.process_feeds("fake", "@public", "@review", None, "", set(), asyncio.Event(), False)
        ai.assert_not_awaited()
        telegram.assert_not_awaited()
        remember.assert_not_called()


if __name__ == "__main__":
    unittest.main()
