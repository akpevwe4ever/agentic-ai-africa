import json
import unittest
import tempfile
from pathlib import Path
from datetime import date, datetime, timezone
from unittest.mock import Mock, patch

import google_jobs as jobs

TODAY = date(2026, 12, 31)
LINK = "https://www.hotnigerianjobs.com/hotjobs/example"
GH = "https://job-boards.greenhouse.io/example/jobs/123"


def row(link=LINK, age="7 hours ago", **changes):
    return {
        "title": "Data Analyst", "company_name": "Example",
        "location": "Lagos", "via": "Example directory",
        "detected_extensions": {"posted_at": age},
        "apply_options": [{"link": link}], **changes,
    }


class AgeTests(unittest.TestCase):
    def test_age_labels(self):
        for label, expected in (("today", 0), ("7 hours ago", 7),
                                ("2 days ago", 48), ("7 days ago", 168),
                                ("yesterday", 24), ("an hour ago", 1)):
            self.assertEqual(jobs.age_hours(label), expected)
        for label in (None, "Unknown", "1 month ago", "1 week ago",
                      "2026-12-31", "-1 days ago", "updated today"):
            self.assertIsNone(jobs.age_hours(label))

    def test_stale_and_unknown_discarded(self):
        result, counts = jobs.filter_jobs([row(age="20 days ago"), row(age=None),
                                          row(age="8 days ago"), row()], TODAY)
        self.assertEqual(len(result), 1)
        self.assertEqual(counts, {"stale_reported_age": 2, "posting_age_unknown": 1})
        self.assertIsNone(result[0]["original_date"])
        self.assertIn("Original publication: Not verified", jobs.format_candidate(result[0]))
        self.assertIn("Remote: Not confirmed", jobs.format_candidate(result[0]))

    def test_links_restricted_and_tracking_removed(self):
        self.assertEqual(jobs.source_links(row(LINK + "?utm_source=google")), [LINK])
        for link in ("http://www.hotnigerianjobs.com/hotjobs/example",
                     "https://hotnigerianjobs.com.evil.test/hotjobs/example",
                     "https://user:pass@hotnigerianjobs.com/example",
                     "https://127.0.0.1/example"):
            self.assertEqual(jobs.source_links(row(link)), [])

    def test_duplicate_role_and_url(self):
        result, counts = jobs.filter_jobs([row(), row(LINK+"?utm_source=google"),
                                          row(LINK+"2")], TODAY)
        self.assertEqual(len(result), 1)
        self.assertEqual(counts["duplicate"], 2)

    def test_limit_and_age_ranking(self):
        records = [row(LINK+str(i), age=f"{i+1} days ago", title=f"Analyst {i}")
                   for i in range(5)]
        result, _ = jobs.filter_jobs(list(reversed(records)), TODAY)
        self.assertEqual([x["title"] for x in result], ["Analyst 0", "Analyst 1", "Analyst 2"])

    def test_prefers_direct_link_and_uses_employer_dates(self):
        record = {"title": "Data Engineer", "company_name": "Employer",
                  "first_published": "2026-12-30T12:00:00Z",
                  "application_deadline": "2027-01-05",
                  "location": {"name": "Nigeria"}}
        with patch.object(jobs.web, "get_greenhouse_job", return_value=record):
            result, _ = jobs.filter_jobs([row(title="Data Engineer", company_name="Employer",
                                             apply_options=[{"link": LINK}, {"link": GH}])], TODAY)
        self.assertEqual(result[0]["link"], GH)
        self.assertEqual(result[0]["original_date"], "2026-12-30")
        self.assertEqual(result[0]["deadline"], "2027-01-05")

    def test_intermediary_not_reported_as_employer(self):
        result, counts = jobs.filter_jobs([row(company_name="WhatJobs Direct")], TODAY)
        self.assertEqual(result, [])
        self.assertEqual(counts["unidentified_employer"], 1)

    def test_insurance_role_warehouse_slug_conflict(self):
        url = "https://en-ng.whatjobs.com/jobs/warehouse-data-analyst/remote?id=8150859"
        result, counts = jobs.filter_jobs([row(url, title="Insurance Data Analyst")], TODAY)
        self.assertEqual(result, [])
        self.assertEqual(counts["title_link_conflict"], 1)

    def test_matching_slug_is_not_verification(self):
        url = "https://en-ng.whatjobs.com/jobs/insurance-data-analyst?id=1234"
        result, _ = jobs.filter_jobs([row(url, title="Insurance Data Analyst")], TODAY)
        self.assertEqual(result[0]["link_screening"], "title_words_match")
        self.assertIsNone(result[0]["original_date"])

    def test_direct_title_or_company_mismatch(self):
        for title, company in [("Warehouse Analyst", "Example"), ("Data Analyst", "Another Employer")]:
            with patch.object(jobs.web, "get_greenhouse_job", return_value={
                "title": title, "company_name": company, "first_published": "2026-12-30T12:00:00Z"
            }):
                result, counts = jobs.filter_jobs([row(GH)], TODAY)
            self.assertEqual(result, [])
            self.assertEqual(counts["employer_identity_mismatch"], 1)

    def test_shared_url_dedup_and_job_specific_identity(self):
        history = jobs.script.url_keys({"link": LINK})
        result, counts = jobs.filter_jobs([row(LINK+"?utm_medium=email")], TODAY, processed=history)
        self.assertEqual(result, [])
        self.assertEqual(counts["duplicate"], 1)
        first, _ = jobs.filter_jobs([row()], TODAY)
        history = jobs.candidate_keys(first[0])
        second, counts = jobs.filter_jobs([row(LINK+"2", company_name="Different employer")],
                                          TODAY, processed=history)
        self.assertEqual(len(second), 1)
        repeated, _ = jobs.filter_jobs([row(LINK+"3")], TODAY, processed=history)
        self.assertEqual(repeated, [])
        self.assertIn(jobs.script.canonical_key(LINK), history)

    def test_direct_stale_expired_missing_rejected(self):
        for date_value, deadline in [("2026-11-30T12:00:00Z", None),
                                     (None, None),
                                     ("2026-12-30T12:00:00Z", "2026-12-30")]:
            with patch.object(jobs.web, "get_greenhouse_job", return_value={
                "title": "Data Analyst", "first_published": date_value,
                "application_deadline": deadline,
            }):
                result, counts = jobs.filter_jobs([row(GH)], TODAY)
            self.assertEqual(result, [])
            self.assertEqual(counts["employer_date_missing_stale_or_expired"], 1)

    def test_direct_failure_is_not_falsely_verified(self):
        with patch.object(jobs.web, "get_greenhouse_job", side_effect=TimeoutError):
            result, counts = jobs.filter_jobs([row(GH)], TODAY)
        self.assertEqual(result, [])
        self.assertEqual(counts["employer_verification_failed"], 1)

    def test_direct_checks_bounded(self):
        records = [row(GH+str(i), title=f"Analyst {i}") for i in range(6)]
        with patch.object(jobs.web, "get_greenhouse_job", side_effect=TimeoutError) as lookup:
            result, counts = jobs.filter_jobs(records, TODAY)
        self.assertEqual(result, [])
        self.assertEqual(lookup.call_count, jobs.MAX_EMPLOYER_CHECKS)
        self.assertEqual(counts["employer_check_budget"], 3)


