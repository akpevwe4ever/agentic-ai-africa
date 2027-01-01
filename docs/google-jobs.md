# Optional Google Jobs discovery via SerpApi complements the public publisher
and OpenAI web research. The public GitHub Actions workflow no longer invokes
this adapter, even if an old ENABLE_GOOGLE_JOBS variable is true. Run it only
when deliberately researching career opportunities. Every live search can
consume SerpApi quota; no lead is automatically published.

## Local preview (no history writes)

    python3 google_jobs.py --query data
    python3 google_jobs.py --query remote
    python3 google_jobs.py --query data --send-review

Query choices: data, ai, remote, bi, engineering, agents. Manual previews
use one search per execution and may return repeated leads. They count
against the SerpApi account quota.
The adapter accepts SERPAPI_API_KEY from the environment or prompts for
a hidden key. Never commit credentials. No new packages are required.

The send-review option resolves both Telegram destinations and requires
a distinct private channel without public usernames. It never publishes
to the public channel or LinkedIn.

## Scheduling status and cost

Google Jobs is intentionally disconnected from the automatic publication
workflow. Keep ENABLE_GOOGLE_JOBS=false if that legacy repository variable
still exists. The regular public Telegram run uses only direct-publisher
news and at most three editorial analyses; see [Publisher freshness](publisher-freshness.md).

The adapter retains its advanced `--scheduled` implementation for future
explicit integration. It reserves a UTC four-hour search slot before spending
a request, checks shared history, and rotates topics. No workflow currently
calls it. Do not use this mode from a separate local checkout against the
same history or delivery channel. Ordinary manual previews do not reserve
or persist search-slot or candidate fingerprints.

## Quality controls

- Search-index age at most seven days; missing/ambiguous ages rejected.
- Supported HTTPS links only, tracking parameters removed.
- Known generic intermediary names (including WhatJobs Direct) are not
  accepted as evidence of a named employer. Explicit conflicting role terms
  in a readable URL slug are screened out. These are conservative rules
  and may exclude legitimate leads. Matching URL wording is not independent
  verification; an opaque link remains unverified.
- Direct Greenhouse links require a matching original employer title and
  organization, a recent original publication date and no known expired
  deadline. Other listings retain unverified original dates.
- At most three leads per invocation, and at most three direct API checks.
- In the retained scheduled mode, shared URL fingerprints prevent repeats when the selected canonical URL
  is already present in RSS, web research or Google Jobs history.
  Google Jobs also records a normalized company/title/location identity
  and available provider job ID. Different URLs and changed identities
  for the same vacancy can evade these checks. Generic titles alone are
  not used as job identities.
- In the retained scheduled mode, candidate IDs are persisted after confirmed private delivery, or held
  after an ambiguous delivery failure to avoid automatic duplicate sends.
  A search-slot hash is reserved before the search. Only SHA-256 values are
  written to public history; candidate contents remain out of public logs.
  See [Runtime reliability](runtime-reliability.md) for the missed-alert trade-off.
- No model calls or database writes in the Google Jobs adapter.
- Search-index dates, remote indicators and advertised companies are not proof
  of actual availability, identity or geographic eligibility. All candidates
  require human review. Do not treat them as verified public vacancies.
- Third-party listings are linked for review, not fetched or republished by
  this adapter. Confirm appropriate usage rights before commercial use.

Offline tests: python3 -m unittest discover -s tests -q
