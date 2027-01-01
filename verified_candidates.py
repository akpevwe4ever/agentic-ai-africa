"""Independent source gates for automatic intelligence publication.

Search results only discover URLs. No model-created date, application status,
cost, location or eligibility is accepted as verified source evidence.
"""
import re
import html
from datetime import datetime, date, timezone, timedelta
from urllib.parse import urlsplit, urljoin
from zoneinfo import ZoneInfo

import source_freshness as sf
import web_discovery as web

LAGOS = ZoneInfo("Africa/Lagos")
TRAINING_HOSTS = frozenset({
    "academy.openai.com", "academy.langchain.com", "deeplearning.ai",
    "learn.microsoft.com", "skillsbuild.org", "nitda.gov.ng",
    "developers.google.com", "developer.nvidia.com", "dli.nvidia.com",
    "huggingface.co", "aws.amazon.com",
})
AFRICAN_LOCATIONS = {
    "africa", "nigeria", "lagos", "abuja", "port harcourt", "ibadan",
    "ghana", "kenya", "south africa", "uganda", "rwanda", "tanzania",
    "egypt", "morocco", "senegal", "ethiopia", "zambia", "botswana",
    "tunisia", "cameroon", "cote d ivoire", "ivory coast", "namibia",
    "zimbabwe", "mozambique", "algeria", "mauritius", "malawi",
    "sierra leone", "gambia", "liberia", "benin", "togo",
}
ONLINE_REGIONS = {"africa", "nigeria", "worldwide", "global"}
RELEVANT_ROLE = re.compile(
    r"\b(?:AI|ML|LLM|machine learning|data (?:analyst|engineer|scientist|science|analytics)|"
    r"analytics engineer|business intelligence|agentic|AI automation|forward deployed)\b", re.I
)
AI_TRAINING = re.compile(r"\b(?:AI|LLM|machine learning|artificial intelligence|agentic|generative AI|data science)\b", re.I)


def tidy(value, limit=250):
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def identity(value):
    return " ".join(re.findall(r"[a-z0-9]+", tidy(value, 400).casefold()))


def company_identity(value):
    parts = identity(value).split()
    while parts and parts[-1] in {"ltd", "limited", "inc", "llc", "plc", "corp", "corporation"}:
        parts.pop()
    return " ".join(parts)


def african_location(value):
    """Conservative location scope; not a promise of work authorisation."""
    location = tidy(value, 180)
    label = identity(location)
    if label in AFRICAN_LOCATIONS:
        return location
    if label in {"remote africa", "africa remote", "remote within africa", "remote nigeria",
                 "nigeria remote", "remote worldwide", "worldwide remote",
                 "remote globally", "global remote", "remote anywhere in the world"}:
        return location
    # An explicitly named country after a city is a location, not inferred eligibility.
    pieces = [identity(part) for part in location.split(",")]
    if len(pieces) == 2 and pieces[0] and pieces[1] in AFRICAN_LOCATIONS and pieces[1] != "africa":
        return location
    raise sf.SourceRejected("job_location_not_explicit")


def iso_date_or_time(value):
    if not value:
        return None
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    return sf.parse_publication(value).astimezone(LAGOS).date()


