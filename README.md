# Agentic AI Africa — AI Intelligence & Editorial Platform

An AI-assisted industry intelligence, opportunity monitoring
and editorial automation platform for African businesses,
government institutions, AI engineers, founders, professionals,
students and creators.

The platform combines RSS monitoring, large language models,
structured AI outputs, persistent duplicate detection,
source evidence checks, branded infographic generation
and human-in-the-loop editorial workflows.

**African-focused. Globally connected.**

## Project Overview

| Item | Description |
|---|---|
| Project | Agentic AI Africa Intelligence |
| Organisation | Agentic AI Africa Network Ltd |
| Project type | Applied AI engineering and workflow automation |
| Development started | December 2026 |
| Development status | Active development |
| Primary language | Python |
| AI integration | OpenAI API |
| Deployment | GitHub Actions |
| Version control | Git and GitHub |
| Delivery channels | Telegram and manually published LinkedIn content |
| Article freshness | Original publisher publication within 72 hours |
| Scheduled Telegram cycle | Monday, Wednesday and Friday, 09:15 WAT |
| Scheduled AI analysis budget | Up to 3 analyses per cycle; 9 per week |
| Automated intelligence tests | 109 offline tests |
| Editorial approach | Human-in-the-loop review |

## AI Engineering Portfolio

This project is an applied AI engineering initiative designed
to demonstrate the integration of large language models,
external APIs, structured data processing, workflow automation,
persistent state management and human oversight in a practical
business application.

The objective is to develop a foundation for AI-assisted
industry intelligence and professional editorial workflows,
with particular attention to Africa and the global AI ecosystem.

The platform demonstrates practical engineering capabilities
relevant to enterprise AI applications:

- External data ingestion and RSS processing
- LLM-based classification and information extraction
- Structured AI outputs and response validation
- Configurable AI model integration
- Original-source publication-date verification before AI analysis
- URL normalisation and tracking parameter removal
- Persistent duplicate detection
- Cross-publisher headline fingerprinting
- Syndicated summary fingerprinting
- Persistent processing history
- API integration and automated content delivery
- Source reference and evidence checks
- Programmatic infographic generation
- Human-in-the-loop editorial review
- Automated unit and regression testing
- Local and cloud-based workflow execution
- Git version control and deployment
- Environment variable and credential management

The platform is an independently developed and evolving
AI engineering portfolio project.

It is not a fully autonomous LinkedIn publishing system
or a production-certified enterprise intelligence platform.

## Business Problem

The AI ecosystem produces a large volume of information
across research publications, technology news, government
initiatives, commercial opportunities and professional
development resources.

Manually monitoring, organising and reviewing this information
can be time-consuming.

The project explores how AI-assisted workflows can support:

- Scheduled industry monitoring
- Timely and relevant information discovery
- Concise intelligence summaries
- Reduced repetitive news publication
- Professional technical and educational content
- Structured human editorial review
- Improved information accessibility for African audiences

## Platform Components

The platform consists of two complementary systems.

### Agentic AI Africa Intelligence

A scheduled intelligence system that collects recent updates from
allowlisted direct publisher RSS feeds, checks original article dates
on publisher pages, filters repeats, and classifies and summarises
suitable content using structured AI outputs.

Accepted news is routed to the public Telegram channel or editorial
review, depending on its category. Opportunity leads and optional
web-discovered candidates are never automatically posted publicly.

The automatic workflow runs on Monday, Wednesday and Friday at
09:15 WAT (08:15 UTC), with at most three editorial model analyses
per run. Paid web search and Google Jobs are manual research tools.
The separate LinkedIn editorial workflow remains available on demand.

[Publication freshness, cost controls and commands](docs/publisher-freshness.md).

### Agentic AI Africa Editorial

An AI-assisted editorial system that generates
professional LinkedIn post drafts, original business
and technical commentary, and branded educational
infographics.

Generated content is delivered to a private Telegram
editorial review channel for human assessment before
manual publication on LinkedIn.

## Content Coverage

- Agentic AI and AI engineering
- Enterprise AI and intelligent workflow automation
- AI industry developments and research
- Emerging AI technologies and trends
- African and Nigerian AI ecosystems
- AI startups and innovation
- AI business, funding and investment
- AI governance, security and regulation
- Government and public-sector AI initiatives
- Commercial opportunities, tenders and partnerships
- AI jobs and careers
- Forward-deployed engineering opportunities
- AI training, courses and certifications
- AI grants, fellowships and scholarships
- AI creator tools
- Technical and professional capacity building

The categories describe editorial scope, not a guarantee that each
category is discovered or published every cycle. The automatic pipeline
currently uses four direct publisher feeds. Jobs, training, grants and
business opportunities require private review of availability, eligibility,
and deadlines. Optional paid discovery is initiated manually.

The intelligence system distinguishes free course access from free
certificates, paid examinations and scholarship-funded training.
Africa and remote-work eligibility information is included only
in relevant job messages.

