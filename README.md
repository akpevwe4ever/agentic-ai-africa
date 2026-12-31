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
| Article freshness | Maximum 72 hours |
| Automated intelligence tests | 26 offline tests |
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
- Publication freshness filtering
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

- Continuous industry monitoring
- Timely and relevant information discovery
- Concise intelligence summaries
- Reduced repetitive news publication
- Professional technical and educational content
- Structured human editorial review
- Improved information accessibility for African audiences

## Platform Components

The platform consists of two complementary systems.

### Agentic AI Africa Intelligence

An automated intelligence and opportunity monitoring system
that collects recent RSS updates, classifies relevant
information, generates concise summaries and publishes
curated updates through the official Telegram Bot API.

The system prioritises articles published within the
previous 72 hours and maintains persistent processing
history to reduce duplicate publication.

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

The intelligence system distinguishes free course access
from free certificates, paid examinations and
scholarship-funded training.

Africa and remote-work eligibility checks appear only
in relevant job posts.

## System Architecture

### Public Intelligence Workflow

```mermaid
flowchart TD
    A[RSS Sources] --> B[72-Hour Publication Filter]
    B --> C[Keyword and Relevance Filtering]
    C --> D[URL Normalisation]
    D --> E[Persistent Duplicate Detection]
    E --> F[OpenAI Classification and Summarisation]
    F --> G[Structured Output Validation]
    G --> H{Publication Routing}
    H --> I[Public Telegram Channel]
    H --> J[Optional Private Review]
    I --> K[Update SHA-256 History]
    J --> K
    K --> L[Persist History to GitHub]
```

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
| Feedparser | RSS processing |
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

The public intelligence system applies a maximum article
age of 72 hours.

| Condition | System behaviour |
|---|---|
| Publication within the past 72 hours | Eligible for further processing |
| Publication older than 72 hours | Rejected |
| Missing publication date | Rejected |
| Future publication date | Rejected |
| Old publication with a recent update | Rejected based on original publication date |
| Updated date without an original publication date | Rejected |
| Previously processed article | Skipped when a stored fingerprint matches |

Google News discovery queries use the `when:3d` filter.

Direct RSS feeds are additionally filtered using their
reported publication timestamps.

The newest eligible articles within each feed are
prioritised while maintaining topic rotation across
the monitored content categories.

The freshness policy applies to news, jobs, training,
commercial opportunities, grants and other public
intelligence categories.

The three-day limit concerns the reported publication
date. It does not independently establish the accuracy
of the publisher's metadata, the date an event occurred
or the expiry date of an opportunity.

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
Telegram confirms the request.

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
│   └── test_freshness_dedupe.py
│
├── script.py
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

max_items_per_run=5

telegram_review_channel=

