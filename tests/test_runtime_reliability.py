import asyncio
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from urllib.error import HTTPError, URLError

import script
import google_jobs as jobs

TOKEN = "123456:PRIVATE_TEST_KEY"


def response(payload):
    value = Mock()
    value.__enter__ = Mock(return_value=value)
    value.__exit__ = Mock(return_value=False)
    value.read.return_value = json.dumps(payload).encode()
    return value


def http_error(code, payload=None, headers=None):
    return HTTPError("https://api.telegram.org/redacted", code, "mock", headers or {},
                     io.BytesIO(json.dumps(payload or {}).encode()))


class TelegramTests(unittest.TestCase):
    def test_read_only_retries_connection_reset(self):
        opener = Mock()
        opener.open.side_effect = [
            URLError(ConnectionResetError(104, "reset")),
            response({"ok": True, "result": {"id": 42}}),
        ]
        with patch.object(script, "build_opener", return_value=opener), patch.object(script.time, "sleep") as sleep:
            self.assertEqual(script.telegram_request(TOKEN, "getChat"), {"id": 42})
        self.assertEqual(opener.open.call_count, 2)
        sleep.assert_called_once_with(1)

    def test_short_explicit_retry_after_honored_for_read(self):
        opener = Mock()
        opener.open.side_effect = [
            http_error(429, {"ok": False, "parameters": {"retry_after": 3}}),
            response({"ok": True, "result": {"id": 42}}),
        ]
        with patch.object(script, "build_opener", return_value=opener), patch.object(script.time, "sleep") as sleep:
            script.telegram_request(TOKEN, "getMe")
        sleep.assert_called_once_with(3)

    def test_long_retry_after_not_shortened(self):
        opener = Mock()
        opener.open.side_effect = http_error(429, {"parameters": {"retry_after": 120}})
        with patch.object(script, "build_opener", return_value=opener), patch.object(script.time, "sleep") as sleep:
            with self.assertRaises(RuntimeError):
                script.telegram_request(TOKEN, "getChat")
        self.assertEqual(opener.open.call_count, 1)
        sleep.assert_not_called()

    def test_no_retry_on_401(self):
        opener = Mock()
        opener.open.side_effect = http_error(401)
        with patch.object(script, "build_opener", return_value=opener):
            with self.assertRaises(RuntimeError):
                script.telegram_request(TOKEN, "getMe")
        self.assertEqual(opener.open.call_count, 1)

    def test_ambiguous_send_not_retried_and_secret_redacted(self):
        for error in (URLError(ConnectionResetError(104, TOKEN)), http_error(502),
                      response({"ok": True, "result": {}})):
            opener = Mock()
            opener.open.side_effect = [error]
            with patch.object(script, "build_opener", return_value=opener), patch.object(script.time, "sleep") as sleep:
                with self.assertRaises(script.TelegramDeliveryUncertain) as raised:
                    script.telegram_request(TOKEN, "sendMessage", {"chat_id": -1, "text": "test"})
            self.assertNotIn(TOKEN, str(raised.exception))
            self.assertEqual(opener.open.call_count, 1)
            sleep.assert_not_called()

    def test_send_rate_limit_is_deferred_not_retried(self):
        opener = Mock()
        opener.open.side_effect = [http_error(429, {"parameters": {"retry_after": 1}})]
        with patch.object(script, "build_opener", return_value=opener), patch.object(script.time, "sleep") as sleep:
            with self.assertRaises(script.TelegramRateLimited):
                script.telegram_request(TOKEN, "sendMessage")
        self.assertEqual(opener.open.call_count, 1)
        sleep.assert_not_called()

    def test_send_requires_message_id(self):
        opener = Mock()
        opener.open.return_value = response({"ok": True, "result": {"message_id": 123}})
        with patch.object(script, "build_opener", return_value=opener):
            self.assertEqual(script.telegram_request(TOKEN, "sendMessage"), {"message_id": 123})


