# Unified automatic intelligence and publisher freshness

## Publication and spend controls

The public Telegram cycle runs Monday, Wednesday and Friday at 09:15 WAT
(08:15 UTC). The schedule is a target, not a delivery SLA. A manual workflow
publish is an additional live run.

Each cycle considers at most three independently verified candidates for
delivery. News uses up to three editorial model requests; jobs and supported
training events use deterministic source facts instead of an LLM summary.
RSS is always enabled. Two independent, optional discovery branches can be
enabled through repository variables:

| Variable | When true |
|---|---|
| ENABLE_WEB_SEARCH | One bounded search with the selected WEB_SEARCH_PROVIDER |
| WEB_SEARCH_PROVIDER | tavily (recommended; one basic search) or openai (one Responses request, up to four tool calls) |
| ENABLE_GOOGLE_JOBS | One SerpApi Google Jobs search per cycle, using SERPAPI_API_KEY secret |
| ENABLE_LINKEDIN_DRAFTS | Separate editorial draft workflow; not part of the public publisher |

With both discovery switches enabled, three scheduled runs per week allow
up to three selected-provider web searches (three basic Tavily credits or
three OpenAI Responses requests with up to twelve tool calls), three SerpApi
searches and up to nine editorial model calls per week. Costs depend on
provider pricing and usage. Manual runs and LinkedIn drafts are additional.

## Independent verification and routing

RSS and search-index dates are discovery hints only. Direct publisher RSS
feeds and optional web news must pass original-page HTTPS publication
metadata checks within the last 72 hours. Web news additionally uses the
publisher's title and description, not a model-generated search synopsis.
Missing, future, stale, conflicting or unavailable publication evidence is
withheld. Dated permalinks, canonical URLs, redirect controls and fixed
allowlists are checked. Google News wrappers are not automatically followed.

Jobs from either search branch must match a specific direct Greenhouse
employer API record, with a timezone-aware original publication timestamp
within seven days, matching identity, relevant job title, explicit supported
Africa or worldwide-remote location, and no known expired deadline.
A returned employer listing is evidence of listing availability at the check,
not a guarantee of eligibility, visa sponsorship, or ongoing hiring.

Training is only supported for allowlisted provider pages with an original
publication date within 72 hours, a structured scheduled online event,
explicit region, offered registration status, future registration deadline,
stated price, and reachable same-provider registration URL. A zero registration
price is not evidence of free certification. Other course, grant, contract
and fellowship leads without a supported independent verifier are withheld.

The pipeline interleaves verified candidates, deduplicates across sources,
rechecks dates and deadlines before delivery, and publishes qualifying items
only to the public Telegram channel. Unverified candidates go to neither
channel. No automatic copying or manual approval step is required for
qualifying items. Model-generated news remains an assisted summary of source
material, not independently fact-checked reporting.

LinkedIn drafts remain in the separate editorial workflow and are manually
published to LinkedIn. The public bot does not use LinkedIn's review ID.
Explicit local private previews require a separate research channel, not
the LinkedIn editorial channel.

## Commands

```bash
# Free original publisher date check (RSS only)
python3 script.py --verify-sources
# Offline regression tests
python3 -m unittest discover -s tests -q
# One intentional live public cycle, RSS only
max_items_per_run=3 python3 script.py --once
# One Tavily-only source check (one basic search; no OpenAI or posting)
python3 script.py --verify-tavily --web-topic agentic_ai
# One intentional integrated live public cycle (paid discovery)
max_items_per_run=3 python3 script.py --once --web-search --web-provider tavily --google-jobs
# Optional paid integrated terminal preview; no Telegram or history writes
python3 script.py --dry-run --web-search --web-provider tavily --google-jobs
```

No-mode invocation exits. In GitHub Actions, offline and preview modes do
not use paid APIs. The telegram-test mode sends one public connectivity
test; publish is an intentional live run and honours the configured discovery
switches. A run may publish nothing when no new candidate qualifies.