def verify_job_record(url, data, now=None, expected_title="", expected_company="",
                      discovery="web_search"):
    """Accept only an exact public employer record with a recent original date."""
    now = now or datetime.now(timezone.utc)
    board, job_id = web.job_identity(url)
    canonical = f"https://job-boards.greenhouse.io/{board}/jobs/{job_id}"
    if str(data.get("id")) != job_id:
        raise sf.SourceRejected("job_id_mismatch")
    title, company = tidy(data.get("title")), tidy(data.get("company_name"), 160)
    if not title or not company or not RELEVANT_ROLE.search(title):
        raise sf.SourceRejected("job_title_or_employer_unverified")
    if expected_title and identity(expected_title) != identity(title):
        raise sf.SourceRejected("job_title_mismatch")
    if expected_company and company_identity(expected_company) != company_identity(company):
        raise sf.SourceRejected("job_employer_mismatch")
    if data.get("absolute_url") and web.job_identity(data["absolute_url"]) != (board, job_id):
        raise sf.SourceRejected("job_application_url_mismatch")
    value = data.get("first_published")
    if not isinstance(value, str) or "T" not in value:
        raise sf.SourceRejected("job_original_date_missing")
    stamp = sf.parse_publication(value)
    if not timedelta(0) <= now - stamp <= timedelta(days=7):
        raise sf.SourceRejected("job_original_date_stale_or_future")
    raw_deadline = data.get("application_deadline")
    deadline = iso_date_or_time(raw_deadline)
    if deadline and (deadline < now.astimezone(LAGOS).date()
                     or ("T" in raw_deadline and sf.parse_publication(raw_deadline) <= now)):
        raise sf.SourceRejected("job_deadline_passed")
    if data.get("active") is False or data.get("closed") is True:
        raise sf.SourceRejected("job_closed")
    location = data.get("location")
    location = african_location(location.get("name") if isinstance(location, dict) else "")
    parser = web.TextParser()
    parser.feed(html.unescape(data.get("content") or ""))
    parser.close()
    description = tidy(" ".join(parser.parts), 900)
    if not description:
        raise sf.SourceRejected("job_description_missing")
    return {
        "title": title, "source": company, "summary": description, "link": canonical,
        "published": stamp.astimezone(LAGOS).date().isoformat(),
        "original_published_at": stamp.isoformat(), "original_date_checked": True,
        "verified_kind": "job", "discovery_method": discovery, "topic": "job",
        "job_location_checked": location,
        "application_deadline": deadline.isoformat() if deadline else None,
        "application_deadline_at": raw_deadline if isinstance(raw_deadline, str) and "T" in raw_deadline else None,
        "verification_note": "Official employer listing retrieved; original posting date and stated location checked. Work authorisation and continued availability depend on the employer.",
    }


def verify_job(candidate, now=None):
    url = candidate["link"]
    data = web.get_greenhouse_job(url)
    if candidate.get("source") in web.HOSTS:
        expected_company = ""
    else:
        expected_company = candidate.get("company") or candidate.get("source") or ""
    return verify_job_record(url, data, now, candidate.get("title", ""), expected_company,
                             discovery=candidate.get("discovery_method", "web_search"))


def metadata(html_text, url):
    parser = sf.ArticleMetadata()
    parser.feed(html_text)
    parser.close()
    if any(not sf.same_article(ref, url) for ref in parser.canonical_urls):
        raise sf.SourceRejected("conflicting_canonical_url")
    return parser


def page_news(html_text, url, now=None):
    stamp = sf.page_date(html_text, url, now)
    parser = metadata(html_text, url)
    titles = list(parser.headlines)
    summaries = list(parser.descriptions)
    for doc in parser.documents:
        for node in sf.article_nodes(doc):
            if sf.belongs_to_page(node, url):
                titles.insert(0, node.get("headline"))
                summaries.insert(0, node.get("description"))
    title = next((tidy(v) for v in titles if tidy(v)), "")
    summary = next((tidy(v, 1000) for v in summaries if len(tidy(v, 1000)) >= 30), "")
    if not title or not summary:
        raise sf.SourceRejected("publisher_evidence_missing")
    return {
        "title": title, "source": sf.publisher_host(url), "summary": summary, "link": url,
        "published": stamp.astimezone(LAGOS).date().isoformat(),
        "original_published_at": stamp.isoformat(), "original_date_checked": True,
        "verified_kind": "news", "discovery_method": "web_search",
        "verification_note": "Original publisher date and article metadata checked.",
    }


def graph_nodes(document):
    """Only top-level JSON-LD entities and their immediate graph members."""
    if isinstance(document, list):
        for entry in document:
            if isinstance(entry, dict):
                yield from graph_nodes(entry)
    elif isinstance(document, dict):
        yield document
        graph = document.get("@graph")
        if isinstance(graph, list):
            yield from (entry for entry in graph if isinstance(entry, dict))


def schema_enum(value):
    return value.rstrip("/").rsplit("/", 1)[-1] if isinstance(value, str) else ""