class RSSGateTests(unittest.TestCase):
    def test_google_429_blocks_following_requests_in_same_cycle(self):
        gate = script.GoogleNewsGate()
        opener = Mock()
        opener.open.side_effect = http_error(429)
        with patch.object(script, "build_opener", return_value=opener):
            self.assertEqual(gate.read("https://news.google.com/rss/1", 3), (False, []))
            self.assertEqual(gate.read("https://news.google.com/rss/2", 3), (False, []))
        self.assertEqual(opener.open.call_count, 1)
        self.assertTrue(gate.blocked)

    def test_google_gate_paces_requests(self):
        gate = script.GoogleNewsGate()
        with patch.object(script, "read_feed", return_value=(True, [])) as read, patch.object(
                script.time, "monotonic", side_effect=[10.0, 10.0, 10.0, 11.0]), patch.object(
                script.time, "sleep") as sleep:
            gate.read("https://news.google.com/rss/1", 3)
            gate.read("https://news.google.com/rss/2", 3)
        self.assertEqual(read.call_count, 2)
        sleep.assert_called_once_with(1.0)


class HoldTests(unittest.IsolatedAsyncioTestCase):
    async def test_ambiguous_send_holds_fingerprints_and_stops_cycle(self):
        item = {"title": "AI engineering update", "link": "https://example.com/story",
                "source": "Example", "summary": "Recent release.", "published": "2026-12-31",
                "original_date_checked": True, "verified_kind": "news",
                "original_published_at": script.datetime.now(script.timezone.utc).isoformat()}
        analysis = {"category": "agentic_ai", "bullets": ["First", "Second"],
                    "job_location": None, "next_step": None}
        with tempfile.TemporaryDirectory() as folder, patch.object(
                script, "HISTORY_FILE", Path(folder)/"processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[item]), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis)), patch.object(
                script, "send_to_telegram", new=AsyncMock(side_effect=script.TelegramDeliveryUncertain("reset"))) as send:
            history = set()
            with self.assertRaises(script.TelegramDeliveryUncertain):
                await script.process_feeds("fake", "@public", None, None, "", history, asyncio.Event(), False)
            self.assertTrue(script.already_seen(item, history))
            self.assertTrue(script.already_seen(dict(item, link="https://other.example/story"), history))
            self.assertNotIn(item["link"], script.HISTORY_FILE.read_text())
            await script.process_feeds("fake", "@public", None, None, "", history, asyncio.Event(), False)
            self.assertEqual(send.await_count, 1)

    async def test_rate_limit_does_not_hold_definitively_rejected_send(self):
        item = {"title": "AI engineering update", "link": "https://example.com/story",
                "source": "Example", "summary": "Recent release.", "published": "2026-12-31",
                "original_date_checked": True, "verified_kind": "news",
                "original_published_at": script.datetime.now(script.timezone.utc).isoformat()}
        analysis = {"category": "agentic_ai", "bullets": ["First", "Second"],
                    "job_location": None, "next_step": None}
        with tempfile.TemporaryDirectory() as folder, patch.object(
                script, "HISTORY_FILE", Path(folder)/"processed_links.txt"), patch.object(
                script, "fetch_new_items", return_value=[item]), patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis)), patch.object(
                script, "send_to_telegram", new=AsyncMock(side_effect=script.TelegramRateLimited("429"))):
            history = set()
            with self.assertRaises(script.TelegramRateLimited):
                await script.process_feeds("fake", "@public", None, None, "", history, asyncio.Event(), False)
            self.assertFalse(history)


class GoogleHoldTest(unittest.TestCase):
    def test_uncertain_scheduled_job_is_held(self):
        row = {"title": "Data Analyst", "company_name": "Example", "location": "Lagos",
               "via": "Example", "detected_extensions": {"posted_at": "today"},
               "apply_options": [{"link": "https://www.hotnigerianjobs.com/hotjobs/example"}]}
        with tempfile.TemporaryDirectory() as folder, patch.object(
                script, "HISTORY_FILE", Path(folder)/"processed_links.txt"), patch(
                "sys.argv", ["google_jobs.py", "--scheduled", "--send-review"]), patch.dict(
                jobs.os.environ, {"SERPAPI_API_KEY": "test-key"}), patch.object(
                jobs, "private_destination", return_value=("token", -100456)), patch.object(
                jobs, "search_jobs", return_value=[row]), patch.object(
                script, "telegram_request", side_effect=script.TelegramDeliveryUncertain("reset")), patch(
                "builtins.print"), patch("sys.stderr"):
            script.HISTORY_FILE.write_text(script.link_key("existing")+"\n")
            with self.assertRaises(SystemExit):
                jobs.main()
            self.assertIn(script.canonical_key(row["apply_options"][0]["link"]), jobs.read_scheduled_history())


if __name__ == "__main__":
    unittest.main()
