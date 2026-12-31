# Google Jobs research and scheduled private review

Optional Google Jobs discovery via SerpApi complements RSS and OpenAI web
research. The original publisher is unchanged; the existing serialized
GitHub Actions workflow runs the job adapter separately and merges shared
SHA-256 history after both sources have finished, including when the RSS publisher fails.

## Local preview (no history writes)

    python3 google_jobs.py --query data
    python3 google_jobs.py --query remote
    python3 google_jobs.py --query data --send-review

Query choices: data, ai, remote, bi, engineering, agents. Manual previews
use one search per execution and may return repeated leads. They count
against the SerpApi account quota separately from scheduled searches.
The adapter accepts SERPAPI_API_KEY from the environment or prompts for
a hidden key. Never commit credentials. No new packages are required.

The send-review option resolves both Telegram destinations and requires
a distinct private channel without public usernames. It never publishes
to the public channel or LinkedIn.

## GitHub Actions configuration

1. Add SERPAPI_API_KEY as an Actions repository **secret**, not a variable.
2. Set the Actions repository **variable** ENABLE_GOOGLE_JOBS to false while
   validating the workflow in offline mode.
3. Confirm the existing private Telegram destination is correctly configured.
4. Set ENABLE_GOOGLE_JOBS to true when ready, then run the publish workflow
   or wait for the existing minute-07 scheduled cycle (ENABLE_SCHEDULE true).
   Publish mode also runs the normal RSS publisher and can send live news.

Scheduled Google Jobs discovery checks the current UTC four-hour slot:
one reserved attempt per slot, up to six/day or 186 in a 31-day month
when shared history is successfully preserved. The six query categories
rotate in fixed order. No interactive credential prompt is allowed in
scheduled mode. Missing review permissions, a missing secret, or a
missing/invalid history stops the adapter. HTTP failures count as reserved
attempts; no automatic retries in that slot. Manual previews are outside
this budget; monitor the provider's actual account quota.

The workflow keeps only counts in public Actions logs and runs the existing
history merge after the job step. If the history commit/push fails, stop and
investigate before retrying. GitHub cancellations, connectivity failures,
concurrent local publishing or lost history can undermine duplicate and
budget controls. Do not run scheduled mode from a separate local checkout
against the same delivery channel. GitHub scheduling is not an SLA.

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
- Shared URL fingerprints prevent repeats when the selected canonical URL
  is already present in RSS, web research or Google Jobs history.
  Google Jobs also records a normalized company/title/location identity
  and available provider job ID. Different URLs and changed identities
  for the same vacancy can evade these checks. Generic titles alone are
  not used as job identities.
- Candidate IDs are persisted after confirmed private delivery, or held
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