## System Architecture

### Public Intelligence Workflow

```mermaid
flowchart TD
    A[Direct publisher RSS] --> B[RSS recency and relevance hints]
    B --> C[URL normalisation and duplicate checks]
    C --> D[Load original publisher article]
    D --> E{Original publication within 72 hours?}
    E -->|No or uncertain| X[Skip without model call]
    E -->|Yes| F[OpenAI classification and summary]
    F --> G[Structured output validation]
    G --> H{Editorial routing}
    H -->|Eligible news| I[Public Telegram]
    H -->|Requires review| J[Private Telegram review]
    H -->|Rejected or review unavailable| Z[Withhold]
    I --> K[Update SHA-256 history]
    J --> K
    K --> L[Merge history into GitHub]
    M[Optional web or Google Jobs research] --> N[Explicit manual private research]
```

Original-source verification happens before the editorial model call.
The workflow does not rely on Google News redirect links or job boards for
automatic public news. Ambiguous delivery outcomes are held for manual
checking rather than retried blindly.

### LinkedIn Editorial Workflow

```mermaid
flowchart TD
    A[RSS Sources] --> B[Evidence Cleaning and Link Checks]
    B --> C[OpenAI Responses API]
    D[Educational Topic Bank] --> C
    C --> E[Structured Editorial Output]
    E --> F[Evidence and Content Checks]
    F --> G[Article and Infographic Generation]
    G --> H[Private Telegram Editorial Review]
    H --> I[Human Verification and Approval]
    I --> J[Manual LinkedIn Publication]
```

The editorial workflow separates AI-assisted content
generation from final publication authority.

The human editor remains responsible for factual accuracy,
technical relevance, source references and suitability
for public publication.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| OpenAI API | Classification and editorial generation |
| OpenAI Responses API | Advanced editorial generation |
| Structured Outputs | Schema-constrained AI responses |
| Feedparser | RSS discovery |
| Python HTMLParser, JSON and urllib | Original publisher publication metadata and HTTPS requests |
| HTTPX | Publisher link checks and HTTP communication |
| Certifi | HTTPS certificate verification |
| Pillow | Branded infographic rendering |
| Python-dotenv | Local environment configuration |
| Asyncio | Asynchronous execution |
| Telegram Bot API | Public and private content delivery |
| SHA-256 | Persistent content fingerprints |
| Unittest | Automated testing |
| Git | Version control and history integration |
| GitHub Actions | Scheduled cloud automation |

No personal Telegram session, Gemini API, LinkedIn API,
LangChain, LangGraph or multi-agent framework is required
for the current implementation.

## Publication Freshness Policy

A recent RSS timestamp is a discovery hint, not proof of a recent article.
Before an automatic publication candidate reaches OpenAI, the system loads
its original publisher page over verified HTTPS and checks explicit
publication metadata such as `article:published_time`, Article JSON-LD
`datePublished`, or a semantic publication-time element.

Direct sources currently enabled for automatic news discovery:

