"""Fail-closed original publisher date checks. RSS dates are discovery hints only."""
import json
import re
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import HTTPSHandler, HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

LAGOS = ZoneInfo("Africa/Lagos")
MAX_HTML_BYTES = 2 * 1024 * 1024
PUBLISHERS = frozenset({
    "techcabal.com", "disruptafrica.com", "techcrunch.com", "huggingface.co",
    "openai.com", "anthropic.com", "deepmind.google", "blog.langchain.com",
    "langchain.com", "github.blog", "developer.nvidia.com", "blogs.microsoft.com",
    "cloud.google.com", "aws.amazon.com", "ibm.com", "venturebeat.com",
    "techpoint.africa", "restofworld.org", "nitda.gov.ng", "au.int",
    "afdb.org", "uneca.org", "undp.org", "worldbank.org",
    "academy.openai.com", "academy.langchain.com", "deeplearning.ai",
    "learn.microsoft.com", "skillsbuild.org", "developers.google.com",
    "dli.nvidia.com",
})
ARTICLE_TYPES = {"Article", "NewsArticle", "BlogPosting", "TechArticle", "Report",
                 "AnalysisNewsArticle", "ReportageNewsArticle"}


class SourceRejected(ValueError):
    """Controlled diagnostic reason, never raw page text or HTTP credentials."""


def publisher_host(url):
    if not isinstance(url, str) or len(url) > 2048 or "\\" in url or any(
        c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url
    ):
        return None
    try:
        p = urlsplit(url)
        host = (p.hostname or "").removeprefix("www.")
        if (p.scheme == "https" and host in PUBLISHERS and
                p.username is None and p.password is None and p.port in (None, 443)
                and p.path not in ("", "/")):
            return host
    except ValueError:
        pass
    return None


class NoRedirect(HTTPRedirectHandler):
    # Do not resolve Google News wrappers, tracking redirects or unexpected hosts.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise SourceRejected("redirect_unverified")


class ArticleMetadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.values = []
        self.documents = []
        self.canonical_urls = []
        self.headlines = []
        self.descriptions = []
        self.script = None
        self.head_ended = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "body":
            self.head_ended = True
        if tag == "meta" and not self.head_ended:
            keys = {str(a.get(k, "")).casefold() for k in ("property", "name", "itemprop")}
            if keys & {"og:title", "twitter:title", "headline"}:
                self.headlines.append(a.get("content"))
            if keys & {"og:description", "description", "twitter:description"}:
                self.descriptions.append(a.get("content"))
            if keys & {"article:published_time", "datepublished"}:
                self.values.append(a.get("content"))
        if tag == "time" and str(a.get("itemprop", "")).casefold() == "datepublished":
            self.values.append(a.get("datetime"))
        if not self.head_ended:
            if tag == "link" and "canonical" in str(a.get("rel", "")).casefold().split():
                self.canonical_urls.append(a.get("href"))
            if tag == "meta" and str(a.get("property", "")).casefold() == "og:url":
                self.canonical_urls.append(a.get("content"))
        if tag == "script" and str(a.get("type", "")).casefold() == "application/ld+json":
            self.script = []

    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, tag):
        if tag == "head":
            self.head_ended = True
        if tag == "script" and self.script is not None:
            try:
                self.documents.append(json.loads("".join(self.script)))
            except (ValueError, RecursionError):
                pass
            self.script = None


def article_nodes(node):
    """Inspect root entities and @graph, not arbitrary recommended stories."""
    if isinstance(node, list):
        for entry in node:
            if isinstance(entry, dict):
                yield from article_nodes(entry)
    elif isinstance(node, dict):
        types = node.get("@type", [])
        if isinstance(types, str):
            types = [types]
        if isinstance(types, list) and any(
            isinstance(t, str) and t.rsplit("/", 1)[-1] in ARTICLE_TYPES for t in types
        ):
            yield node
        graph = node.get("@graph")
        if isinstance(graph, list):
            for entry in graph:
                if isinstance(entry, dict) and "@graph" not in entry:
                    yield from article_nodes(entry)


