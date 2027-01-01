import asyncio
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta, datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import script
import web_discovery as web

TODAY = date(2026, 12, 31)
NEWS = "https://openai.com/index/test-release"
JOB = "https://job-boards.greenhouse.io/example/jobs/123"

def row(url=NEWS, **changes):
    return {
        "title": "AI engineering update", "source_url": url,
        "summary": "An enterprise AI engineering feature was announced.",
        "published_date": "2026-12-30", "deadline": None,
        "availability": "not_applicable", "eligibility": "not_applicable",
        "evidence_note": "The source identifies a dated release.", **changes,
    }

def news_item(web_source=False):
    record = {"title": "AI engineering update", "source": "Example",
              "summary": "A recently announced engineering feature.",
              "link": NEWS, "published": TODAY.isoformat(), "topic": "agentic_ai"}
    if web_source:
        record.update(discovery_method="web_search", verification_note="Review required")
    else:
        record.update(original_date_checked=True, verified_kind="news",
                      original_published_at=script.datetime.now(script.timezone.utc).isoformat())
    return record

def analysis(category="agentic_ai"):
    return {"category": category, "bullets": ["One supported fact.", "Another supported fact."],
            "job_location": "Eligibility unknown" if category == "job" else None,
            "next_step": None}


class ValidationTests(unittest.IsolatedAsyncioTestCase):
    async def test_consulted_url_exact_and_lookalike_rejected(self):
        domains = web.TOPICS["agentic_ai"][1]
        rows = [row("https://openai.com.example.com/index/test"),
                row("https://openai.com/index/unconsulted"), row(), row()]
        accepted = await web.filter_candidates(rows, "agentic_ai", domains, {NEWS}, TODAY)
        self.assertEqual(len(accepted), 1)

    def test_topic_prompts_separated_and_dates_explicit(self):
        news = web.build_prompt("agentic_ai", TODAY)
        jobs = web.build_prompt("job", TODAY)
        self.assertIn("2026-12-29 through 2026-12-31", news)
        self.assertNotIn("Greenhouse", news)
        self.assertIn("2026-12-24 through 2026-12-31", jobs)
        self.assertIn("Greenhouse", jobs)
        self.assertIn("published_date=null", news)
        self.assertIn("unknown publication date", jobs)

    async def test_larger_pool_keeps_late_valid_candidates_and_final_cap(self):
        domains = web.TOPICS["agentic_ai"][1]
        urls = [NEWS + str(i) for i in range(web.MAX_DISCOVERED)]
        rows = [row(url, published_date=None if i < 3 else "2026-12-30")
                for i, url in enumerate(urls)]
        result = await web.filter_candidates(rows, "agentic_ai", domains, set(urls), TODAY)
        self.assertEqual(len(result), web.MAX_RESULTS)
        self.assertEqual(result[0]["link"], urls[3])

    async def test_missing_model_job_date_checked_from_employer(self):
        record = {"id": 123, "title": "AI Engineer", "company_name": "Example",
                  "first_published": "2026-12-27T12:00:00Z",
                  "content": "AI engineering position in Africa.",
                  "location": {"name": "Africa"}}
        with patch.object(web, "get_greenhouse_job", return_value=record):
            result = await web.filter_candidates(
                [row(JOB, published_date=None, availability="reported_open", eligibility="unknown")],
                "job", web.TOPICS["job"][1], {JOB}, TODAY)
        self.assertEqual(result[0]["published"], "2026-12-27")

    async def test_job_api_check_budget(self):
        urls = [JOB + str(i) for i in range(web.MAX_DISCOVERED)]
        rows = [row(url, availability="reported_open") for url in urls]
        record = {"title": "AI Engineer", "company_name": "Example",
                  "first_published": "2026-04-09T06:58:24-04:00",
                  "content": "AI role", "location": {"name": "Africa"}}
        with patch.object(web, "get_greenhouse_job", return_value=record) as lookup:
            result = await web.filter_candidates(
                rows, "job", web.TOPICS["job"][1], set(urls), TODAY)
        self.assertEqual(result, [])
        self.assertEqual(lookup.call_count, web.MAX_JOB_CHECKS)

    def test_only_completed_search_sources_accepted(self):
        domains = web.TOPICS["agentic_ai"][1]
        payload = {"output": [
            {"type": "web_search_call", "status": "completed", "action": {"sources": [{"url": NEWS}]}},
            {"type": "web_search_call", "status": "in_progress", "action": {"sources": [{"url": NEWS+"2"}]}},
            {"type": "message", "action": {"sources": [{"url": NEWS+"3"}]}},
        ]}
        self.assertEqual(web.consulted_urls(payload, domains), {NEWS})

    async def test_undated_future_and_stale_news(self):
        for published in (None, "2026-12-28", "2027-01-01", "yesterday"):
            result = await web.filter_candidates([row(published_date=published)], "agentic_ai",
                        web.TOPICS["agentic_ai"][1], {NEWS}, TODAY)
            self.assertEqual(result, [])

    async def test_expired_or_unavailable_training(self):
        link = "https://deeplearning.ai/course/example"
        for changes in ({"deadline": "2026-12-29", "availability": "reported_open"},
                        {"availability": "unknown"},
                        {"availability": "reported_open", "eligibility": "ineligible"}):
            result = await web.filter_candidates([row(link, **changes)], "training",
                         web.TOPICS["training"][1], {link}, TODAY)
            self.assertEqual(result, [])

    async def test_employer_date_overrides_model_and_tracks_canonical_url(self):
        raw = row(JOB+"?gh_src=abc", availability="reported_open", eligibility="unknown")
        record = {"id": 123, "title": "AI Engineer", "company_name": "Example",
                  "first_published": "2026-04-09T06:58:24-04:00", "content": "A role in Africa.",
                  "location": {"name": "Africa"}}
        with patch.object(web, "get_greenhouse_job", return_value=record):
            result = await web.filter_candidates([raw], "job", web.TOPICS["job"][1], {JOB}, TODAY)
            self.assertEqual(result, [])
        record["first_published"] = "2026-12-27T12:00:00Z"
        with patch.object(web, "get_greenhouse_job", return_value=record):
            result = await web.filter_candidates([raw], "job", web.TOPICS["job"][1], {JOB}, TODAY)
            self.assertEqual(result[0]["published"], "2026-12-27")
            self.assertEqual(result[0]["link"], JOB)
            self.assertIn("require review", result[0]["verification_note"])

    async def test_no_original_employer_date_means_no_job(self):
        record = {"title": "AI Engineer", "company_name": "Example",
                  "content": "A role in Africa.", "location": {"name": "Africa"}}
        with patch.object(web, "get_greenhouse_job", return_value=record):
            candidates = await web.filter_candidates([row(JOB, availability="reported_open")],
                        "job", web.TOPICS["job"][1], {JOB}, TODAY)
        self.assertEqual(candidates, [])

    def test_deadlines_and_seven_day_boundary(self):
        self.assertTrue(web.fresh(TODAY-timedelta(days=7), TODAY, TODAY, "job"))
        self.assertFalse(web.fresh(TODAY-timedelta(days=8), None, TODAY, "job"))
        self.assertFalse(web.fresh(TODAY, TODAY-timedelta(days=1), TODAY, "job"))

    async def test_mocked_responses_contract(self):
        payload = {"output": [{"type": "web_search_call", "status": "completed",
                    "action": {"sources": [{"url": NEWS}]}}]}
        response = SimpleNamespace(status="completed",
            output_text=json.dumps({"candidates": [row()]}),
            model_dump=Mock(return_value=payload), usage=None)
        create = AsyncMock(return_value=response)
        client = Mock()
        client.with_options.return_value.responses.create = create
        result = await web.discover(client, "gpt-6.2-sol", "agentic_ai",
                                    datetime(2026, 12, 31, 12, tzinfo=timezone.utc))
        self.assertEqual(len(result), 1)
        args = create.call_args.kwargs
        self.assertFalse(args["store"])
        self.assertEqual(args["max_tool_calls"], 4)
        self.assertTrue(args["text"]["format"]["strict"])