linkedin_review_chat_id=YOUR_PRIVATE_CHANNEL_ID
linkedin_model=gpt-6.2-sol
```

Replace the placeholders with the relevant configuration.

The Telegram bot must have permission to post
messages and documents in the configured channels.

Never expose or commit actual API credentials.

## Telegram Intelligence System

Application:

```text
script.py
```

Editorial prompt:

```text
prompts/ai_tracker.txt
```

### Run Python Syntax Validation

```bash
python3 -m py_compile script.py
```

### Run Offline Tests

```bash
python3 -m unittest discover -s tests -v
```

The current public intelligence test suite contains
26 offline tests.

No live OpenAI or Telegram API calls are required
for these tests.

### Check RSS Feeds

```bash
python3 script.py --feeds-only
```

Checks RSS availability, publication freshness,
relevance filtering and persistent duplicate history.

Displays a limited number of eligible candidate
headlines.

No OpenAI generation or Telegram publication occurs.

### Test Telegram Connectivity

```bash
python3 script.py --test
```

Sends a test message to the configured public channel.

No OpenAI generation request is made.

### Preview Intelligence Summaries

```bash
python3 script.py --dry-run
```

Analyses up to three eligible candidates while
respecting existing processing history.

The preview does not publish to Telegram or
modify persistent processing history.

OpenAI API charges may apply.

### Run One Processing Cycle

```bash
python3 script.py --once
```

Collects RSS updates, applies publication freshness
and duplicate checks, classifies relevant content,
publishes accepted items and updates local history.

The example configuration allows a maximum of
five AI analyses per cycle.

Five analyses do not guarantee five published posts.

### Run Continuously

```bash
python3 script.py
```

Runs a processing cycle and waits 30 minutes
after each completed cycle.

Press Ctrl+C to stop.

Avoid running a live local publisher at the
same time as the GitHub Actions publisher.

Separate local and cloud execution can lead
to duplicate publication.

## Optional Public Intelligence Review

Configure `telegram_review_channel` with a separate
private Telegram channel if selected categories
require human review.

Review categories include:

- Jobs
- Training
- Grants and fellowships
- Business opportunities
- Funding and investment news
- AI governance
- Public-sector AI developments

Other accepted content continues to publish
automatically.

Leave the optional review destination blank
if automatic public publication is preferred.

This setting is separate from
`linkedin_review_chat_id`.

Private review delivery is recorded as processed.

Manual review and subsequent public sharing
remain the responsibility of the editor.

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
| ENABLE_LINKEDIN_DRAFTS | Enable editorial scheduling |

The editorial workflow can configure its own model
using the following environment mapping:

```yaml
linkedin_model: ${{ vars.LINKEDIN_MODEL }}
```

The selected identifier must be available to the
configured OpenAI API account.

## Public Intelligence Automation

Workflow:

```text
.github/workflows/agentic-ai.yml
```

Schedule:

```yaml
cron: '7,37 * * * *'
```

The workflow is scheduled twice per hour.

Each run performs one RSS processing cycle.

### Manual Workflow Modes

| Mode | Behaviour |
|---|---|
| offline | Syntax checks and offline tests only |
| publish | Tests, history validation and one live RSS publishing cycle |

The default manual mode is `offline`.

Use the offline mode to validate code changes
before executing live publication.

During scheduled execution, the workflow:

1. Checks out the latest default branch.
2. Configures Python.
3. Installs dependencies.
4. Runs offline tests.
5. Validates existing processing history.
6. Executes one RSS cycle.
7. Merges new processing IDs with remote history.
8. Persists the merged identifiers to GitHub.

The history commit requires compatible repository
write permissions.

### Enable Scheduling

```text
ENABLE_SCHEDULE=true
```

### Pause Scheduling

```text
ENABLE_SCHEDULE=false
```

Pausing scheduled execution does not prevent an
explicit manually requested publish run.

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

Enable scheduling:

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
| test_bot.py | Core application and delivery behaviour |
| test_freshness_dedupe.py | Publication freshness and duplicate detection |

The public intelligence test suite contains
26 offline tests.

Testing covers:

- Freshness boundary at exactly 72 hours
- Rejection of stale and future-dated articles
- Missing publication timestamps
- Separation of publication and update timestamps
- URL tracking parameter normalisation
- Compatibility with existing history hashes
- Exact headline and cross-publisher fingerprints
- Preservation of distinct entities and amounts
- Syndicated summary detection
- Persistent hash-only history
- Duplicate prevention across processing cycles
- Failed delivery handling
- Optional private review routing
- Content relevance and keyword boundaries
- Structured LLM response validation
- Telegram HTML escaping
- Job-specific location formatting

The editorial system also includes independent
offline self-tests covering content, evidence
and infographic generation.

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

The 26 public intelligence tests passed during
local testing on 30 December 2026.

The editorial self-tests also passed.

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

The public intelligence workflow uses a configurable
maximum number of AI analyses per cycle.

With five analyses per cycle and 48 scheduled
cycles per full day, the theoretical maximum is:

- 240 candidate analyses per day
- 7,200 candidate analyses over 30 days

Actual usage depends on available new content,
duplicate filtering and successful execution.

Publication freshness and duplicate checks occur
before AI classification to reduce repeated
generation requests.

The LinkedIn editorial workflow is scheduled
twice weekly.

Offline tests, saved response replay, local
infographic rendering and saved preview delivery
do not require additional OpenAI generation requests.

Failed or withheld generations may still incur charges.

Monitor OpenAI API usage:

https://platform.openai.com/usage

API billing is separate from ChatGPT
subscriptions and GitHub hosting.

Configure appropriate budgets and alerts.

Application-level limits do not guarantee
a fixed monetary spending limit.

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
- Publication timestamp filtering
- Persistent duplicate detection
- Atomic local history replacement
- Cloud history merging and push retries
- Public workflow concurrency control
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

- The public intelligence system primarily analyses
  RSS summaries and discovery feeds.

- The 72-hour rule relies on publisher-supplied
  publication metadata.

- Undated articles are intentionally excluded,
  which can reduce coverage of legitimate content.

- A recent article can report an older event or
  an expired opportunity.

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

These areas represent future development objectives
and are not claimed as implemented functionality.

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
## Optional live web research (editorial review)

Agentic AI Africa Intelligence uses a hybrid discovery pipeline: RSS monitoring
continues unchanged, with optional OpenAI-powered web research for AI engineering,
African AI developments, jobs, training, grants and related opportunities.
The web module uses curated source allowlists, consulted-URL checks, bounded
requests, a shared editorial analysis cap and the existing persistent history.

| Source | Freshness policy | Distribution |
|---|---|---|
| RSS | Original feed publication timestamp within 72 hours | Existing editorial rules |
| Web news and engineering | Today or preceding two calendar days (publication date reported by source) | Private review |
| Web jobs | Employer's original Greenhouse publication date no more than seven calendar days old | Private review |
| Web training and opportunities | Source-reported publication date no more than seven calendar days old, with reported availability | Private review |

An expired explicit deadline is rejected. Unknown deadlines are not inferred.
The date of discovery, page update, or RSS syndication is not proof of the
original posting date. Web discovery is not a guarantee of accuracy, employer
eligibility or continued availability. Job verification in this version is
limited to Greenhouse employer records. Other web research is model-reported
evidence requiring source review. No automated LinkedIn publication is performed.

### Local validation and previews

```bash
python -m pip install -r requirements.txt
python -m py_compile script.py web_discovery.py
python -m unittest discover -s tests -v
python script.py --feeds-only
python script.py --dry-run --web-search --web-only --web-topic agentic_ai
python script.py --dry-run --web-search --web-only --web-topic job
```

Offline tests do not use API credits. Live previews use OpenAI credits but send
no Telegram messages and do not update processing history. To test private
delivery without modifying history:

```bash
python script.py --test-review
python script.py --review-preview --web-search --web-only --web-topic agentic_ai
```

`--test` sends a single public connectivity test. Review destinations must be
separate private Telegram channels. New web candidates always require private
review; opportunities are held when no usable private destination is configured.
If optional web discovery fails, RSS continues. Failed private deliveries are not
recorded as delivered. Successful scheduled review deliveries share the same
persistent duplicate history as public messages; manual approval/publication
is not an automatic subsequent step.

### GitHub Actions configuration

| Setting | Type | Purpose |
|---|---|---|
| OPENAI_API_KEY | Secret | OpenAI authentication |
| TELEGRAM_BOT_TOKEN | Secret | Bot authentication |
| TELEGRAM_REVIEW_CHAT_ID | Secret | Private editorial review destination (falls back to LINKEDIN_REVIEW_CHAT_ID if configured) |
| TELEGRAM_CHANNEL_USERNAME | Variable | Public Telegram destination |
| OPENAI_MODEL | Variable | Editorial classifier |
| WEB_SEARCH_MODEL | Variable | Research model; defaults to gpt-6.2-sol |
| ENABLE_WEB_SEARCH | Variable | Optional live web discovery, disabled unless exactly true |
| ENABLE_SCHEDULE | Variable | Existing scheduled RSS publication control |

The scheduled RSS cycle remains twice hourly. Opt-in web research is scheduled
at minute 07 only (one rotating topic per invocation), and manual publish runs
may also search if enabled. Per invocation, web discovery is limited to one
Responses request, four built-in tool calls, up to eight discovery candidates, at most three accepted records and at most four employer API checks, a
bounded timeout and the existing shared editorial analysis limit. These are
request controls, not a guarantee of monetary cost. Manual offline mode does
not make AI or Telegram calls; manual preview is paid and writes no history or
messages. Candidate content from the preview is not emitted into public workflow
logs. Use local previews to inspect details.

The public repository contains implementation code and hash-only processing
history. Keep credentials, private review artifacts, database exports, raw
candidate evidence and customer data outside the public repository. The private
commercial intelligence system and database are not connected to this bot.


## Google Jobs Discovery

Optional Google Jobs integration through SerpApi extends
career opportunity discovery beyond RSS and general web search.

Features include:

- Rotating career-focused search categories.
- Reported posting-age filtering.
- Employer and application-link consistency screening.
- Shared SHA-256 processing history.
- Bounded scheduled search usage.
- Private Telegram editorial review.

Google Jobs research leads are not automatically published.
Original publication dates, application availability and
geographic eligibility require verification.

See [Google Jobs documentation](docs/google-jobs.md).
