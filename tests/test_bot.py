import asyncio
import json
import tempfile
import time
from email.utils import formatdate
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import script


def sample(title="Nigerian AI startup <launches>", link="https://example.com/story"):
    return {"title": title, "link": link, "source": "Example & News",
            "summary": "AI startup reports a new product.", "published": "2026-12-28",
            "verified_kind": "news", "original_date_checked": True,
            "original_published_at": script.datetime.now(script.timezone.utc).isoformat()}


def result(category="ai_startups", location=None):
    return {"category": category, "bullets": ["A new AI product was announced.",
            "The startup is based in Nigeria."], "job_location": location, "next_step": None}


class BotTests(unittest.TestCase):
    def test_schema_covers_all_categories(self):
        self.assertEqual(len(script.CATEGORY_LABELS), 14)
        self.assertEqual(set(script.ANALYSIS_SCHEMA["properties"]["category"]["enum"]),
                         set(script.CATEGORY_LABELS) | {"reject"})
        prompt = script.PROMPT_FILE.read_text(encoding="utf-8")
        for code in script.CATEGORY_LABELS:
            self.assertIn(code + ":", prompt)

    def test_jobs_only_location(self):
        for category in script.CATEGORY_LABELS:
            analysis = result(category, script.UNKNOWN_LOCATION if category == "job" else None)
            script.validate_analysis(analysis)
            rendered = script.format_message(sample(), analysis)
            self.assertEqual("Africa &amp; Remote Check" in rendered, category == "job")

    def test_html_is_escaped(self):
        rendered = script.format_message(sample(), result())
        self.assertIn("&lt;launches&gt;", rendered)
        self.assertIn("Example &amp; News", rendered)

    def test_publication_date_uses_plain_text_without_calendar_icon(self):
        item = dict(sample(), published="2026-12-31", original_date_checked=True)
        rendered = script.format_message(item, result())
        self.assertIn("Publisher publication date (WAT): 2026-12-31", rendered)
        self.assertNotIn("📅", rendered)
        self.assertNotIn("📆", rendered)

    def test_reject_bad_responses(self):
        for bad in [
            result("ai_startups", "not a job"),
            result("job"),
            {"category": "unknown", "bullets": [], "job_location": None, "next_step": None},
            dict(result(), bullets=["one"]),
            dict(result(), next_step="https://malicious.example"),
            dict(result(), bullets=["x"*351, "two"]),
        ]:
            with self.assertRaises(ValueError):
                script.validate_analysis(bad)
        self.assertIsNone(script.validate_analysis(
            {"category": "reject", "bullets": [], "job_location": None, "next_step": None}
        ))

    def test_url_validation(self):
        for url in ["http://example.com", "javascript:alert(1)", "https://user@example.com",
                    "https://example.com/hi there", "https://example.com:1234"]:
            self.assertFalse(script.valid_link(url))
        self.assertTrue(script.valid_link("https://example.com/story?q=ai"))

    def test_keyword_boundaries(self):
        self.assertFalse(script.matches_keyword("The train is coming", ["ai"]))
        self.assertTrue(script.matches_keyword("AI engineering", ["ai"]))

    def test_history_migration_and_title_dedupe(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "processed_links.txt"
            old = "https://example.com/older"
            path.write_text(old + "\n", encoding="utf-8")
            with patch.object(script, "HISTORY_FILE", path):
                history = script.load_processed_links(migrate=False)
                self.assertEqual(path.read_text(), old + "\n")
                history = script.load_processed_links()
                self.assertIn(script.link_key(old), history)
                self.assertNotIn("https", path.read_text())
                item = sample(title="Nigerian AI startup launches")
                script.remember(item, history, delivered=True)
                self.assertTrue(script.already_seen(
                    sample(title="NIGERIAN AI STARTUP LAUNCHES!", link="https://other.example/report"),
                    history))

    def test_rejected_title_not_globally_suppressed(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(script, "HISTORY_FILE", Path(d) / "processed_links.txt"):
                history = set()
                item = sample()
                script.remember(item, history)
                self.assertTrue(script.already_seen(item, history))
                self.assertFalse(script.already_seen(
                    sample(link="https://other.example/report"), history))

    def test_rss_parser_freshness_and_filter(self):
        def row(title, url, age):
            date = formatdate(time.time() - age * 86400, usegmt=True)
            return f"<item><title>{title}</title><link>{url}</link><pubDate>{date}</pubDate><description>{title}</description></item>"
        rss = ('<rss version="2.0"><channel><title>Test</title>'
               + row("AI training", "https://example.com/new", 1)
               + row("AI stale", "https://example.com/old", 40)
               + row("Train travel", "https://example.com/train", 1)
               + row("AI casino", "https://example.com/casino", 1)
               + row("AI job", "http://example.com/insecure", 1)
               + "</channel></rss>").encode()
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = rss
        opener = Mock()
        opener.open.return_value = response
        with patch.object(script, "build_opener", return_value=opener):
            ok, items = script.read_feed("https://example.com/rss", 14)
        self.assertTrue(ok)
        self.assertEqual([x["title"] for x in items], ["AI training"])

    def test_fair_interleave(self):
        self.assertEqual(script.interleave([[1, 2], [3, 4], [5]]), [1, 3, 5, 2, 4])


class AsyncBotTests(unittest.IsolatedAsyncioTestCase):
    async def test_mocked_openai_schema(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(
                content=json.dumps(result()), refusal=None))],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20, total_tokens=120))
        api = AsyncMock(return_value=response)
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=api)))
        self.assertEqual((await script.analyze_with_ai(sample(), client, "prompt"))["category"],
                         "ai_startups")
        self.assertTrue(api.call_args.kwargs["response_format"]["json_schema"]["strict"])

    async def test_public_news_routing_and_cap(self):
        candidates = [sample(f"Story {n}", f"https://example.com/{n}") for n in range(5)]
        with tempfile.TemporaryDirectory() as d, patch.object(
                script, "HISTORY_FILE", Path(d) / "processed_links.txt"), patch.object(
                script, "MAX_ITEMS_PER_RUN", 2), patch.object(
                script, "fetch_new_items", return_value=candidates), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=result("ai_business"))), patch.object(
                script, "send_to_telegram", new=AsyncMock()) as send, patch.object(
                script.asyncio, "wait_for", side_effect=self.no_delay):
            history = set()
            await script.process_feeds("fake", "@public", "@review", None, "",
                                       history, asyncio.Event(), False)
            self.assertEqual(send.await_count, 2)
            self.assertTrue(all(c.args[1] == "@public" for c in send.await_args_list))
            self.assertTrue(history)

    async def no_delay(self, coroutine, timeout):
        coroutine.close()

    async def test_failed_send_does_not_mark(self):
        with tempfile.TemporaryDirectory() as d, patch.object(
                script, "HISTORY_FILE", Path(d) / "processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[sample()]), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=result())), patch.object(
                script, "send_to_telegram", new=AsyncMock(side_effect=RuntimeError("failed"))):
            history = set()
            with self.assertRaises(RuntimeError):
                await script.process_feeds("fake", "@public", None, None, "", history, asyncio.Event(), False)
            self.assertFalse(history)
            self.assertFalse(script.HISTORY_FILE.exists())


if __name__ == "__main__":
    unittest.main()