class RoutingTests(unittest.IsolatedAsyncioTestCase):
    async def no_delay(self, coro, timeout):
        coro.close()

    async def test_verified_web_routes_only_to_public(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
                script, "HISTORY_FILE", Path(directory)/"processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[]), patch.object(
                web, "discover", new=AsyncMock(return_value=[news_item(True)])), patch.object(
                script.verified_candidates, "verify_web", return_value=dict(news_item(), discovery_method="web_search")), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis())), patch.object(
                script, "send_to_telegram", new=AsyncMock()) as send:
            stop = asyncio.Event()
            # Avoid the post-delivery delay without replacing the search timeout.
            async def delivery(*args):
                stop.set()
            send.side_effect = delivery
            await script.process_feeds("token", "@public", "@review", None, "", set(),
                                       stop, False, web_search=True)
            self.assertEqual(send.await_args.args[1], "@public")

    async def test_web_failure_rss_continues(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
                script, "HISTORY_FILE", Path(directory)/"processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[news_item()]), patch.object(
                web, "discover", new=AsyncMock(side_effect=TimeoutError)), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis())), patch.object(
                script, "send_to_telegram", new=AsyncMock()) as send:
            stop = asyncio.Event()
            async def delivery(*args):
                stop.set()
            send.side_effect = delivery
            await script.process_feeds("token", "@public", "@review", None, "", set(),
                                       stop, False, web_search=True)
            self.assertEqual(send.await_args.args[1], "@public")

    async def test_unverified_opportunity_is_withheld_even_with_review_configured(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
                script, "HISTORY_FILE", Path(directory)/"processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[news_item()]), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis("job"))), patch.object(
                script, "send_to_telegram", new=AsyncMock()) as send:
            history = set()
            await script.process_feeds("token", "@public", "@review", None, "", history,
                                       asyncio.Event(), False)
            send.assert_not_awaited()
            self.assertTrue(history)  # URL-only rejection record, not delivered.

    async def test_private_preview_never_writes_history(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
                script, "HISTORY_FILE", Path(directory)/"processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[news_item()]), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis())), patch.object(
                script, "send_to_telegram", new=AsyncMock()) as send:
            history = set()
            await script.process_feeds("token", "@public", "@review", None, "", history,
                        asyncio.Event(), True, preview_to_review=True)
            self.assertEqual(send.await_args.args[1], "@review")
            self.assertFalse(history)
            self.assertFalse(script.HISTORY_FILE.exists())

    def test_explicit_deadline_does_not_confuse_publication_date(self):
        item = news_item()
        self.assertIsNone(script.explicit_deadline(item))
        item["summary"] = "Application deadline: 2027-01-10."
        self.assertEqual(script.explicit_deadline(item), date(2027, 1, 10))

    async def test_expired_rss_opportunity_not_sent(self):
        item = news_item()
        item["summary"] = "Application deadline: 2020-01-01."
        with tempfile.TemporaryDirectory() as directory, patch.object(
                script, "HISTORY_FILE", Path(directory)/"processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[item]), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis("job"))), patch.object(
                script, "send_to_telegram", new=AsyncMock()) as send:
            await script.process_feeds("token", "@public", "@review", None, "", set(),
                                       asyncio.Event(), False)
            send.assert_not_awaited()

    async def test_channel_connectivity_modes_and_same_id_guard(self):
        env = {"telegram_bot_token": "synthetic", "telegram_channel_username": "@public",
               "telegram_review_channel": "-10022"}
        for flag, expected_id in (("--test", -10011), ("--test-review", -10022)):
            def api(token, method, payload=None):
                if method == "getMe":
                    return {"username": "TestBot"}
                if method == "getChat":
                    return {"id": -10011 if payload["chat_id"] == "@public" else -10022,
                            "type": "channel"}
                return {"message_id": 1}
            with patch.dict(os.environ, env, clear=True), patch.object(
                    sys, "argv", ["script.py", flag]), patch.object(
                    script, "telegram_request", side_effect=api) as telegram, patch.object(
                    script, "AsyncOpenAI") as ai:
                await script.main()
                self.assertEqual(telegram.call_args.args[1], "sendMessage")
                self.assertEqual(telegram.call_args.args[2]["chat_id"], expected_id)
                ai.assert_not_called()
        def same_chat(token, method, payload=None):
            if method == "getMe":
                return {"username": "TestBot"}
            if method == "getChat":
                return {"id": -10011, "type": "channel"}
            raise AssertionError("Unexpected delivery")
        with patch.dict(os.environ, env, clear=True), patch.object(
                sys, "argv", ["script.py", "--test-review"]), patch.object(
                script, "telegram_request", side_effect=same_chat):
            with self.assertRaises(RuntimeError):
                await script.main()

    def test_web_label_not_rss_label(self):
        result = script.format_message(news_item(True), analysis(), True)
        self.assertIn("Web search", result)
        self.assertNotIn("RSS date", result)


if __name__ == "__main__":
    unittest.main()
