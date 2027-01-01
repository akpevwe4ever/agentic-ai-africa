"""Opt-in Google Jobs discovery: terminal preview or validated private review only.

This adapter never publishes publicly or calls an LLM. Only scheduled mode writes
hashed budget reservations and delivered-job identifiers into shared history.
Search-index age is a screening signal, not the original employer publication date.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from getpass import getpass
import json
import os
import re
import ssl
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit, unquote
from urllib.request import Request, HTTPSHandler, build_opener

import certifi

import script
import web_discovery as web

QUERIES = {
    "data": "Data Analyst jobs Nigeria",
    "ai": "AI Engineer jobs Nigeria",
    "remote": "Remote Data Analyst jobs Nigeria",
    "bi": "Business Intelligence Power BI jobs Nigeria",
    "engineering": "Data Engineer Python jobs Nigeria",
    "agents": "LLM Agentic AI Engineer jobs Africa",
}
DOMAINS = {
    "job-boards.greenhouse.io", "boards.greenhouse.io", "jobs.lever.co",
    "jobs.ashbyhq.com", "jobs.workable.com", "apply.workable.com",
    "hotnigerianjobs.com", "myjobmag.com", "jobberman.com",
    "careerpointer.ng", "bebee.com", "whatjobs.com", "talent.com",
    "jobrapido.com", "jobgether.com", "indeed.com", "glassdoor.com",
    "drjobpro.com", "acaciahire.com", "careers-page.com",
}
MAX_RESULTS = 3
MAX_AGE_HOURS = 7 * 24
MAX_BYTES = 4_000_000
MAX_EMPLOYER_CHECKS = 3
# These are discovery intermediaries, not evidence of a named hiring employer.
INTERMEDIARY_NAMES = {
    "whatjobs direct", "whatjobs", "indeed", "glassdoor", "talent com",
    "bebee", "jobrapido", "google jobs", "unknown", "confidential",
    "not disclosed", "undisclosed", "anonymous", "n a",
}
# Controlled role qualifiers: conflicting explicit domains are a review risk.
ROLE_QUALIFIERS = {
    "insurance", "warehouse", "logistics", "finance", "financial", "healthcare",
    "clinical", "marketing", "sales", "security", "fraud", "risk",
    "frontend", "backend", "fullstack", "accounting", "recruitment",
}


class SearchError(RuntimeError):
    """Only controlled, non-sensitive messages may be presented to the caller."""


def clean(value, limit=200):
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())[:limit]


def age_hours(value):
    if not isinstance(value, str):
        return None
    label = value.strip().lower()
    if label in {"just posted", "today", "just now"}:
        return 0
    if label == "yesterday":
        return 24
    match = re.fullmatch(r"(\d{1,4}|a|an|one)\s+(minute|hour|day)s? ago", label)
    if not match:
        return None
    count = int(match[1]) if match[1].isdigit() else 1
    return count * {"minute": 1 / 60, "hour": 1, "day": 24}[match[2]]


def search_jobs(api_key, query_key):
    params = {
        "engine": "google_jobs", "q": QUERIES[query_key],
        "location": "Lagos, Nigeria", "gl": "ng", "hl": "en",
        "no_cache": "true", "api_key": api_key,
    }
    url = "https://serpapi.com/search?" + urlencode(params)
    opener = build_opener(web.NoRedirect(), HTTPSHandler(
        context=ssl.create_default_context(cafile=certifi.where())))
    try:
        with opener.open(Request(url, headers={"Accept": "application/json"}),
                         timeout=45) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise SearchError("Search response exceeded size limit.")
        data = json.loads(raw)
    except HTTPError as exc:
        raise SearchError(f"SerpApi HTTP {exc.code}. Check account, quota or credentials.") from None
    except SearchError:
        raise
    except (OSError, ValueError) as exc:
        raise SearchError(f"Search request failed ({type(exc).__name__}).") from None

    if not isinstance(data, dict):
        raise SearchError("Invalid search response.")
    if data.get("error"):
        error = str(data["error"]).lower()
        if "no results" in error or "not returned any results" in error or "hasn't returned any results" in error:
            return []
        raise SearchError("SerpApi reported an error. Check your search history in its dashboard.")
    rows = data.get("jobs_results")
    if not isinstance(rows, list):
        raise SearchError("Search response did not include a jobs list.")
    return rows[:30]


def source_links(row):
    links = []
    options = row.get("apply_options")
    for option in options[:15] if isinstance(options, list) else []:
        try:
            url = web.canonical_url(option["link"], DOMAINS)
        except (TypeError, ValueError, KeyError, AttributeError):
            continue
        if url not in links:
            links.append(url)
    # Prefer a supported direct employer record, then retain provider ordering.
    return sorted(links, key=lambda link: urlsplit(link).hostname not in web.HOSTS)


def words(text):
    return set(re.findall(r"[a-z0-9]+", clean(text, 400).casefold()))


def normalized(text):
    return " ".join(re.findall(r"[a-z0-9]+", clean(text, 400).casefold()))


def company_identity(text):
    result = normalized(text).split()
    while result and result[-1] in {"limited", "ltd", "inc", "incorporated", "llc", "plc", "corp", "corporation"}:
        result.pop()
    return " ".join(result)


def link_consistency(title, url):
    """A slug can flag an obvious conflict; it cannot establish that a listing is genuine."""
    if urlsplit(url).hostname in web.HOSTS:
        return "employer_api"
    title_terms = words(title)
    path_terms = words(unquote(urlsplit(url).path).replace("_", " "))
    title_qualifiers = title_terms & ROLE_QUALIFIERS
    path_qualifiers = path_terms & ROLE_QUALIFIERS
    if title_qualifiers and path_qualifiers and not title_qualifiers & path_qualifiers:
        return "conflict"
    # Even overlapping title terms are merely a screening hint, never verification.
    if title_terms and title_terms <= path_terms:
        return "title_words_match"
    return "unknown"


def candidate_keys(candidate):
    """Share URL hashes with RSS/web; use job-specific identity rather than generic titles."""
    # A different advertised apply URL may point at a different role. Only
    # fingerprint the selected URL, not unverified alternate links.
    keys = script.url_keys({"link": candidate["link"]})
    identity = "|".join((
        company_identity(candidate["company"]),
        normalized(candidate["title"]),
        normalized(candidate["location"]),
    ))
    keys.add(script.link_key("google-job-v1:" + identity))
    if candidate.get("provider_job_id"):
        keys.add(script.link_key("google-jobs-provider-v1:" + candidate["provider_job_id"]))
    return keys


def filter_jobs(rows, today, limit=MAX_RESULTS, processed=None):
    """Select bounded private review leads. Missing/old index ages fail closed."""
    rejected = Counter()
    processed = processed if processed is not None else set()
    screened = []
    for row in rows[:30]:
        if not isinstance(row, dict):
            rejected["invalid_record"] += 1
            continue
        ext = row.get("detected_extensions")
        ext = ext if isinstance(ext, dict) else {}
        label = clean(ext.get("posted_at"), 80)
        age = age_hours(label)
        if age is None:
            rejected["posting_age_unknown"] += 1
            continue
        if age > MAX_AGE_HOURS:
            rejected["stale_reported_age"] += 1
            continue
        title, company = clean(row.get("title")), clean(row.get("company_name"))
        location = clean(row.get("location"), 180) or "Not stated"
        links = source_links(row)
        if not title or not company or not links:
            rejected["missing_identity_or_supported_link"] += 1
            continue
        if normalized(company) in INTERMEDIARY_NAMES or not company_identity(company):
            rejected["unidentified_employer"] += 1
            continue
        links = [link for link in links if link_consistency(title, link) != "conflict"]
        if not links:
            rejected["title_link_conflict"] += 1
            continue
        # Conflicting alternative URLs never become the selected destination.
        provider_id = row.get("job_id")
        if not isinstance(provider_id, str) or not (1 <= len(provider_id) <= 4096):
            provider_id = None
        screened.append((age, {
            "title": title, "company": company, "location": location,
            "source": clean(row.get("via"), 120) or "Google Jobs",
            "reported_age": label, "remote_reported": ext.get("work_from_home") is True,
            "employment": clean(ext.get("schedule_type"), 80) or "Not stated",
            "link": links[0], "links": links, "provider_job_id": provider_id,
            "link_screening": link_consistency(title, links[0]),
            "original_date": None, "deadline": None,
            "verification": "Search-index age only. Original publication date, employer identity, availability and eligibility require manual review.",
        }))
    screened.sort(key=lambda pair: (pair[0], urlsplit(pair[1]["link"]).hostname not in web.HOSTS))
    accepted, seen_keys = [], set(processed)
    checks = 0
    for _, candidate in screened:
        if len(accepted) >= min(MAX_RESULTS, max(0, limit)):
            break
        link = candidate["link"]
        if candidate_keys(candidate) & seen_keys:
            rejected["duplicate"] += 1
            continue
        if urlsplit(link).hostname in web.HOSTS:
            if checks >= MAX_EMPLOYER_CHECKS:
                rejected["employer_check_budget"] += 1
                continue
            checks += 1
            try:
                record = web.get_greenhouse_job(link)
                published = web.source_date(record.get("first_published"))
                raw_deadline = record.get("application_deadline")
                deadline = (web.strict_date(raw_deadline) if isinstance(raw_deadline, str)
                            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_deadline)
                            else web.source_date(raw_deadline))
                if not web.fresh(published, deadline, today, "job"):
                    rejected["employer_date_missing_stale_or_expired"] += 1
                    continue
                employer_title = clean(record["title"])
                employer_name = clean(record.get("company_name"))
                if (normalized(employer_title) != normalized(candidate["title"])
                        or not employer_name
                        or company_identity(employer_name) != company_identity(candidate["company"])):
                    rejected["employer_identity_mismatch"] += 1
                    continue
                candidate.update(
                    title=employer_title,
                    company=employer_name,
                    link_screening="employer_api_match",
                    original_date=published.isoformat(),
                    deadline=deadline.isoformat() if deadline else None,
                    verification="Employer API record retrieved and original date checked. Availability and geographic eligibility require manual review.",
                )
                location = record.get("location")
                if isinstance(location, dict):
                    candidate["location"] = clean(location.get("name")) or "Not stated"
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                rejected["employer_verification_failed"] += 1
                continue
        keys = candidate_keys(candidate)
        if keys & seen_keys:
            rejected["duplicate"] += 1
            continue
        seen_keys.update(keys)
        accepted.append(candidate)
    return accepted, dict(rejected)


def format_candidate(candidate):
    return "\n".join([
        "PRIVATE JOB RESEARCH — NOT VERIFIED FOR PUBLICATION",
        "",
        candidate["title"],
        "Reported employer: " + candidate["company"],
        "Location: " + candidate["location"],
        "Discovery: Google Jobs via SerpApi / " + candidate["source"],
        "Search-index age: " + candidate["reported_age"],
        "Original publication: " + (candidate["original_date"] or "Not verified"),
        "Link screening: " + {
            "employer_api_match": "Employer record title and organization match",
            "title_words_match": "Title wording matches URL only; not independently verified",
            "unknown": "URL cannot establish matching employer or role",
        }.get(candidate["link_screening"], "Manual review required"),
        "Application deadline: " + (candidate["deadline"] or "Unknown — check employer"),
        "Employment: " + candidate["employment"],
        "Remote: " + ("Reported remote; countries not confirmed" if candidate["remote_reported"]
                       else "Not confirmed"),
        "",
        candidate["verification"],
        "Confirm requirements and apply only through a trustworthy employer source.",
        candidate["link"],
        "",
        "Agentic AI Africa Intelligence",
    ])


def private_destination():
    token = os.getenv("telegram_bot_token", "").strip()
    public = script.channel_value(os.getenv("telegram_channel_username") or os.getenv("telegram_channel"))
    review = script.channel_value(os.getenv("telegram_review_channel"))
    if not token or public is None or review is None or public == review:
        raise ValueError("Configure distinct public and private Telegram channels.")
    public_chat = script.telegram_request(token, "getChat", {"chat_id": public})
    private_chat = script.telegram_request(token, "getChat", {"chat_id": review})
    public_id, private_id = public_chat.get("id"), private_chat.get("id")
    if (type(public_id) is not int or type(private_id) is not int
            or public_id == private_id or private_chat.get("type") != "channel"
            or private_chat.get("username") or private_chat.get("active_usernames")):
        raise ValueError("Private channel validation failed.")
    linkedin = script.channel_value(os.getenv("linkedin_review_chat_id"))
    if linkedin is not None:
        linkedin_chat = script.telegram_request(token, "getChat", {"chat_id": linkedin})
        if linkedin_chat.get("id") == private_id:
            raise ValueError("Use a separate research channel, not the LinkedIn editorial channel.")
    return token, private_id


def read_scheduled_history():
    """Never run scheduled discovery with missing, empty or malformed shared state."""
    path = script.HISTORY_FILE
    if not path.is_file():
        raise ValueError("Shared history missing.")
    keys = {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
    if not keys or any(not re.fullmatch(r"[0-9a-f]{64}", key) for key in keys):
        raise ValueError("Shared history invalid.")
    return keys


def persist_keys(processed, keys):
    """Atomic shared-history update. The Actions publisher group serializes scheduled runs."""
    merged = processed | set(keys)
    if merged == processed:
        return
    path = script.HISTORY_FILE
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        handle.write("".join(key + "\n" for key in sorted(merged)))
        handle.flush()
        os.fsync(handle.fileno())
    tmp.replace(path)
    processed.update(merged)


def scheduled_slot(now):
    utc = now.astimezone(timezone.utc)
    slot = utc.hour // 4
    # Six distinct UTC day slots, at most one request attempt per persisted slot.
    key = script.link_key(f"google-jobs-slot-v1:{utc.date().isoformat()}:{slot}")
    return tuple(QUERIES)[slot], key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", choices=tuple(QUERIES))
    parser.add_argument("--send-review", action="store_true",
                        help="Send up to three research leads to the validated private channel.")
    parser.add_argument("--scheduled", action="store_true",
                        help="Reserve a UTC search slot, deduplicate using shared hashes, redact logs.")
    args = parser.parse_args()
    if args.scheduled and (not args.send_review or args.query):
        parser.error("--scheduled requires --send-review alone; topic rotates automatically.")
    processed = None
    query = args.query or "data"
    if args.scheduled:
        try:
            processed = read_scheduled_history()
            query, slot_key = scheduled_slot(datetime.now(timezone.utc))
            if slot_key in processed:
                print("Google Jobs scheduled slot already reserved; no search request.")
                return
        except (ValueError, OSError):
            parser.exit(1, "Shared history unavailable; no scheduled search.\n")

    api_key = (os.getenv("SERPAPI_API_KEY") or "").strip()
    if not api_key:
        if args.scheduled:
            parser.exit(1, "SERPAPI_API_KEY missing; no scheduled search.\n")
        api_key = getpass("SerpApi API key (hidden): ").strip()
    if not api_key:
        parser.exit(1, "API key is required.\n")

    destination = None
    if args.send_review:
        try:
            destination = private_destination()
        except (ValueError, RuntimeError, TypeError, KeyError, AttributeError):
            parser.exit(1, "Private channel validation failed; nothing sent.\n")
    if args.scheduled:
        try:
            # Reserve before making a paid request; failed attempts count toward the budget.
            persist_keys(processed, {slot_key})
        except OSError:
            parser.exit(1, "Could not reserve search slot; no search request.\n")
    try:
        rows = search_jobs(api_key, query)
    except SearchError as exc:
        parser.exit(1, str(exc) + "\n")
    today = datetime.now(timezone.utc).astimezone(web.LAGOS).date()
    candidates, rejected = filter_jobs(rows, today, processed=processed)
    print("Query:", QUERIES[query])
    print("Listings examined:", len(rows))
    print("Private research leads:", len(candidates))
    print("Rejections:", rejected)
    print("Note: result cap is three; processing may stop before every eligible lead is checked.")
    sent = 0
    for candidate in candidates:
        message = format_candidate(candidate).replace(api_key, "[REDACTED]")
        if not args.scheduled:
            print("\n" + message)
        if destination:
            token, chat_id = destination
            try:
                script.telegram_request(token, "sendMessage", {
                    "chat_id": chat_id, "text": message,
                    "link_preview_options": {"is_disabled": True},
                })
                sent += 1
            except script.TelegramDeliveryUncertain:
                if args.scheduled:
                    try:
                        persist_keys(processed, candidate_keys(candidate))
                    except OSError:
                        parser.exit(1, "Unconfirmed delivery and history save failed. Investigate before rerun.\n")
                parser.exit(1, "Unconfirmed private delivery; not retried. Check Telegram manually.\n")
            except (RuntimeError, ValueError):
                parser.exit(1, f"Private delivery failed after {sent} confirmed sends. No public publication.\n")
            if args.scheduled:
                try:
                    persist_keys(processed, candidate_keys(candidate))
                except OSError:
                    parser.exit(1, "Delivery confirmed but history save failed. Investigate before rerun.\n")
    print("\nPrivate messages sent:", sent)
    if args.scheduled:
        print("Only SHA-256 search-slot and job IDs stored. No LLM or public publication.")
    else:
        print("No OpenAI calls, public publication or history/database writes.")


if __name__ == "__main__":
    main()
