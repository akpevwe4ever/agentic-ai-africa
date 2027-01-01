# Publisher-checked intelligence and reduced-cost schedule

## Automatic publication

GitHub Actions now schedules the public Telegram intelligence cycle for Monday,
Wednesday and Friday at 09:15 West Africa Time (08:15 UTC). GitHub's schedule
is a target time, not a delivery SLA. Manual publication remains available
through the workflow's explicit `publish` mode.

Each live cycle makes at most three editorial analyses in the workflow. No
OpenAI web-search or SerpApi requests are made by that workflow. The separate
LinkedIn draft schedule can spend credits independently; keep
`ENABLE_LINKEDIN_DRAFTS=false` when not needed.

RSS timestamps are discovery hints, not proof of freshness. Automatic discovery
uses the existing direct publisher feeds from TechCabal, Disrupt Africa,
TechCrunch and Hugging Face. Google News redirect links and job boards are
excluded from automatic publication. Before any editorial analysis, the bot
requests the allowlisted publisher article over verified HTTPS and checks its
explicit original publication metadata (article:published_time or Article
JSON-LD datePublished). Updated dates, missing dates, future dates, stale
dates, redirects, conflicting publication dates, conflicting dated permalinks,
and unavailable pages cannot pass this check. The earliest accepted original
publication time must be within the previous 72 hours. The displayed date is
the publisher-reported publication date expressed in WAT, without a calendar emoji.

This is deliberately conservative. Publishers can omit or misstate metadata,
and a new article can discuss an old event. Publisher dates are not proof of
every factual claim, job availability or deadline. The editorial model is
instructed not to present recycled events as new. Jobs, training, grants and
other action categories remain private-review only; deadlines and eligibility
must be checked independently. Fewer posts (including zero on some days) are
preferable to misleading posts. Existing Telegram messages are unchanged.

## Commands

```bash
# Free publisher date check: no OpenAI, Telegram or history writes.
python3 script.py --verify-sources

# Offline regression tests.
python3 -m unittest discover -s tests -q

# Optional editorial preview (up to three paid model calls; no publication).
python3 script.py --dry-run

# Private review connectivity test (no OpenAI).
python3 script.py --test-review

# Intentional live cycle (may post to Telegram and write history).
python3 script.py --once
```

Running script.py with no mode now exits with usage guidance rather than
polling indefinitely. `--feeds-only` still diagnoses the wider RSS list, but
its results are explicitly unverified and never published by that command.
Paid OpenAI web discovery and Google Jobs are available only through explicit
local commands and remain private research. The workflow's `preview` mode
now runs a free original-date check instead of paid web discovery.
