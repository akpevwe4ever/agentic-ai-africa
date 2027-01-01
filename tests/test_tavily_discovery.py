"""Offline Tavily, verification, budget, and routing checks."""
import asyncio
import io
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch
from urllib.error import HTTPError

import script
import tavily_discovery as tavily
import source_freshness as sf
from test_verified_candidates import article, job, NEWS, JOB, NOW


class TavilyTests(unittest.TestCase):
    def test_basic_request_filters_and_limits(self):
        for topic in ("agentic_ai", "africa_ai", "job", "training"):
            payload = tavily.payload_for(topic, NOW)
            self.assertEqual(payload["search_depth"], "basic")
            self.assertFalse(payload["auto_parameters"])
            self.assertFalse(payload["include_answer"])
            self.assertFalse(payload["include_raw_content"])
            self.assertEqual(payload["max_results"], 8)
            self.assertEqual(payload["start_date"], "2026-12-25" if topic == "job" else "2026-12-29")
            self.assertTrue(payload["include_domains"])

    def test_one_request_and_no_search_metadata_used_as_evidence(self):
        data = {"results": [{"url": NEWS, "title": "Made up", "content": "Untrusted",
                            "published_date": "2027-01-01", "answer": "fake"}],
                "usage": {"credits": 1}}
        with patch.object(tavily, "build_opener") as build:
            opener = build.return_value
            opener.open.return_value.__enter__.return_value.read.return_value = json.dumps(data).encode()
            items = tavily.discover("test-key-not-real", "agentic_ai", NOW)
            opener.open.assert_called_once()
            req = opener.open.call_args.args[0]
            self.assertEqual(req.full_url, tavily.ENDPOINT)
            self.assertEqual(req.method, "POST")
            self.assertEqual(req.get_header("Authorization"), "Bearer test-key-not-real")
            self.assertEqual(items, [{"link": NEWS, "source": "openai.com", "topic": "agentic_ai",
                                      "discovery_method": "tavily"}])

    def test_missing_key_avoids_http(self):
        with patch.object(tavily, "build_opener") as build, self.assertRaises(tavily.TavilyUnavailable):
            tavily.discover("", "agentic_ai", NOW)
        build.assert_not_called()

    def test_no_retry_and_sanitized_error(self):
        with patch.object(tavily, "build_opener") as build:
            opener = build.return_value
            opener.open.side_effect = HTTPError(tavily.ENDPOINT, 429, "fake-secret", {}, io.BytesIO(b"fake-secret"))
            with self.assertRaisesRegex(tavily.TavilyUnavailable, "^Tavily HTTP 429$"):
                tavily.discover("fake-secret", "agentic_ai", NOW)
            opener.open.assert_called_once()

    def test_redirect_wrapper_lookalike_and_duplicates_are_discarded(self):
        data = {"results": [
            {"url": "https://openai.com.attacker.test/index/fake"},
            {"url": "https://news.google.com/rss/articles/example"},
            {"url": "http://openai.com/index/insecure"},
            {"url": NEWS+"?utm_source=bad"}, {"url": NEWS},
            {"url": "https://openai.com"}, {"url": "https://foo.openai.com/index/unknown"},
        ]}
        items = tavily.candidates_from_results(data, "agentic_ai", ("openai.com",))
        self.assertEqual([i["link"] for i in items], [NEWS])

    def test_candidate_budget(self):
        items = tavily.candidates_from_results(
            {"results": [{"url": f"https://openai.com/index/test-{i}"} for i in range(30)]},
            "agentic_ai", ("openai.com",))
        self.assertEqual(len(items), tavily.MAX_CANDIDATES)

    def test_only_direct_employer_listing_for_job_topic(self):
        items = tavily.candidates_from_results({"results": [
            {"url": "https://job-boards.greenhouse.io/company"},
            {"url": "https://example.com/jobs/123"}, {"url": JOB+"?gh_src=tracking"},
        ]}, "job", tuple(tavily.web.HOSTS))
        self.assertEqual([i["link"] for i in items], [JOB])

    def test_workflow_selects_one_provider_and_uses_secret(self):
        workflow = (Path(script.__file__).parent / ".github/workflows/agentic-ai.yml").read_text()
        self.assertIn("TAVILY_API_KEY: ${{ secrets.TAVILY_API_KEY }}", workflow)
        self.assertIn("WEB_SEARCH_PROVIDER: ${{ vars.WEB_SEARCH_PROVIDER }}", workflow)
        self.assertIn('args+=(--web-provider "${WEB_SEARCH_PROVIDER:-openai}")', workflow)


class TavilyCycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_tavily_uses_real_publisher_not_search_index(self):
        now = datetime.now(timezone.utc)
        candidate = {"link": NEWS, "topic": "agentic_ai", "discovery_method": "tavily"}
        with patch.object(tavily, "discover", return_value=[candidate]) as search, patch.object(
                script.web_discovery, "discover", new_callable=AsyncMock) as openai, patch.object(
                sf, "fetch_article_html", return_value=article(stamp=(now-timedelta(hours=3)).isoformat())):
            items = await script.collect_verified_web(None, "agentic_ai", "tavily", set(), now)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["discovery_method"], "tavily")
        self.assertEqual(items[0]["title"], "New AI engineering release")
        search.assert_called_once()
        openai.assert_not_awaited()

    async def test_stale_tavily_hit_blocked(self):
        candidate = {"link": NEWS, "topic": "agentic_ai", "discovery_method": "tavily"}
        with patch.object(tavily, "discover", return_value=[candidate]), patch.object(
                sf, "fetch_article_html", return_value=article(stamp="2026-10-01T00:00:00Z")):
            self.assertEqual(await script.collect_verified_web(None, "agentic_ai", "tavily", set(), NOW), [])

    async def test_error_never_switches_to_openai_web(self):
        with patch.object(tavily, "discover", side_effect=tavily.TavilyUnavailable("Tavily HTTP 429")), patch.object(
                script.web_discovery, "discover", new_callable=AsyncMock) as openai, patch.object(
                script, "fetch_new_items", return_value=[]), patch.object(
                script, "send_to_telegram", new_callable=AsyncMock) as send:
            await script.process_feeds("fake", "@public", "@editorial", None, "", set(),
                                       asyncio.Event(), False, web_search=True, web_provider="tavily")
            openai.assert_not_awaited()
            send.assert_not_awaited()

    async def test_tavily_job_enters_same_public_cycle(self):
        now = datetime.now(timezone.utc)
        candidate = {"link": JOB, "source": "job-boards.greenhouse.io", "topic": "job",
                     "discovery_method": "tavily"}
        record = job(first_published=(now-timedelta(hours=1)).isoformat())
        with patch.object(tavily, "discover", return_value=[candidate]), patch.object(
                script.web_discovery, "get_greenhouse_job", return_value=record), patch.object(
                script, "fetch_new_items", return_value=[]), patch.object(
                script, "analyze_with_ai", new_callable=AsyncMock) as model, patch.object(
                script, "remember") as remember, patch.object(
                script, "send_to_telegram", new_callable=AsyncMock) as send:
            stop = asyncio.Event()
            async def delivered(*args):
                stop.set()
            send.side_effect = delivered
            await script.process_feeds("fake", "@public", "@editorial", None, "", set(), stop,
                                       False, web_search=True, web_topic="job", web_provider="tavily")
            send.assert_awaited_once()
            self.assertEqual(send.await_args.args[1], "@public")
            self.assertIn("Web search (Tavily)", send.await_args.args[2])
            self.assertNotIn("Editorial review required", send.await_args.args[2])
            model.assert_not_awaited()
            remember.assert_called_once()

    async def test_tavily_only_check_has_no_openai_telegram_or_history_write(self):
        with patch("sys.argv", ["script.py", "--verify-tavily", "--web-topic", "agentic_ai"]), patch.object(
                script, "collect_verified_web", new=AsyncMock(return_value=[])) as collect, patch.object(
                script, "load_processed_links", return_value=set()) as history, patch.object(
                script, "AsyncOpenAI") as model, patch.object(
                script, "telegram_request") as telegram, patch.object(script, "remember") as remember:
            await script.main()
            collect.assert_awaited_once()
            self.assertEqual(collect.await_args.args[2], "tavily")
            history.assert_called_once_with(migrate=False)
            model.assert_not_called()
            telegram.assert_not_called()
            remember.assert_not_called()


if __name__ == "__main__":
    unittest.main()
