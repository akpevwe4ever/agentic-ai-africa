# Agentic AI Africa Intelligence

**AI-assisted intelligence and editorial automation for Africa and the global AI ecosystem.**

Developed by **Agentic AI Africa Network Ltd** to support professionals, engineers, researchers and organisations with relevant technology intelligence, carefully screened opportunities and practical educational content.

[Public Telegram channel](https://t.me/AgenticAIAfrica) · [Company LinkedIn page](https://www.linkedin.com/company/agenticaiafrica/) · [Technical documentation](#documentation)

## Overview

Agentic AI Africa Intelligence combines direct publisher RSS, optional live search, source-evidence checks, structured AI outputs and automated Telegram delivery. It is an applied AI engineering project under active development.

| Component | Purpose |
| --- | --- |
| Intelligence publisher | Discover, screen, classify and deliver eligible AI news and supported opportunities |
| Editorial workflow | Generate original commentary and infographics for private review and manual LinkedIn publication |
| Source verification | Check original publication metadata and supported employer or training records |
| Automation | Execute bounded publication cycles through GitHub Actions |

Coverage includes agentic AI, enterprise applications, AI engineering, research, African technology, startups, funding, governance, relevant career opportunities and training. Categories describe the editorial scope, not guaranteed coverage. Opportunities lacking a supported verifier are withheld.

## Architecture

```mermaid
flowchart TD
    A[Publisher RSS] --> D[Source verification]
    B[Tavily or OpenAI web search] --> D
    C[Optional Google Jobs] --> D
    D --> E{Current, supported evidence?}
    E -->|No| X[Withhold]
    E -->|Yes| F[Deduplicate and apply shared candidate cap]
    F --> G{Content type}
    G -->|News| H[OpenAI classification and summary]
    G -->|Job or training| I[Source-derived facts]
    H --> J{Eligible for delivery?}
    I --> J
    J -->|No| X
    J -->|Yes| K[Public Telegram]
    K --> L[Persistent SHA-256 history]
```

The public publisher and the private LinkedIn editorial workflow are separate. Unverified research is not automatically sent to either Telegram channel. LinkedIn content requires human review and is published manually.

### Publication and quality controls

| Content | Automatic publication policy |
| --- | --- |
| News and research | Original publisher publication within 72 hours; eligible editorial classification |
| Jobs | Direct supported Greenhouse employer record; original posting within seven days; relevant role; explicit supported location; no known expired deadline |
| Training | Supported official structured event; publication within 72 hours; future event and registration deadline; stated cost, region and registration availability |
| Other opportunities | Withheld unless supported independent verification is available |
| Duplicate or uncertain delivery | Persistent fingerprints reduce repeat sends; ambiguous delivery is held rather than automatically retried |

Search-result dates, update dates and AI-generated claims do not replace original-source evidence. Missing, inaccessible, stale or conflicting evidence is rejected. A returned employer listing does not guarantee continued hiring, work authorisation or visa sponsorship. A zero-price registration does not establish free certification.

### Technology

Python 3.12 · OpenAI API · Tavily Search API · SerpApi · Feedparser · Telegram Bot API · GitHub Actions · SHA-256 · Python unittest

The public publisher uses asynchronous orchestration and bounded HTTPS requests with certificate verification. The optional editorial workflow also uses Pillow for infographic generation. No LinkedIn API, vector database, agent framework or private commercial database is required for the documented public pipeline.

## Getting started

### Installation

```bash
git clone https://github.com/akpevwe4ever/agentic-ai-africa.git
cd agentic-ai-africa
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m pip check
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. Existing installations can reuse their virtual environment.

### Configuration

```bash
# Create a local configuration only if one does not already exist.
if [ ! -f .env ]; then
    cp .env.example .env
fi
```

Edit the ignored **local** `.env` with your own credentials. The tracked [environment template](.env.example) contains no real credentials. Do not overwrite an existing `.env`.

| Local configuration | Usage |
| --- | --- |
| `telegram_bot_token`, `telegram_channel_username` | Required for public Telegram delivery |
| `openai_api_key`, `openai_model` | Required for AI-assisted editorial processing |
| `max_items_per_run` | Shared candidate cap; no more than 3 |
| `WEB_SEARCH_PROVIDER` | `tavily` or `openai`; selects one provider |
| `TAVILY_API_KEY` | Required when using Tavily |
| `web_search_model` | Optional OpenAI model for OpenAI web discovery |
| `SERPAPI_API_KEY` | Required when using optional Google Jobs |
| `telegram_review_channel` | Optional explicit private research preview, separate from LinkedIn |
| `linkedin_model`, `linkedin_review_chat_id` | Optional private LinkedIn editorial workflow |

Model identifiers must be available to the configured API account. The Telegram bot must have permission to post to the intended channel.

### Safe diagnostics

```bash
# Offline regression tests; no paid API or Telegram calls.
python3 -m unittest discover -s tests -q

# Free original-publisher RSS date check; no publication or history writes.
python3 script.py --verify-sources

# Optional one-credit Tavily discovery and source check; no OpenAI or Telegram.
python3 script.py --verify-tavily --web-topic agentic_ai
```

The latest public suite contains **136 offline tests**. A source check may find no new eligible candidates; this is a valid outcome.

### Intentional live publication

```bash
# One live RSS-only cycle
python3 script.py --once

# One live RSS + Tavily cycle
python3 script.py --once --web-search --web-provider tavily

# Include optional Google Jobs in the same cycle
python3 script.py --once --web-search --web-provider tavily --google-jobs
```

These live commands may incur API charges and post directly to the configured public Telegram channel. To inspect output without publication or history changes, substitute `--dry-run` for `--once`. Dry runs can still incur API charges. Do not run local live publication concurrently with the cloud publisher.

## Scheduled deployment

The public workflow is [`.github/workflows/agentic-ai.yml`](.github/workflows/agentic-ai.yml). When enabled, it targets **Monday, Wednesday and Friday at 09:15 WAT (08:15 UTC)**, or three cycles per week. GitHub Actions scheduling may be delayed.

```yaml
cron: '15 8 * * 1,3,5'
```

Configure GitHub repository **Settings → Secrets and variables → Actions**:

| Repository secret | Purpose |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Public bot authentication |
| `OPENAI_API_KEY` | Editorial API authentication |
| `TAVILY_API_KEY` | Optional Tavily discovery |
| `SERPAPI_API_KEY` | Optional Google Jobs |
| `LINKEDIN_REVIEW_CHAT_ID` | Optional private editorial destination |

| Repository variable | Recommended starting value |
| --- | --- |
| `TELEGRAM_CHANNEL_USERNAME` | Your public Telegram channel |
| `OPENAI_MODEL` | `gpt-4o-mini`, or another compatible model |
| `ENABLE_SCHEDULE` | `false` during deployment and testing; `true` after verification |
| `ENABLE_WEB_SEARCH` | `true` only after configuring and testing the chosen provider |
| `WEB_SEARCH_PROVIDER` | `tavily` |
| `ENABLE_GOOGLE_JOBS` | `false` until the API key and quota are confirmed |
| `ENABLE_LINKEDIN_DRAFTS` | `false` unless deliberately enabling editorial drafts |
| `WEB_SEARCH_MODEL` | Optional; only used with OpenAI web discovery |
| `LINKEDIN_MODEL` | Optional; compatible editorial model |

Use manual workflow modes before enabling scheduling:

| Mode | Effect |
| --- | --- |
| `offline` (default) | Offline regression tests only |
| `preview` | Free RSS publisher-date check; no Telegram messages |
| `telegram-test` | One public connectivity test; no paid API calls |
| `publish` | One intentional live cycle; respects discovery switches |

### Cost controls

Every enabled scheduled run considers up to **three candidates in total**, not three per discovery source. With three scheduled runs per week:

- Up to nine editorial model analyses.
- Up to three basic Tavily searches when Tavily is selected, or three bounded OpenAI web-research requests with up to twelve web-tool calls when OpenAI is selected instead.
- Up to three SerpApi searches if Google Jobs is enabled.
- Deterministic supported job and training messages without an additional editorial model call.

No paid web-provider fallback is attempted if Tavily fails. Manual runs and optional LinkedIn drafts may incur additional costs. These are application request limits, not monetary spending caps.

## Repository structure

```text
.github/workflows/       Public publisher and separate editorial automation
docs/                   Setup, verification and operational guides
prompts/                Intelligence and editorial prompts
tests/                  Offline unit and regression tests
script.py               Unified public intelligence publisher
source_freshness.py     Publisher metadata and HTTPS source checks
verified_candidates.py  Supported news, job and training verification
tavily_discovery.py     Bounded Tavily URL discovery
web_discovery.py        Optional OpenAI web research
google_jobs.py          Google Jobs discovery and standalone research
linkedin_drafts.py      Optional editorial generation and review delivery
review_base.py          Shared editorial implementation
evaluate_editor.py      Editorial evaluation utility
processed_links.txt     Shared hash-only processing history
requirements.txt        Public application dependencies
.env.example            Placeholder-only environment template
.gitignore              Local secrets, generated output and cache exclusions
```

The public hash ledger is deliberately tracked; do not delete or reset it to generate more posts. Generated editorial drafts, private history, virtual environments and actual credentials are not intended for public version control.

## Security and limitations

The implementation uses environment-based credentials, bounded network requests, allowlisted source checks, validated structured output, persistent duplicate detection and serialized cloud workflows. Telegram sends are not automatically retried when delivery is uncertain.

These safeguards reduce risk but do not constitute comprehensive fact-checking or security certification. Publisher metadata can be incorrect, legitimate sources may be excluded, and duplicate detection is not exhaustive. Prompt-injection resistance and delivery recovery require ongoing evaluation. The application provides informational and educational content, not professional advice.

Keep credentials and private editorial output outside Git; use GitHub Actions secrets, two-factor authentication and available secret scanning. Rotate any exposed credential. Report defects or security concerns without including secrets, unpublished drafts or private records.

## Documentation

- [Publisher freshness and verification](docs/publisher-freshness.md)
- [Tavily setup and search controls](docs/tavily.md)
- [Google Jobs and employer verification](docs/google-jobs.md)
- [Runtime reliability and delivery recovery](docs/runtime-reliability.md)
- [Optional LinkedIn editorial workflow](docs/editorial.md)

## About Agentic AI Africa

Agentic AI Africa Network Ltd focuses on applied artificial intelligence, enterprise agentic systems, technology consulting and technical capacity building. This public project demonstrates practical AI-enabled information workflows and provides a foundation for future development.

**African-focused. Globally connected.**
