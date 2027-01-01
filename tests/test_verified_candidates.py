"""Offline integration contract for unified automatic source verification."""
import asyncio
import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch

import script
import source_freshness as sf
import verified_candidates as vc
import web_discovery as web

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
NEWS = "https://openai.com/index/ai-release"
JOB = "https://job-boards.greenhouse.io/company/jobs/123"
TRAINING = "https://academy.openai.com/event/ai-course"


def article(url=NEWS, stamp="2026-12-31T10:00:00Z"):
    return (f'<head><link rel="canonical" href="{url}">'
            f'<meta property="article:published_time" content="{stamp}">'
            '<meta property="og:title" content="New AI engineering release">'
            '<meta property="og:description" content="A new AI tool has been introduced for enterprise engineering teams.">'
            '</head>')


def job(**changes):
    return {
        "id": 123, "title": "AI Engineer", "company_name": "Example Tech",
        "first_published": "2026-12-30T10:00:00Z", "content": "<p>Develop AI systems and deployment infrastructure.</p>",
        "location": {"name": "Lagos, Nigeria"}, "absolute_url": JOB,
        "application_deadline": None, **changes,
    }


def event(**changes):
    data = {"@type": "EducationEvent", "url": TRAINING, "name": "AI Engineering training",
            "description": "Hands-on AI engineering with modern models and software tools.",
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
            "startDate": "2027-01-12T12:00:00Z",
            "offers": {"@type": "Offer", "availability": "https://schema.org/InStock",
                       "eligibleRegion": "Worldwide", "url": TRAINING + "/register",
                       "validThrough": "2027-01-11T12:00:00Z", "price": 0},
            **changes}
    return article(TRAINING) + '<script type="application/ld+json">' + json.dumps(data) + '</script>'


class VerifiedSourceTests(unittest.TestCase):
    def test_web_news_uses_publisher_fields_not_discovery_summary(self):
        item = vc.page_news(article(), NEWS, NOW)
        self.assertEqual(item["title"], "New AI engineering release")
        self.assertEqual(item["published"], "2026-12-31")
        self.assertTrue(item["original_date_checked"])

    def test_stale_news_and_wrapper_cannot_pass(self):
        with self.assertRaisesRegex(sf.SourceRejected, "stale_original_date"):
            vc.page_news(article(stamp="2026-10-01T00:00:00Z"), NEWS, NOW)
        with self.assertRaisesRegex(sf.SourceRejected, "untrusted_publisher"):
            vc.page_news(article(), "https://news.google.com/rss/articles/fake", NOW)

    def test_supported_job_uses_employer_facts(self):
        item = vc.verify_job_record(JOB, job(), NOW, "AI Engineer", "Example Tech")
        self.assertEqual(item["verified_kind"], "job")
        self.assertEqual(item["job_location_checked"], "Lagos, Nigeria")
        self.assertIsNone(item["application_deadline"])

    def test_job_blocks_stale_missing_and_expired(self):
        for record in [job(first_published=None), job(first_published="2026-10-01T00:00:00Z"),
                       job(application_deadline="2026-12-30"), job(closed=True)]:
            with self.subTest(record=record), self.assertRaises(sf.SourceRejected):
                vc.verify_job_record(JOB, record, NOW)

    def test_job_blocks_ambiguous_remote_and_mismatch(self):
        for label in ("Remote", "United States", "Remote, Europe"):
            with self.subTest(label=label), self.assertRaises(sf.SourceRejected):
                vc.verify_job_record(JOB, job(location={"name": label}), NOW)
        with self.assertRaisesRegex(sf.SourceRejected, "job_employer_mismatch"):
            vc.verify_job_record(JOB, job(), NOW, expected_company="Other Company")
        with self.assertRaisesRegex(sf.SourceRejected, "job_id_mismatch"):
            vc.verify_job_record(JOB, job(id=321), NOW)

    def test_job_search_only_selects_direct_employer_links(self):
        rows = [{"title": "AI Engineer", "company_name": "Example Tech",
                 "apply_options": [{"link": "https://indeed.com/job/fake"}, {"link": JOB}]}]
        self.assertEqual(vc.direct_job_candidates(rows)[0]["link"], JOB)
        rows[0]["apply_options"] = [{"link": "https://example.com/job"}]
        self.assertEqual(vc.direct_job_candidates(rows), [])

    def test_supported_training_requires_official_structured_offer(self):
        item = vc.page_training(event(), TRAINING, NOW)
        self.assertEqual(item["verified_kind"], "training")
        self.assertEqual(item["application_deadline"], "2027-01-11")
        self.assertIn("zero", item["training_cost"])

    def test_training_without_registration_status_or_region_is_rejected(self):
        for offer in (None, {}, {"@type": "Offer", "availability": "SoldOut"},
                      {"@type": "Offer", "availability": "InStock", "validThrough": "2026-12-30",
                       "eligibleRegion": "Worldwide", "url": TRAINING + "/register", "price": 0}):
            with self.subTest(offer=offer), self.assertRaises(sf.SourceRejected):
                vc.page_training(event(offers=offer), TRAINING, NOW)

    def test_same_job_title_does_not_hide_distinct_employer_listing(self):
        first = vc.verify_job_record(JOB, job(), NOW)
        other_url = "https://job-boards.greenhouse.io/other/jobs/124"
        second = vc.verify_job_record(other_url, job(id=124, absolute_url=other_url, company_name="Other Tech"), NOW)
        self.assertFalse(script.item_keys(first) & script.item_keys(second))
        self.assertTrue(script.item_keys(first) & script.item_keys(first))

    def test_delivery_rechecks_timestamp_and_deadline(self):
        item = vc.page_news(article(), NEWS, NOW)
        self.assertTrue(script.verified_for_delivery(item, NOW))
        self.assertFalse(script.verified_for_delivery(item, NOW + timedelta(days=4)))
        training = vc.page_training(event(), TRAINING, NOW)
        self.assertTrue(script.verified_for_delivery(training, NOW))
        self.assertFalse(script.verified_for_delivery(training, NOW + timedelta(days=12)))

    def test_no_automatic_grant_claim_without_supported_verifier(self):
        with patch.object(sf, "fetch_article_html") as fetch:
            with self.assertRaisesRegex(sf.SourceRejected, "opportunity_verifier_unavailable"):
                vc.verify_web({"link": NEWS, "topic": "opportunity"}, script.SSL_CONTEXT, NOW)
            fetch.assert_not_called()


class UnifiedCycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_job_public_delivery_is_deterministic_and_no_private_noise(self):
        now = datetime.now(timezone.utc)
        item = vc.verify_job_record(JOB, job(first_published=(now-timedelta(hours=12)).isoformat()), now)
        with tempfile.TemporaryDirectory() as d, patch.object(
                script, "HISTORY_FILE", Path(d)/"history"), patch.object(
                script, "fetch_new_items", return_value=[]), patch.object(
                script, "collect_google_jobs", return_value=[item]) as search, patch.object(
                script, "analyze_with_ai", new_callable=AsyncMock) as model, patch.object(
                script, "send_to_telegram", new_callable=AsyncMock) as send:
            stop = asyncio.Event()
            async def sent(*_):
                stop.set()
            send.side_effect = sent
            await script.process_feeds("fake", "@public", "@linkedin_review", None, "",
                                       set(), stop, False, google_jobs=True)
            search.assert_called_once()
            model.assert_not_awaited()
            self.assertEqual(send.await_args.args[1], "@public")
            self.assertIn("Not specified by source", send.await_args.args[2])
            self.assertNotIn("Editorial review required", send.await_args.args[2])

    async def test_three_discovery_sources_share_history_and_one_public_destination(self):
        now = datetime.now(timezone.utc)
        stamp = (now - timedelta(hours=1)).isoformat()
        news = vc.page_news(article(stamp=stamp), NEWS, now)
        direct = dict(news, discovery_method="rss")
        listing = vc.verify_job_record(JOB, job(first_published=stamp), now)
        analysis = {"category": "agentic_ai", "bullets": ["New engineering feature.", "Provider describes enterprise use."],
                    "job_location": None, "next_step": None}
        with tempfile.TemporaryDirectory() as d, patch.object(
                script, "HISTORY_FILE", Path(d)/"history"), patch.object(
                script, "fetch_new_items", return_value=[direct]), patch.object(
                web, "discover", new=AsyncMock(return_value=[{"link": NEWS}])) as discover, patch.object(
                vc, "verify_web", return_value=news), patch.object(
                script, "collect_google_jobs", return_value=[listing]) as search, patch.object(
                script, "analyze_with_ai", new=AsyncMock(return_value=analysis)) as model, patch.object(
                script, "send_to_telegram", new_callable=AsyncMock) as send:
            stop = asyncio.Event()
            async def delivered(*_):
                if send.await_count >= 2:
                    stop.set()
            send.side_effect = delivered
            history = set()
            await script.process_feeds("fake", "@public", "@linkedin_review", None, "",
                                       history, stop, False, web_search=True, google_jobs=True)
            discover.assert_awaited_once()
            search.assert_called_once()
            model.assert_awaited_once()
            self.assertEqual(send.await_count, 2)
            self.assertTrue(all(call.args[1] == "@public" for call in send.await_args_list))
            self.assertTrue(script.already_seen(news, history))
            self.assertTrue(script.already_seen(listing, history))

    async def test_unverified_search_never_reaches_model_or_any_channel(self):
        with patch.object(script, "fetch_new_items", return_value=[]), patch.object(
                web, "discover", new=AsyncMock(return_value=[{"link": NEWS}])), patch.object(
                vc, "verify_web", side_effect=sf.SourceRejected("original_date_missing")), patch.object(
                script, "analyze_with_ai", new_callable=AsyncMock) as model, patch.object(
                script, "send_to_telegram", new_callable=AsyncMock) as send:
            await script.process_feeds("fake", "@public", "@linkedin_review", None, "",
                                       set(), asyncio.Event(), False, web_search=True)
            model.assert_not_awaited()
            send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