class SearchTests(unittest.TestCase):
    def fake_opener(self, payload):
        opener = Mock()
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = json.dumps(payload).encode()
        opener.open.return_value = response
        return opener

    def test_no_results_distinguished_from_api_error(self):
        with patch.object(jobs, "build_opener", return_value=self.fake_opener({
                "error": "Google Jobs hasn't returned any results for this query."})):
            self.assertEqual(jobs.search_jobs("hidden-key", "remote"), [])
        with patch.object(jobs, "build_opener", return_value=self.fake_opener({
                "error": "Invalid API key hidden-key"})):
            with self.assertRaises(jobs.SearchError) as error:
                jobs.search_jobs("hidden-key", "remote")
            self.assertNotIn("hidden-key", str(error.exception))

    def test_single_request(self):
        opener = self.fake_opener({"jobs_results": [row()]})
        with patch.object(jobs, "build_opener", return_value=opener):
            self.assertEqual(len(jobs.search_jobs("hidden-key", "data")), 1)
        self.assertEqual(opener.open.call_count, 1)


class RoutingTests(unittest.TestCase):
    def test_same_resolved_channel_rejected(self):
        with patch.dict(jobs.os.environ, {
            "telegram_bot_token": "test",
            "telegram_channel_username": "@public",
            "telegram_review_channel": "-100123",
        }), patch.object(jobs.script, "telegram_request", side_effect=[
            {"id": -100123, "type": "channel"},
            {"id": -100123, "type": "channel"},
        ]):
            with self.assertRaises(ValueError):
                jobs.private_destination()

    def test_public_review_username_rejected(self):
        with patch.dict(jobs.os.environ, {
            "telegram_bot_token": "test",
            "telegram_channel_username": "@public",
            "telegram_review_channel": "-100456",
        }), patch.object(jobs.script, "telegram_request", side_effect=[
            {"id": -100123, "type": "channel"},
            {"id": -100456, "type": "channel", "username": "notprivate"},
        ]):
            with self.assertRaises(ValueError):
                jobs.private_destination()

    def test_preview_makes_no_telegram_call(self):
        with patch("sys.argv", ["google_jobs.py", "--query", "data"]), patch.dict(
                jobs.os.environ, {"SERPAPI_API_KEY": "test-key"}), patch.object(
                jobs, "search_jobs", return_value=[row()]), patch.object(
                jobs.script, "telegram_request") as send, patch("builtins.print"):
            jobs.main()
        send.assert_not_called()

    def test_private_delivery_can_only_send_to_validated_id(self):
        with patch("sys.argv", ["google_jobs.py", "--send-review"]), patch.dict(
                jobs.os.environ, {"SERPAPI_API_KEY": "test-key"}), patch.object(
                jobs, "search_jobs", return_value=[row()]), patch.object(
                jobs, "private_destination", return_value=("test-token", -100456)), patch.object(
                jobs.script, "telegram_request") as send, patch("builtins.print"):
            jobs.main()
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.args[2]["chat_id"], -100456)
        self.assertEqual(send.call_args.args[1], "sendMessage")
        self.assertIn("NOT VERIFIED FOR PUBLICATION", send.call_args.args[2]["text"])