def same_article(reference, url):
    if not isinstance(reference, str) or not reference.strip():
        return False
    try:
        target = urljoin(url, reference)
        return (publisher_host(target) == publisher_host(url)
                and publisher_host(target) is not None
                and urlsplit(target).path.rstrip("/") == urlsplit(url).path.rstrip("/"))
    except ValueError:
        return False


def belongs_to_page(article, url):
    references = [article[key] for key in ("url", "mainEntityOfPage") if key in article]
    references = [ref.get("@id") or ref.get("url") if isinstance(ref, dict) else ref
                  for ref in references]
    return all(same_article(ref, url) for ref in references)


def parse_publication(value):
    if not isinstance(value, str):
        raise SourceRejected("invalid_original_date")
    value = value.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            # Unknown time: use earliest possible time in Lagos for a conservative age.
            return datetime.combine(date.fromisoformat(value), time.min, LAGOS)
        if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", value):
            raise ValueError
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError
        return stamp
    except (ValueError, OverflowError):
        raise SourceRejected("invalid_original_date") from None


def page_date(html, url, now=None, max_days=3):
    now = now or datetime.now(timezone.utc)
    if not publisher_host(url):
        raise SourceRejected("untrusted_publisher")
    parser = ArticleMetadata()
    try:
        parser.feed(html)
        parser.close()
    except (ValueError, RecursionError):
        raise SourceRejected("metadata_unreadable") from None
    if any(not same_article(ref, url) for ref in parser.canonical_urls):
        raise SourceRejected("conflicting_canonical_url")
    values = parser.values[:]
    for doc in parser.documents:
        for article in article_nodes(doc):
            if "datePublished" in article and belongs_to_page(article, url):
                values.append(article["datePublished"])
    if not values:
        raise SourceRejected("original_date_missing")
    stamps = [parse_publication(v) for v in values]
    days = {s.astimezone(LAGOS).date() for s in stamps}
    if len(days) != 1:
        raise SourceRejected("conflicting_original_dates")
    if any(s > now for s in stamps):
        raise SourceRejected("future_original_date")
    # Oldest supported time, never the RSS date or dateModified.
    earliest = min(stamps)
    if now - earliest > timedelta(days=max_days):
        raise SourceRejected("stale_original_date")
    # A dated permalink is extra corroboration, not sufficient proof alone.
    path = urlsplit(url).path
    for match in re.finditer(r"(?:^|/)(\d{4})[-/](\d{2})[-/](\d{2})(?=/|[-_]|$)", path):
        try:
            url_day = date(*map(int, match.groups()))
        except ValueError:
            raise SourceRejected("invalid_url_date") from None
        # Publisher-local and Lagos dates can differ by one day around midnight.
        # Require the date to agree with an explicitly stated source date.
        if url_day not in {s.date() for s in stamps} | days:
            raise SourceRejected("conflicting_url_date")
    return earliest


def fetch_article_html(url, ssl_context, timeout=10):
    """Fetch only allowlisted HTTPS publisher pages, never arbitrary URLs."""
    if not publisher_host(url):
        raise SourceRejected("untrusted_publisher")
    p = urlsplit(url)
    url = urlunsplit((p.scheme, p.netloc, p.path, p.query, ""))
    opener = build_opener(HTTPSHandler(context=ssl_context), NoRedirect())
    req = Request(url, headers={"User-Agent": "AgenticAIAfricaDateCheck/1.0",
                                "Accept": "text/html, application/xhtml+xml"})
    try:
        with opener.open(req, timeout=timeout) as response:
            if response.geturl() != url:
                raise SourceRejected("redirect_unverified")
            if response.headers.get_content_type() not in ("text/html", "application/xhtml+xml"):
                raise SourceRejected("not_article_html")
            raw = response.read(MAX_HTML_BYTES + 1)
            encoding = response.headers.get_content_charset() or "utf-8"
        if len(raw) > MAX_HTML_BYTES:
            raise SourceRejected("page_too_large")
        html = raw.decode(encoding, errors="replace")
    except SourceRejected:
        raise
    except (HTTPError, URLError, OSError, LookupError):
        raise SourceRejected("publisher_unavailable") from None
    return html


def verify_article(url, ssl_context, timeout=10):
    return page_date(fetch_article_html(url, ssl_context, timeout), url)