def page_training(html_text, url, now=None):
    """Very narrow official-provider event support, not arbitrary course pages."""
    now = now or datetime.now(timezone.utc)
    if sf.publisher_host(url) not in TRAINING_HOSTS:
        raise sf.SourceRejected("training_provider_not_allowlisted")
    stamp = sf.page_date(html_text, url, now)
    parser = metadata(html_text, url)
    matches = []
    for doc in parser.documents:
        for event in graph_nodes(doc):
            types = event.get("@type")
            types = types if isinstance(types, list) else [types]
            if not any(schema_enum(t) in {"EducationEvent", "Event"} for t in types):
                continue
            # Event must be explicitly associated with the fetched page.
            if not sf.same_article(event.get("url"), url):
                continue
            matches.append(event)
    if len(matches) != 1:
        raise sf.SourceRejected("training_event_unverified")
    event = matches[0]
    title, description = tidy(event.get("name")), tidy(event.get("description"), 1000)
    if not title or not description or not AI_TRAINING.search(title + " " + description):
        raise sf.SourceRejected("training_relevance_unverified")
    if schema_enum(event.get("eventStatus")) != "EventScheduled":
        raise sf.SourceRejected("training_status_unverified")
    if schema_enum(event.get("eventAttendanceMode")) != "OnlineEventAttendanceMode":
        raise sf.SourceRejected("training_online_access_unverified")
    start = sf.parse_publication(event.get("startDate"))
    if start <= now:
        raise sf.SourceRejected("training_started_or_expired")
    offer = event.get("offers")
    if not isinstance(offer, dict) or schema_enum(offer.get("@type")) != "Offer":
        raise sf.SourceRejected("training_offer_unverified")
    if schema_enum(offer.get("availability")) != "InStock":
        raise sf.SourceRejected("training_registration_unverified")
    until = sf.parse_publication(offer.get("validThrough"))
    if not now < until <= start:
        raise sf.SourceRejected("training_deadline_unverified_or_expired")
    region = offer.get("eligibleRegion")
    if isinstance(region, dict):
        region = region.get("name")
    if identity(region) not in ONLINE_REGIONS:
        raise sf.SourceRejected("training_eligibility_unverified")
    if not isinstance(offer.get("url"), str) or not offer["url"].strip():
        raise sf.SourceRejected("training_registration_link_unverified")
    registration = urljoin(url, offer["url"])
    if not registration or sf.publisher_host(registration) != sf.publisher_host(url):
        raise sf.SourceRejected("training_registration_link_unverified")
    price = str(offer.get("price", ""))
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?", price):
        raise sf.SourceRejected("training_price_unverified")
    currency = tidy(offer.get("priceCurrency"), 3)
    if float(price) != 0 and not re.fullmatch(r"[A-Z]{3}", currency):
        raise sf.SourceRejected("training_currency_unverified")
    return {
        "title": title, "summary": description, "source": sf.publisher_host(url), "link": url,
        "published": stamp.astimezone(LAGOS).date().isoformat(),
        "original_published_at": stamp.isoformat(), "original_date_checked": True,
        "verified_kind": "training", "discovery_method": "web_search", "topic": "training",
        "application_deadline": until.astimezone(LAGOS).date().isoformat(),
        "training_start": start.astimezone(LAGOS).date().isoformat(),
        "application_deadline_at": until.isoformat(),
        "training_start_at": start.isoformat(),
        "training_cost": "Provider lists registration fee as zero; certification fees not confirmed" if float(price) == 0 else f"{currency} {price}",
        "training_region": tidy(region), "registration_url": registration,
        "verification_note": "Official provider's structured event and registration offer checked. The stated fee does not establish free certification.",
    }


def verify_web(candidate, ssl_context, now=None):
    url = candidate["link"]
    topic = candidate.get("topic")
    if urlsplit(url).hostname in web.HOSTS:
        return verify_job(candidate, now)
    if topic in {"job", "opportunity"}:
        raise sf.SourceRejected("opportunity_verifier_unavailable")
    raw = sf.fetch_article_html(url, ssl_context, timeout=8)
    if topic == "training":
        item = page_training(raw, url, now)
        if item["registration_url"] != url:
            # A reachable official registration URL is an additional check;
            # never submit an application or a form.
            sf.fetch_article_html(item["registration_url"], ssl_context, timeout=8)
        return item
    return page_news(raw, url, now)


def direct_job_candidates(rows):
    """Select bounded direct employer links only, never aggregators."""
    result, seen = [], set()
    for row in rows[:30]:
        if not isinstance(row, dict):
            continue
        title, company = tidy(row.get("title")), tidy(row.get("company_name"))
        if not title or not company or not RELEVANT_ROLE.search(title):
            continue
        options = row.get("apply_options")
        for option in options[:15] if isinstance(options, list) else []:
            if not isinstance(option, dict):
                continue
            try:
                board, job_id = web.job_identity(option["link"])
                link = f"https://job-boards.greenhouse.io/{board}/jobs/{job_id}"
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            if link not in seen:
                seen.add(link)
                result.append({"link": link, "title": title, "company": company,
                               "discovery_method": "google_jobs"})
                break
        if len(result) >= 4:
            break
    return result