class ScheduleTests(unittest.TestCase):
    def test_six_rotating_utc_slots(self):
        slots = [jobs.scheduled_slot(datetime(2026, 12, 31, h, tzinfo=timezone.utc)) for h in range(24)]
        self.assertEqual(len(set(x[1] for x in slots)), 6)
        self.assertEqual(len(set(x[0] for x in slots)), 6)
        self.assertEqual(slots[0], slots[3])
        self.assertNotEqual(slots[0][1], jobs.scheduled_slot(datetime(2027, 1, 1, 0, tzinfo=timezone.utc))[1])

    def test_missing_or_invalid_history_prevents_search(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
                jobs.script, "HISTORY_FILE", Path(folder)/"processed_links.txt"), patch(
                "sys.argv", ["google_jobs.py", "--scheduled", "--send-review"]), patch.object(
                jobs, "search_jobs") as search, patch("sys.stderr"):
            with self.assertRaises(SystemExit):
                jobs.main()
            jobs.script.HISTORY_FILE.write_text("not-a-hash\n")
            with self.assertRaises(SystemExit):
                jobs.main()
            search.assert_not_called()

    def test_reservation_before_api_and_no_repeat_in_same_slot(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
                jobs.script, "HISTORY_FILE", Path(folder)/"processed_links.txt"), patch(
                "sys.argv", ["google_jobs.py", "--scheduled", "--send-review"]), patch.dict(
                jobs.os.environ, {"SERPAPI_API_KEY": "key"}), patch.object(
                jobs, "private_destination", return_value=("token", -100456)), patch.object(
                jobs, "search_jobs", side_effect=jobs.SearchError("mock failure")) as search, patch(
                "builtins.print"), patch("sys.stderr"):
            seed = jobs.script.link_key("existing")
            jobs.script.HISTORY_FILE.write_text(seed + "\n")
            with self.assertRaises(SystemExit):
                jobs.main()
            jobs.main()
            search.assert_called_once()
            self.assertEqual(len(jobs.read_scheduled_history()), 2)

    def test_scheduled_dedup_and_redacted_logs(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
                jobs.script, "HISTORY_FILE", Path(folder)/"processed_links.txt"), patch(
                "sys.argv", ["google_jobs.py", "--scheduled", "--send-review"]), patch.dict(
                jobs.os.environ, {"SERPAPI_API_KEY": "key"}), patch.object(
                jobs, "private_destination", return_value=("token", -100456)), patch.object(
                jobs, "search_jobs", return_value=[row()]), patch.object(
                jobs.script, "telegram_request") as send, patch("builtins.print") as printed:
            seed = jobs.script.link_key("existing")
            jobs.script.HISTORY_FILE.write_text(seed + "\n")
            jobs.main()
            self.assertEqual(send.call_args.args[2]["chat_id"], -100456)
            ids = jobs.read_scheduled_history()
            self.assertIn(jobs.script.canonical_key(LINK), ids)
            self.assertIn(seed, ids)
            self.assertNotIn(LINK, str(printed.call_args_list))
            self.assertNotIn("Reported employer", str(printed.call_args_list))
            self.assertNotIn(LINK, jobs.script.HISTORY_FILE.read_text())

    def test_delivery_failure_does_not_record_job(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
                jobs.script, "HISTORY_FILE", Path(folder)/"processed_links.txt"), patch(
                "sys.argv", ["google_jobs.py", "--scheduled", "--send-review"]), patch.dict(
                jobs.os.environ, {"SERPAPI_API_KEY": "key"}), patch.object(
                jobs, "private_destination", return_value=("token", -100456)), patch.object(
                jobs, "search_jobs", return_value=[row()]), patch.object(
                jobs.script, "telegram_request", side_effect=RuntimeError), patch("builtins.print"), patch("sys.stderr"):
            jobs.script.HISTORY_FILE.write_text(jobs.script.link_key("existing")+"\n")
            with self.assertRaises(SystemExit):
                jobs.main()
            self.assertNotIn(jobs.script.canonical_key(LINK), jobs.read_scheduled_history())
            self.assertEqual(len(jobs.read_scheduled_history()), 2)

    def test_scheduled_requires_review_and_automatic_rotation(self):
        for args in (["--scheduled"], ["--scheduled", "--send-review", "--query", "data"]):
            with patch("sys.argv", ["google_jobs.py", *args]), patch.object(
                    jobs, "search_jobs") as search, patch("sys.stderr"):
                with self.assertRaises(SystemExit):
                    jobs.main()
                search.assert_not_called()


if __name__ == "__main__":
    unittest.main()