| Publisher | Feed |
|---|---|
| TechCrunch | [AI feed](https://techcrunch.com/category/artificial-intelligence/feed/) |
| TechCabal | [Publisher feed](https://techcabal.com/feed/) |
| Disrupt Africa | [Publisher feed](https://disruptafrica.com/feed/) |
| Hugging Face | [Blog feed](https://huggingface.co/blog/feed.xml) |

| Condition | System behaviour |
|---|---|
| Supported original publication within the previous 72 hours | Eligible for editorial analysis |
| Publication older than 72 hours, or in the future | Rejected |
| Original publication date missing or invalid | Rejected |
| Old publication with a recent modification, RSS or discovery date | Rejected |
| Conflicting original dates or dated article URL | Rejected |
| Unavailable publisher, unexpected redirect or untrusted host | Skipped |
| Previously processed fingerprint | Skipped |

The displayed date is the publisher-reported original publication date
expressed in West Africa Time (WAT). The date is shown as plain text,
without a calendar icon. It is not the discovery date or the date an
underlying event occurred. Publisher-local dates may differ from WAT
around midnight.

The free `--verify-sources` diagnostic respects existing processing history.
It can return zero new candidates even when the feeds are healthy. The
wider `--feeds-only` diagnostic checks discovery feeds without establishing
original-source freshness and never publishes.

Original-date verification is conservative, not a guarantee of factual
accuracy. Some recent pages may omit or misstate publication metadata;
a newly published retrospective article may discuss old events. A
publisher-date check alone cannot establish that an opportunity is open,
that applicants are eligible, or that a job or training deadline is valid.
The model is instructed not to misrepresent recycled stories as new.

See [Publisher freshness](docs/publisher-freshness.md).

## Duplicate Detection and Persistent History

The public intelligence system uses multiple
content fingerprints.

### Exact URL Matching

Previously processed article URLs are represented
using SHA-256 identifiers.

### Canonical URL Matching

Recognised marketing and tracking parameters
are removed before generating a canonical fingerprint.

Examples include:

- UTM tracking parameters
- Facebook click identifiers
- Google advertising click identifiers
- Other recognised marketing identifiers
- URL fragments

Meaningful article IDs and query values are retained
to avoid merging distinct articles.

### Normalised Headline Matching

Article headlines are normalised to reduce differences
caused by capitalisation and punctuation.

### Cross-Publisher Headline Fingerprinting

Longer headlines are normalised using selected
stop words, editorial filler and common verb variants.

Substantive terms and numerical values are retained.

This helps identify some stories reported across
different publishers with equivalent or rearranged
headlines.

### Syndicated Summary Fingerprinting

Identical substantial RSS summaries can identify
some syndicated versions of the same article.

Short generic descriptions are not used for this
additional summary fingerprint.

### Persistent Processing History

The application stores processing identifiers in:

```text
processed_links.txt
```

Existing SHA-256 identifiers remain compatible with
the updated duplicate detection implementation.

Successfully delivered content is recorded after
Telegram confirms the request. An ambiguous send is held by fingerprint
to avoid blindly resending a message whose confirmation may have been lost.
A hold is not proof of successful delivery.

Rejected content is recorded using URL identifiers
without globally suppressing every article with
the same headline.

The history file is updated atomically to reduce
the risk of partially written data.

### Cloud History Persistence

GitHub Actions loads the latest available processing
history from the repository before publishing.

The workflow merges newly processed identifiers with
the latest remote history and retries a normal Git
push when conflicting remote changes occur.

Live publication is blocked when the required
history file is missing, empty or invalid.

The workflow prevents overlapping public intelligence
runs using a GitHub Actions concurrency group.

Duplicate prevention remains best-effort.

Different articles describing the same event may
not produce matching fingerprints.

Older stored hashes cannot always be converted into
newer story fingerprints without their original
headlines and summaries.

Unexpected termination after successful Telegram
delivery but before history persistence may also
result in repeated publication.

## AI Model Configuration

The application supports separate models for each
workflow.

| System | Environment variable |
|---|---|
| Public Telegram intelligence | `openai_model` |
| LinkedIn editorial system | `linkedin_model` |
| Optional local OpenAI web research | `web_search_model` |

Example configuration:

- Telegram intelligence: `gpt-4o-mini`
- LinkedIn editorial: `gpt-6.2-sol`

The public intelligence system uses a lightweight
model for frequent classification and summarisation.

The editorial system supports compatible advanced
models for original commentary and educational
content generation.

Model identifiers should be configured explicitly
according to availability within the OpenAI API account.

Model availability, pricing and capabilities may change.

## Project Structure

```text
Agentic AI Africa Intelligence/
│
├── .github/
│   └── workflows/
│       ├── agentic-ai.yml
│       └── linkedin-drafts.yml
│
├── prompts/
│   ├── ai_tracker.txt
│   └── linkedin_editor.txt
│
├── tests/
│   ├── test_bot.py
│   ├── test_freshness_dedupe.py
│   ├── test_google_jobs.py
│   ├── test_runtime_reliability.py
│   ├── test_source_freshness.py
│   └── test_web_discovery.py
│
├── docs/
│   ├── publisher-freshness.md
│   ├── google-jobs.md
│   └── runtime-reliability.md
│
├── script.py
├── source_freshness.py
├── web_discovery.py
├── google_jobs.py
├── evaluate_editor.py
├── review_base.py
├── linkedin_drafts.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── processed_links.txt
├── linkedin_history.json
│
├── drafts/
│   └── generated-draft-folder/
│       ├── post.txt
│       ├── comment.txt
│       ├── review.txt
│       ├── graphic.png
│       └── meta.json
│
├── .env
└── .venv/
```

The application creates local draft folders and
processing history automatically.

The `.env` file, `.venv` directory, unpublished
drafts and private editorial history must not
be committed to GitHub.

## Local Setup

Python 3.12 is used for the documented local
environment and GitHub Actions workflows.

### 1. Clone the Repository

```bash
git clone https://github.com/akpevwe4ever/agentic-ai-africa.git
```

```bash
cd agentic-ai-africa
```

For an existing local project already connected to
GitHub, cloning is not necessary.

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
```

Activate on macOS or Linux:

```bash
source .venv/bin/activate
```

Activate on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Create the environment only if one does not
already exist.

### 3. Install Dependencies

```bash
python3 -m pip install -r requirements.txt
```

If required by the local editorial environment:

```bash
python3 -m pip install "Pillow>=10.1,<13" "httpx[socks]>=0.27,<1"
```

Check package compatibility:

```bash
python3 -m pip check
```

### 4. Configure Environment Variables

Create a local `.env` file.

```dotenv
telegram_bot_token=YOUR_BOT_TOKEN
telegram_channel_username=@YOUR_PUBLIC_CHANNEL

openai_api_key=YOUR_OPENAI_API_KEY
openai_model=gpt-4o-mini

max_items_per_run=3

telegram_review_channel=

linkedin_review_chat_id=YOUR_PRIVATE_CHANNEL_ID
linkedin_model=gpt-6.2-sol
```

Replace the placeholders with the relevant configuration.

The Telegram bot must have permission to post
messages and documents in the configured channels.

Never expose or commit actual API credentials.

## Telegram Intelligence System

Application: `script.py`. Editorial prompt: `prompts/ai_tracker.txt`.

### Run Python Syntax Validation

```bash
python3 -m py_compile script.py source_freshness.py web_discovery.py google_jobs.py
```

### Run Offline Tests

```bash
python3 -m unittest discover -s tests -v
```

The public intelligence suite contains 109 offline tests. The tests mock
live services and do not make OpenAI, SerpApi or Telegram requests.

### Verify Original Publisher Dates (Free)

```bash
python3 script.py --verify-sources
```

This diagnostic checks direct feeds, deduplication and original publisher
publication metadata. It prints eligible new candidates with their source
dates and links. It makes no OpenAI or SerpApi calls, writes no processing
history and sends no Telegram messages.

To inspect the wider discovery feeds for connectivity only:

```bash
python3 script.py --feeds-only
```

These RSS findings are unverified discovery candidates, not ready-to-publish
articles.

### Test Telegram Connectivity

```bash
python3 script.py --test-review
```

Sends a test message to the configured private review channel without a
model call. The separate `--test` command sends a single public-channel
connectivity message; use it only intentionally.

### Preview Intelligence Summaries

```bash
python3 script.py --dry-run
```

Analyses up to three eligible new candidates, respecting the existing
processing history. No Telegram messages or history writes occur.
OpenAI API charges may apply.

### Preview Privately on Telegram

```bash
python3 script.py --review-preview
```

Analyses up to three eligible new candidates and sends the previews only to
the validated private review channel. OpenAI API charges may apply. The
processing history is not modified.

### Run One Processing Cycle

```bash
python3 script.py --once
```

An intentional live run verifies original publisher dates, checks duplicates,
analyses eligible content, publishes accepted news or sends private review
items, and updates local history. The local analysis cap is configured by
`max_items_per_run`; the GitHub Actions workflow enforces three.

Running `python3 script.py` without a mode now prints usage guidance and
exits; continuous local polling is disabled. Avoid a live local publisher
while GitHub Actions is publishing, because separate histories can cause
duplicate delivery.

## Public Intelligence Editorial Review

Configure `telegram_review_channel` with a separate, validated private
Telegram channel. Job, training, grant/fellowship and business-opportunity
categories require private review and are held if the review destination
is unavailable. Optional web-research candidates also require private
review. Funding/investment news, AI governance and public-sector AI
developments are routed privately when a valid review channel is configured.

Other eligible news can be published automatically. A private message is
not public approval; the editor must independently verify facts,
eligibility, deadlines, and application links before sharing.

The local review destination can fall back to `linkedin_review_chat_id`.
The review channel must be distinct from the public channel. Live private
review delivery is recorded as processed; preview and connectivity tests
do not modify history.

## LinkedIn Editorial System

Application:

```text
linkedin_drafts.py
```

Shared implementation:

```text
review_base.py
```

Editorial prompt:

```text
prompts/linkedin_editor.txt
```

The editorial system produces AI-assisted professional
content for the Agentic AI Africa LinkedIn company page.

It does not automatically publish to LinkedIn.

### Monday Edition — Enterprise AI and Engineering

- Enterprise AI implementation
- Agentic systems and intelligent workflows
- LLM applications
- RAG and knowledge retrieval
- Agent orchestration
- ERP and CRM integration
- AI evaluation and observability
- Security and human oversight
- Data engineering and infrastructure
- Technical capacity building

### Friday Edition — Industry and Business Intelligence

- Global and African AI startups
- Nigerian AI ecosystem developments
- AI investment and business models
- Commercial adoption
- Industry economics
- Emerging technologies
- Enterprise procurement
- Government and institutional AI adoption
- AI governance and professional development

### Editorial Generation Modes

| Mode | Description |
|---|---|
| News | Original commentary supported by supplied publisher evidence |
| Education | AI-assisted commentary based on an editorial topic |
| Skip | Withhold content when a suitable output cannot be generated |

Educational content is generated using a topic bank
covering enterprise AI, engineering and business
applications.

Python validates the returned structure, formats the
article, processes references and renders a branded
infographic.

### Offline Editorial Tests

```bash
python3 -m py_compile linkedin_drafts.py review_base.py
```

```bash
python3 linkedin_drafts.py --self-test
```

Checks editorial formatting, educational and
news-based content, source evidence and
infographic generation.

No OpenAI or Telegram requests are made.

### Discover the Private Telegram Channel

```bash
python3 linkedin_drafts.py --discover
```

The bot must receive a channel-post update for
the channel to appear in discovery results.

### Test Private Telegram Connectivity

```bash
python3 linkedin_drafts.py --test
```

Sends sample content and a test graphic to the
private review channel without OpenAI generation.

### Inspect Publisher Links

```bash
python3 linkedin_drafts.py --check-links
```

Checks publisher URL accessibility.

An accessible URL does not independently
establish the accuracy of the article.

### Inspect RSS Evidence

```bash
python3 linkedin_drafts.py --evidence
```

Displays available publisher references and
cleaned RSS evidence without AI generation.

### Generate Monday Preview

```bash
python3 linkedin_drafts.py --preview --edition monday
```

### Generate Friday Preview

```bash
python3 linkedin_drafts.py --preview --edition friday
```

### Generate Educational Content

```bash
python3 linkedin_drafts.py --preview --edition friday --education-only
```

Educational mode generates an original draft
using the editorial topic bank rather than
requiring a current news story.

Preview generation may incur OpenAI API charges.

No public LinkedIn or Telegram publication
occurs in preview mode.

### Open the Newest Draft Folder

For macOS:

```bash
LATEST_DRAFT="$(ls -1d drafts/20*/ | sort -r | head -n 1)"

echo "$LATEST_DRAFT"

open "$LATEST_DRAFT"
```

This assumes that at least one draft folder exists.

Alternatively, open the exact folder printed after
successful preview generation.

### Draft Output Files

| File | Purpose |
|---|---|
| post.txt | Formatted LinkedIn post |
| graphic.png | Branded infographic |
| comment.txt | Source references when applicable |
| review.txt | Private editorial and evidence notes |
| meta.json | Duplicate tracking metadata |

The standard infographic is rendered locally
using Pillow at 1200 x 1200 pixels.

### Replay a Saved AI Response

```bash
python3 linkedin_drafts.py --replay
```

Reprocesses the latest compatible saved AI response
without another OpenAI generation request.

Replay does not generate new information.

### Deliver a Saved Preview

```bash
python3 linkedin_drafts.py --send-preview "$LATEST_DRAFT"
```

The variable must identify a valid saved
preview directory.

The article and infographic are delivered to
the private editorial channel.

No new OpenAI generation request is made.

### Generate and Deliver Directly

Monday edition:

```bash
python3 linkedin_drafts.py --edition monday
```

Friday edition:

```bash
python3 linkedin_drafts.py --edition friday
```

The application generates and delivers content
for private editorial review.

LinkedIn publication remains manual.

## Human-in-the-Loop Editorial Workflow

```mermaid
flowchart LR
    A[AI Draft] --> B[Human Review]
    B --> C{Suitable?}
    C -->|Yes| D[Manual Publication]
    C -->|Revise| E[Correct and Verify]
    E --> B
    C -->|No| F[Reject Draft]
```

The editorial process includes:

1. Collect available source evidence.
2. Generate original AI-assisted commentary.
3. Validate structured output.
4. Render a branded infographic.
5. Deliver privately to Telegram.
6. Review the article and its visual.
7. Verify the original references.
8. Correct factual or editorial issues.
9. Approve the final content.
10. Publish manually on LinkedIn.

For news-based articles, verify factual claims
against the original publishers.

For educational articles, verify technical
accuracy using suitable authoritative resources.

Private delivery does not constitute public approval
or LinkedIn publication.

## GitHub Actions Deployment

Both applications support scheduled cloud
execution without requiring the local computer
to remain switched on.

### Repository Secrets

Configure under:

Settings → Secrets and variables → Actions → Secrets

| Secret | Purpose |
|---|---|
| TELEGRAM_BOT_TOKEN | Telegram bot authentication |
| OPENAI_API_KEY | OpenAI API authentication |
| LINKEDIN_REVIEW_CHAT_ID | Private editorial destination |
| TELEGRAM_REVIEW_CHAT_ID | Optional private intelligence review destination; falls back to the LinkedIn review secret when configured |

Never include actual credentials in workflow
source code or public repository files.

### Repository Variables

| Variable | Purpose |
|---|---|
| TELEGRAM_CHANNEL_USERNAME | Public Telegram destination |
| TELEGRAM_REVIEW_CHANNEL | Optional intelligence review destination |
| OPENAI_MODEL | Public intelligence model |
| LINKEDIN_MODEL | Editorial model, when mapped in its workflow |
| ENABLE_SCHEDULE | Enable public intelligence scheduling |
| ENABLE_LINKEDIN_DRAFTS | Separate editorial scheduling; keep false unless deliberately enabling paid draft generation |
| ENABLE_WEB_SEARCH / ENABLE_GOOGLE_JOBS | Legacy optional discovery switches; keep false. No longer used by the public workflow |

The editorial workflow can configure its own model
using the following environment mapping:

```yaml
linkedin_model: ${{ vars.LINKEDIN_MODEL }}
```

The selected identifier must be available to the
configured OpenAI API account.

## Public Intelligence Automation

Workflow: `.github/workflows/agentic-ai.yml`.

```yaml
cron: '15 8 * * 1,3,5'
```

| Day | Target time (Nigeria — WAT, UTC+1) |
|---|---|
| Monday | 9:15 AM |
| Wednesday | 9:15 AM |
| Friday | 9:15 AM |

Each scheduled run performs one publisher-verified news cycle with at most
three AI editorial analyses. No paid OpenAI web search or SerpApi discovery
is performed by this workflow, even on a manual publish run. GitHub's
schedule is a target, not a guaranteed delivery time. There may be no posts
if no suitable new article passes the checks.

### Manual Workflow Modes

| Mode | Behaviour | Paid AI requests |
|---|---|---|
| `offline` (default) | Syntax checks and offline regression tests | No |
| `telegram-test` | One private Telegram connectivity test | No |
| `preview` | Original publisher-date check; logs counts, no publication/history writes | No |
| `publish` | Tests, history validation and one live publisher-verified cycle | Up to 3 |

During live execution, the workflow checks out the latest default branch,
installs dependencies, runs tests, validates existing hash-only history,
verifies original publisher dates, analyses eligible new items, and routes
accepted messages. It merges newly recorded IDs into remote history without
force-pushing. Missing or invalid history blocks live publication.

### Enable or Pause Scheduling

Under GitHub Settings → Secrets and variables → Actions → Variables, set
`ENABLE_SCHEDULE=true` only after successful validation. Set it to
`false` to pause automatic runs. This does not prevent intentional manual
publish runs.

Keep `ENABLE_WEB_SEARCH=false`, `ENABLE_GOOGLE_JOBS=false` and
`ENABLE_LINKEDIN_DRAFTS=false` when conserving credits. The commercial
platform is not connected to this publisher.

## LinkedIn Editorial Automation

Workflow:

```text
.github/workflows/linkedin-drafts.yml
```

Schedule:

```yaml
cron: '30 6 * * 1,5'
```

| Day | Time in Nigeria | Edition |
|---|---|---|
| Monday | 7:30 AM WAT | Enterprise AI and engineering |
| Friday | 7:30 AM WAT | AI industry and business intelligence |

Manual execution modes:

| Mode | Purpose |
|---|---|
| offline | Run editorial validation tests |
| draft | Generate and deliver private editorial content |

The editorial workflow maintains a separate
duplicate history.

The separate editorial schedule is opt-in. It is currently intended to remain paused for cost control. To deliberately re-enable scheduled paid draft generation:

```text
ENABLE_LINKEDIN_DRAFTS=true
```

Pause scheduling:

```text
ENABLE_LINKEDIN_DRAFTS=false
```

GitHub scheduling is subject to service availability,
usage limits and scheduling delays.

## Git Version Control

The project is managed using Git and GitHub.

Local development, testing and documentation changes
can be committed and pushed from the terminal or VS Code.

### Check Repository Status

```bash
git status
```

### Retrieve Remote Changes

```bash
git fetch origin
```

```bash
git merge --ff-only origin/main
```

Review local changes before merging.

Do not overwrite an existing processing history
with a stale local copy.

### Stage Selected Files

```bash
git add script.py
git add tests/test_freshness_dedupe.py
```

Stage only the files intended for publication.

### Inspect Staged Changes

```bash
git diff --cached --name-only
```

### Commit Changes

```bash
git commit -m "Describe the project improvement"
```

### Push Changes

```bash
git push origin main
```

Never force-push over the automated processing history.

Keep local `.env` files, virtual environments,
private drafts and unpublished editorial history
outside version control.

## Automated Testing

The project uses Python's `unittest` framework.

### Public Intelligence Test Suite

| Test file | Coverage |
|---|---|
| test_bot.py | Core application, message formatting and delivery |
| test_freshness_dedupe.py | RSS publication hints and persistent duplicate detection |
| test_source_freshness.py | Original publisher metadata, stale-date rejection, no-spend paths and schedule |
| test_web_discovery.py | Optional private web research, validation, and review routing |
| test_google_jobs.py | Optional job discovery, result quality and private routing |
| test_runtime_reliability.py | Throttling, retry control, uncertain delivery and history protection |

The unified suite contains 109 offline tests, covering the 72-hour freshness
boundary, original vs modification dates, stale/future/missing/conflicting
metadata, untrusted redirects, canonical URL checks, duplicate fingerprints,
strict response schemas, HTML-safe Telegram formatting, plain-text source
dates, explicit deadlines, geographic eligibility, private-only opportunity
routing, bounded provider calls and ambiguous-delivery holds.

The separate editorial system includes offline self-tests for content,
evidence and infographic generation.

### Demonstrated Development Milestones

The project has demonstrated:

- Local RSS ingestion and filtering
- OpenAI API integration
- Telegram public intelligence delivery
- Private Telegram editorial delivery
- Branded infographic generation
- Human-reviewed LinkedIn publication
- GitHub Actions execution
- Persistent processing history
- Git version control and remote code deployment
- Local virtual environment recreation
- Automated regression testing

The 108-test publisher-freshness update passed locally on 1 January 2027.
A read-only live diagnostic on that date found eight RSS candidates and
accepted five after publisher-date checks: two publisher requests were
unavailable and one dated URL conflicted with publication metadata.
The 109-test suite additionally checks that Telegram's publication date
is displayed without a calendar emoji. Earlier editorial self-tests also passed.

These results demonstrate tested functionality
under the evaluated conditions.

They do not establish guaranteed reliability,
complete factual accuracy or production-grade
enterprise readiness.

## Example Editorial Application

### Enterprise AI Approval Controls

An example educational publication explores
human approval controls for enterprise AI agents.

Discussion areas include:

- Classifying agent actions according to risk
- Binding approval to the specific transaction
- Monitoring human review workflows
- Preventing unauthorised execution
- Reviewing hypothetical enterprise use cases

The generated draft and infographic were delivered
to the private editorial channel.

The content was subsequently reviewed against
relevant OWASP technical guidance before manual
LinkedIn publication.

This demonstrates the integration of AI-assisted
generation and human editorial oversight.

## Cost Management

Automatic Telegram cycles are limited to three scheduled runs weekly, with
at most three editorial AI analyses in each run:

| Metric | Scheduled maximum |
|---|---:|
| Runs per week | 3 |
| Analyses per run | 3 |
| Analyses per week | 9 |
| Analyses in a calendar month with 12–14 scheduled runs | 36–42 |
| Paid OpenAI web-search requests in the public workflow | 0 |
| SerpApi requests in the public workflow | 0 |

These are request limits, not a monetary spending guarantee. Actual usage
depends on token consumption, model pricing, successful execution, and new
eligible articles. Manual publication, optional research, previews and
separate LinkedIn generation are additional to the scheduled maximum.
Invalid or withheld model responses can still incur charges.

Original-source date checks, relevance filtering and duplicate checks
precede paid editorial analysis. Offline unit tests, `--verify-sources`,
`--feeds-only`, Telegram connectivity tests, saved editorial response replay
and local infographic rendering do not incur OpenAI generation charges.

Monitor [OpenAI API usage](https://platform.openai.com/usage) and review the
provider's billing settings and budgets. API billing is separate from
ChatGPT subscriptions. Leave optional paid research and automatic LinkedIn
draft generation disabled unless needed.

## Security and Responsible AI

The repository must not contain:

```text
.env
.env.local
venv/
.venv/
drafts/
linkedin_history.json
*.session
*.log
*.tmp
*.bak
__pycache__/
```

Public processing history should contain only
SHA-256 identifiers.

Implemented safeguards include:

- Environment-based credential management
- HTTPS certificate verification
- Bounded RSS response sizes
- Configured RSS source lists
- Structured AI responses
- URL validation
- Original publisher publication metadata checks before model calls
- Bounded allowlisted publisher requests and redirect validation
- Persistent duplicate detection
- Atomic local history replacement
- Cloud history merging and push retries
- Public workflow concurrency control
- Bounded read-only Telegram retries, uncertain-delivery holds, and no automatic message-send retry
- Supporting excerpt checks
- Private editorial review
- Disabled automatic OpenAI retries

Prompt injection protections remain partial
and require continued evaluation.

Never publish API credentials, bot tokens,
private channel IDs, unpublished drafts or
confidential client information.

Use GitHub account security controls,
including two-factor authentication and
available secret scanning and push protection.

If a credential is exposed, revoke or rotate it.

Adding a file to `.gitignore` does not remove
its contents from earlier Git commits.

## Data Quality and Limitations

- The public intelligence system uses direct-publisher RSS summaries
  for editorial content and original publisher metadata for date checks.

- The 72-hour rule uses original publisher-supplied metadata rather than
  the RSS date. Metadata can still be missing or incorrect.

- Undated, stale, conflicting or inaccessible articles are excluded,
  which reduces coverage. Some legitimate content can be missed; zero posts
  in a cycle is preferable to unreliable publication.

- A recent article can report an older event or an expired opportunity.
  Date verification does not constitute full-article fact-checking.

- The editorial system checks supplied source
  evidence but does not independently verify
  the full contents of every article.

- URL accessibility does not establish factual
  accuracy or publisher authenticity.

- Structured outputs reduce formatting errors
  but cannot eliminate hallucinations.

- Duplicate fingerprints reduce repetition
  but do not provide complete semantic
  duplicate detection.

- Different wording may prevent equivalent
  stories from matching.

- Some distinct stories may share similar
  fingerprints and therefore be excluded.

- Older history identifiers cannot always detect
  newly normalised versions of existing stories.

- Unexpected failures after successful delivery
  may cause repeated publication if the new
  history was not saved.

- Concurrent local and cloud publishers can
  maintain different processing histories.

- RSS providers may apply access restrictions,
  network failures or HTTP 429 rate limits.

- Application deadlines, eligibility, regulatory
  claims and commercial opportunities require
  verification with their original providers.

- No fully autonomous LinkedIn publishing
  system is implemented.

- No comprehensive article database, subscriber
  dashboard or guaranteed uptime is provided.

- The project remains under active development.

The platform provides informational and educational
content rather than financial, investment or legal
recommendations.

Publisher terms and content rights should be
reviewed before commercial distribution.

## Future Development

### Intelligence and Data Engineering

- Expanded African and international source coverage
- Persistent intelligence database
- Source credibility assessment
- Full-article evidence verification
- Improved semantic duplicate detection
- Deadline-aware opportunity monitoring
- Multi-source trend analysis
- RSS rate-limit management
- Improved delivery recovery mechanisms

### Agentic AI and Workflow Engineering

- Evaluation of LangGraph-based orchestration
- Stateful AI workflows
- Explicit approval and escalation mechanisms
- Workflow observability
- Improved automated evaluation
- Stronger prompt injection safeguards
- More robust evidence validation

### Enterprise Applications

- Executive intelligence briefings
- Industry monitoring dashboards
- Reviewed professional newsletters
- Subscriber and enterprise access controls
- Enterprise document intelligence
- Integration with business information systems

These areas represent future development objectives and are not claimed
as implemented functionality. The separate private commercial platform is
on hold; current development focuses on the public portfolio and reliable
Telegram intelligence.

## About Agentic AI Africa

Agentic AI Africa is an African-focused artificial
intelligence, technology consulting and technical
capacity-building initiative.

Our mission is to support businesses, developers,
professionals and institutions in understanding,
adopting and building practical AI solutions.

Our focus areas include:

- Enterprise AI and agentic systems
- Technology consulting and data engineering
- Applied AI engineering
- Technical capacity building
- AI industry intelligence

The Agentic AI Africa Intelligence platform represents
an early step in our broader initiative to develop
practical AI-powered applications, strengthen technical
capabilities and support responsible enterprise AI adoption.

**Enterprise AI • Agentic Systems • Capacity Building**

**African-focused. Globally connected.**

### Official Channels

- Telegram: https://t.me/AgenticAIAfrica
- LinkedIn: https://www.linkedin.com/company/agenticaiafrica/

## Optional Live Web Research (Manual Editorial Review)

Optional OpenAI-powered web discovery remains available for AI engineering,
African AI developments, jobs, training, grants and related opportunities.
The public GitHub Actions workflow does not invoke it. Discovery uses
curated source allowlists, consulted-URL checks, bounded requests and
editorial review.

| Source | Freshness policy | Distribution |
|---|---|---|
| Automatic direct-publisher RSS | Original article metadata within 72 hours, not RSS timestamp alone | Editorial routing |
| Manual web news and engineering | Today or preceding two calendar days, source-reported | Private review |
| Manual web jobs | Employer's original Greenhouse publication within seven calendar days | Private review |
| Manual web training and opportunities | Source-reported publication within seven calendar days and reported availability | Private review |

An expired explicit deadline is rejected. Unknown deadlines are not
inferred. Web-search evidence is not a guarantee of accuracy, eligibility
or continued availability; an editor must verify the original sources.

Optional paid local research commands:

```bash
python3 script.py --dry-run --web-search --web-only --web-topic agentic_ai
python3 script.py --dry-run --web-search --web-only --web-topic job
python3 script.py --review-preview --web-search --web-only --web-topic agentic_ai
```

The first two commands print local previews; the third sends a private
editorial preview. They may incur OpenAI API charges and do not modify
processing history. The default scheduled workflow and its free `preview`
mode never run these commands.

Web discovery has a bounded Responses request and tool-call budget.
Availability, eligibility and original job publication dates are checked
conservatively; Greenhouse verification is limited to supported employer
records. Other web findings need independent source review. Set
`web_search_model` locally if deliberately using the feature. No web
candidate is automatically posted to the public channel.

## Google Jobs Discovery

Optional Google Jobs integration through SerpApi provides manual career
research beyond direct-publisher RSS news. The public workflow does not
invoke it.

Features include career-focused query categories, search-index age filtering,
employer and application-link consistency screening, optional private
Telegram review, and retained scheduled-mode duplicate controls for a
possible future integration. Manual runs consume SerpApi quota; standard
manual previews do not persist candidate or slot hashes.

Original publication dates, application availability and geographic
eligibility require independent verification. Research leads are not
automatically published. See [Google Jobs documentation](docs/google-jobs.md).

## Further Documentation

- [Publisher freshness and reduced-cost schedule](docs/publisher-freshness.md)
- [Runtime reliability and delivery failure handling](docs/runtime-reliability.md)
- [Manual Google Jobs research](docs/google-jobs.md)
