# Agentic AI Africa — AI Intelligence & Editorial Platform

An AI-assisted industry intelligence, opportunity monitoring
and editorial automation platform for African businesses,
government institutions, AI engineers, founders, professionals,
students and creators.

The platform combines RSS monitoring, OpenAI Structured Outputs,
source evidence checks, branded infographic generation and
human-in-the-loop editorial workflows.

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
| Deployment | GitHub Actions |
| AI integration | OpenAI API |
| Delivery channels | Telegram and manually published LinkedIn content |
| Editorial approach | Human-in-the-loop review |

## AI Engineering Portfolio

This project is an applied AI engineering initiative designed
to demonstrate the integration of large language models,
external APIs, structured data processing, workflow automation
and human oversight in a practical business application.

The objective is to develop a reliable foundation for AI-assisted
industry intelligence and professional editorial workflows,
with particular attention to Africa and the global AI ecosystem.

The platform demonstrates practical engineering capabilities
that are relevant to enterprise AI applications, including:

- External data ingestion and RSS processing
- LLM-based classification and information extraction
- Structured AI outputs and schema validation
- Configurable AI model integration
- API integration and automated content delivery
- Source reference and evidence checks
- Duplicate detection and processing history
- Programmatic infographic generation
- Human-in-the-loop editorial review
- Offline testing and live integration testing
- Scheduled cloud-based workflow execution
- Environment variable and credential management

The platform is an independently developed solution and
an evolving AI engineering portfolio project.

It is not a fully autonomous LinkedIn publishing system.

## Business Problem

The AI ecosystem produces a large volume of information
across research publications, technology news, government
initiatives, commercial opportunities and professional
development resources.

Manually monitoring, organising and reviewing this information
can be time-consuming.

The project explores how AI-assisted workflows can support:

- Continuous industry information monitoring
- Relevant information classification
- Concise intelligence summaries
- Professional educational and technical content
- Structured editorial review
- Improved information accessibility for African audiences

## Platform Components

The platform consists of two complementary systems.

### Agentic AI Africa Intelligence

An automated intelligence and opportunity monitoring system
that collects RSS updates, classifies relevant information,
generates concise summaries and publishes curated updates
through the official Telegram Bot API.

### Agentic AI Africa Editorial

An AI-assisted editorial system that produces professional
LinkedIn post drafts, original business and technical
commentary, and branded educational infographics.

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
    A[RSS Sources] --> B[Freshness and Keyword Filtering]
    B --> C[Duplicate Detection]
    C --> D[OpenAI Classification and Summarisation]
    D --> E[Python Validation]
    E --> F[Telegram Public Channel]
    E --> G[Optional Private Review]
    F --> H[Hashed Processing History]
    G --> H
```

### LinkedIn Editorial Workflow

```mermaid
flowchart TD
    A[RSS Sources] --> B[Evidence Cleaning and Link Checks]
    B --> C[OpenAI Responses API]
    D[Educational Topic Bank] --> C
    C --> E[Structured Editorial Output]
    E --> F[Evidence and Content Checks]
    F --> G[Post and Infographic Generation]
    G --> H[Private Telegram Editorial Review]
    H --> I[Human Verification and Approval]
    I --> J[Manual LinkedIn Publication]
```

The editorial workflow separates AI-assisted content
generation from final publication authority.

The human editor remains responsible for reviewing the
factual accuracy, source references, technical relevance
and suitability of each publication.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| OpenAI API | Classification and editorial generation |
| OpenAI Responses API | Advanced editorial generation |
| Structured Outputs | Schema-constrained AI responses |
| Feedparser | RSS processing |
| HTTPX | Direct URL checks and HTTP communication |
| Certifi | HTTPS certificate verification |
| Pillow | Branded infographic rendering |
| Python-dotenv | Local environment configuration |
| Asyncio | Asynchronous execution |
| Telegram Bot API | Public and private content delivery |
| SHA-256 | Duplicate tracking |
| GitHub Actions | Scheduled cloud automation |

No personal Telegram session, Gemini API, LinkedIn API,
LangChain, LangGraph or multi-agent framework is required
for the current implementation.

## AI Model Configuration

The application supports separate models for each workflow.

| System | Model configuration |
|---|---|
| Telegram intelligence | `openai_model` |
| LinkedIn editorial | `linkedin_model` |

The public intelligence system uses a lightweight model
for frequent RSS classification and summarisation.

The editorial system supports compatible advanced models
for deeper analysis and original professional content.

Example configuration:

- Telegram intelligence: `gpt-4o-mini`
- LinkedIn editorial: `gpt-6.2-sol`

Other compatible models may be configured according to
availability within the OpenAI API account.

Configure model identifiers explicitly rather than
depending on an implicit default.

Model availability, pricing and capabilities may change.

## Project Structure

```text
agentic-ai-africa/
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
│   └── test_bot.py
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
│   └── YYYYMMDD-HHMMSS/
│       ├── post.txt
│       ├── comment.txt
│       ├── review.txt
│       ├── graphic.png
│       └── meta.json
│
└── .env
```

The application creates draft folders, metadata and
processing history automatically.

The `.env` file, local draft folders and LinkedIn
editorial history must remain private.

## Local Setup

Use Python 3.10 or newer.

The GitHub Actions workflows use Python 3.12.

### 1. Create or Activate a Virtual Environment

Create a virtual environment only if one does not
already exist.

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
python3 -m pip install --upgrade -r requirements.txt

python3 -m pip install "Pillow>=10.1,<13" "httpx[socks]>=0.27,<1"

python3 -m pip install --upgrade openai
```

### 3. Configure Environment Variables

Create a local `.env` file using the following
example configuration.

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

Use the actual public Telegram channel username
and private editorial channel ID.

The Telegram bot must have permission to post
messages and documents in the configured channels.

Never commit the actual `.env` file to GitHub.

## Telegram Intelligence System

Application:

```text
script.py
```

Editorial prompt:

```text
prompts/ai_tracker.txt
```

### Run Offline Unit Tests

```bash
python3 -m unittest discover -s tests -v
```

The offline tests do not require live OpenAI or
Telegram API calls.

### Check RSS Feeds

```bash
python3 script.py --feeds-only
```

Checks feed connectivity and displays a limited
selection of candidate titles.

This does not call OpenAI or publish messages.

### Test Telegram Connectivity

```bash
python3 script.py --test
```

Sends one test message to the configured public
Telegram channel.

No OpenAI request is made.

### Preview Intelligence Summaries

```bash
python3 script.py --dry-run
```

Analyses candidate items without publishing
or modifying processing history.

OpenAI API charges may apply.

### Run One Processing Cycle

```bash
python3 script.py --once
```

Collects RSS items, applies filtering, performs
OpenAI classification, publishes accepted items
and updates processing history.

The example configuration permits a maximum of five
candidate analyses per cycle.

Five analyses do not guarantee five published posts.

### Run Continuously

```bash
python3 script.py
```

Runs immediately and waits 30 minutes after each
completed processing cycle.

Press Ctrl+C to stop.

Avoid running the local public intelligence workflow
simultaneously with the cloud workflow.

Separate histories may result in duplicate publication.

## Optional Public Intelligence Review

For sensitive intelligence categories, configure
`telegram_review_channel` with a separate private
Telegram channel ID or username.

The following categories can be routed for private review:

- Jobs
- Training
- Grants and fellowships
- Business opportunities
- Funding and investment news
- AI governance
- Public-sector AI developments

Other accepted categories continue to publish automatically.

Leave `telegram_review_channel` blank if automatic public
publication is preferred for accepted categories.

This optional review destination is separate from
`linkedin_review_chat_id`, which controls the LinkedIn
editorial workflow.

Content delivered for review is tracked as processed.

Manual approval and public sharing remain the
responsibility of the editor.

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

The editorial system generates original AI-assisted
commentary for the Agentic AI Africa LinkedIn company page.

It does not automatically publish to LinkedIn.

### Monday Edition — Enterprise AI and Engineering

Coverage includes:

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

### Friday Edition — AI Industry and Business Intelligence

Coverage includes:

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
| News | Original analysis supported by one or two publisher articles |
| Education | Original AI-assisted commentary based on an editorial topic |
| Skip | Withhold content when a suitable output cannot be generated |

Educational articles are generated dynamically by
OpenAI using a bank of enterprise AI and business topics.

The editorial prompt targets approximately 160–230
words of substantive article content.

Python validates the returned structure, formats the
article, processes references and renders the infographic.

### Offline Editorial Tests

```bash
python3 -m py_compile linkedin_drafts.py review_base.py

python3 linkedin_drafts.py --self-test
```

Tests educational content formatting, source attribution,
numerical evidence checks and infographic generation.

No OpenAI or Telegram requests are made.

### Discover the Private Telegram Channel ID

```bash
python3 linkedin_drafts.py --discover
```

The bot must receive a channel-post update for the
private channel to appear in discovery results.

### Test Private Telegram Connectivity

```bash
python3 linkedin_drafts.py --test
```

Sends sample content and a test graphic to the private
editorial channel without OpenAI generation.

### Inspect Article Links

```bash
python3 linkedin_drafts.py --check-links
```

Checks direct publisher URL availability.

A blocked, unavailable or empty source is not treated
as suitable evidence.

URL accessibility does not establish factual accuracy.

### Inspect RSS Evidence

```bash
python3 linkedin_drafts.py --evidence
```

Displays accessible publisher links and their cleaned
RSS summaries without making an OpenAI generation request.

### Generate a Monday Preview

```bash
python3 linkedin_drafts.py --preview --edition monday
```

### Generate a Friday Preview

```bash
python3 linkedin_drafts.py --preview --edition friday
```

### Generate Original Educational Content

```bash
python3 linkedin_drafts.py --preview --edition friday --education-only
```

This mode bypasses news collection and asks the LLM
to generate an educational article using the topic bank.

Preview generation may incur an OpenAI API charge.

No Telegram or LinkedIn publication occurs in preview mode.

### Open the Newest Draft Folder

```bash
LATEST_DRAFT="$(ls -1d drafts/20*/ | sort -r | head -n 1)"

echo "$LATEST_DRAFT"

open "$LATEST_DRAFT"
```

This command is intended for macOS and assumes that at
least one draft folder exists.

Draft folder timestamps use the Africa/Lagos time zone.

Alternatively, open the exact directory printed after
successful preview generation.

### Draft Output Files

| File | Description |
|---|---|
| post.txt | Formatted LinkedIn post |
| graphic.png | Branded square infographic |
| comment.txt | Source references when applicable |
| review.txt | Private evidence and editorial notes |
| meta.json | Duplicate tracking metadata |

The infographic is generated locally using Pillow.

The standard graphic size is 1200 × 1200 pixels.

### Replay a Saved AI Response

```bash
python3 linkedin_drafts.py --replay
```

Reprocesses the latest compatible local AI response
without another OpenAI request.

Replay cannot generate new content or recover responses
from an earlier incompatible schema.

### Deliver a Saved Preview for Review

```bash
python3 linkedin_drafts.py --send-preview "$LATEST_DRAFT"
```

The `LATEST_DRAFT` variable must refer to a previously
generated and reviewed preview folder.

This sends the saved article, infographic and
editorial notes to the private Telegram channel.

No new OpenAI generation request is made.

### Generate and Deliver Directly for Review

```bash
python3 linkedin_drafts.py --edition monday
```

Or:

```bash
python3 linkedin_drafts.py --edition friday
```

The system generates a draft and delivers it directly
to the private editorial review channel.

Public LinkedIn publication remains manual.

## Human-in-the-Loop Editorial Workflow

1. Collect available source evidence.
2. Clean and check source references.
3. Generate original commentary using OpenAI.
4. Validate the structured output.
5. Render a branded infographic.
6. Deliver the draft privately to Telegram.
7. Review the article, visual and source references.
8. Correct factual or editorial issues.
9. Approve the final content manually.
10. Publish on the LinkedIn company page.

```mermaid
flowchart LR
    A[AI-Generated Draft] --> B[Human Review]
    B --> C{Suitable for Publication?}
    C -->|Yes| D[Manual Publication]
    C -->|Needs Revision| E[Correct and Verify]
    E --> B
    C -->|No| F[Reject Draft]
```

For news-based posts, review the original publisher
articles before approving publication.

For educational articles, verify technical accuracy
and the suitability of hypothetical examples.

Private review delivery does not constitute
public publication.

## GitHub Actions Deployment

Both applications support cloud automation without
requiring the local computer to remain switched on.

### Repository Secrets

Configure these under:

Settings → Secrets and variables → Actions → Secrets

| Secret | Purpose |
|---|---|
| TELEGRAM_BOT_TOKEN | Telegram bot authentication |
| OPENAI_API_KEY | OpenAI authentication |
| LINKEDIN_REVIEW_CHAT_ID | Private editorial destination |

Never place actual credentials in workflow source code.

### Repository Variables

| Variable | Purpose |
|---|---|
| TELEGRAM_CHANNEL_USERNAME | Public Telegram destination |
| TELEGRAM_REVIEW_CHANNEL | Optional intelligence review destination |
| OPENAI_MODEL | Public intelligence model |
| LINKEDIN_MODEL | Dedicated editorial model, when mapped in the workflow |
| ENABLE_SCHEDULE | Public intelligence scheduling |
| ENABLE_LINKEDIN_DRAFTS | Editorial scheduling |

Set `OPENAI_MODEL` to a compatible model selected
for public intelligence.

The dedicated editorial model is selected through
the `linkedin_model` environment variable.

To configure the editorial model independently in
GitHub Actions, create a `LINKEDIN_MODEL` repository
variable and ensure the following mapping exists
in the editorial generation step:

```yaml
linkedin_model: ${{ vars.LINKEDIN_MODEL }}
```

Set `LINKEDIN_MODEL` to your preferred editorial model
that is available within your OpenAI API account.

### Public Intelligence Workflow

```text
.github/workflows/agentic-ai.yml
```

The workflow is scheduled for minutes 7 and 37
of each hour.

```yaml
cron: '7,37 * * * *'
```

It executes one processing cycle and stops.

To enable scheduling:

```text
ENABLE_SCHEDULE=true
```

To pause scheduling:

```text
ENABLE_SCHEDULE=false
```

The public intelligence workflow persists SHA-256
processing identifiers to the repository.

Its history commit requires compatible repository
write permissions.

### LinkedIn Editorial Workflow

```text
.github/workflows/linkedin-drafts.yml
```

The workflow is scheduled twice weekly.

| Day | Time in Nigeria | Edition |
|---|---|---|
| Monday | 7:30 AM WAT | Enterprise AI and engineering |
| Friday | 7:30 AM WAT | Industry and business intelligence |

Schedule:

```yaml
cron: '30 6 * * 1,5'
```

To enable scheduling:

```text
ENABLE_LINKEDIN_DRAFTS=true
```

To pause scheduling:

```text
ENABLE_LINKEDIN_DRAFTS=false
```

The workflow provides manual execution modes.

| Mode | Function |
|---|---|
| offline | Run validation tests on the GitHub runner |
| draft | Generate and deliver private editorial content |

The automatic edition selects Monday content on Mondays
and Friday content on other days.

The editorial workflow uses a separate duplicate
history stored in the GitHub Actions cache.

GitHub scheduling is subject to service availability,
limitations and scheduling delays.

## Testing and Demonstrated Functionality

The project has undergone local testing and
live workflow testing.

Demonstrated functionality includes:

- RSS feed collection
- AI-assisted classification and summarisation
- Public Telegram intelligence delivery
- Private Telegram editorial delivery
- Local editorial preview generation
- Educational content generation
- Source reference formatting
- Branded infographic generation
- Offline editorial self-tests
- Saved AI response replay
- GitHub Actions execution
- Human-reviewed LinkedIn publication

The first technical editorial publication was
successfully reviewed and manually published on
the Agentic AI Africa LinkedIn company page
in December 2026.

This initial milestone demonstrates the end-to-end
editorial workflow, from AI-assisted drafting
to human-approved publication.

It does not establish production-grade reliability,
accuracy guarantees or enterprise customer adoption.

## Example Application

### Enterprise AI Approval Controls

An example educational publication explores human
approval controls for enterprise AI agents.

The article covers:

- Classifying agent actions according to business risk
- Binding approval to the specific transaction
- Monitoring the effectiveness of review workflows
- Preventing unauthorised execution
- Reviewing hypothetical enterprise use cases

The generated article and infographic were delivered
to the private editorial channel.

The content was subsequently reviewed against
relevant OWASP technical guidance before manual
LinkedIn publication.

This demonstrates the importance of combining
AI-assisted content generation with human
verification and publication control.

## Cost Management

The public intelligence system uses a configurable
maximum number of candidate analyses per cycle.

With five analyses per cycle and 48 scheduled cycles
per full day, the theoretical maximum is:

- 240 candidate analyses per day
- 7,200 candidate analyses over 30 days

Actual usage depends on eligible content, duplicate
filtering, availability and successful runs.

The LinkedIn editorial workflow normally makes at most
one explicit OpenAI generation request per scheduled run.

Original educational content and news-based articles
are generated through the same editorial request.

The documented editorial configuration uses a maximum
of 5,000 output tokens, including any reasoning tokens.

Offline tests, local infographic rendering, saved
response replay and saved preview delivery do not
make additional OpenAI generation requests.

Failed or withheld generations can still incur charges.

Check API usage and credit balance at:

https://platform.openai.com/usage

API credits and charges are separate from ChatGPT
subscriptions and GitHub hosting.

Configure appropriate project budgets and alerts.

Application token and item limits do not constitute
a guaranteed monetary spending limit.

## Duplicate Detection

The platform uses independent duplicate histories.

| System | History |
|---|---|
| Public intelligence | processed_links.txt |
| LinkedIn editorial | linkedin_history.json |

Public intelligence tracks link and normalised
title identifiers.

Editorial delivery tracks selected source identifiers,
headlines, educational topics and delivery slots.

Original editorial responses are stored locally in
the private drafts directory for replay.

Exact duplicate detection does not guarantee
semantic duplicate detection.

Local and cloud histories remain separate.

Cache eviction, failed history persistence, timeouts
or crashes after delivery may result in repeated drafts.

## Security and Responsible AI

Keep the following files and directories private:

```text
.env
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

Keep only SHA-256 identifiers in any public
processing history file.

Additional safeguards include:

- HTTPS certificate verification
- Bounded RSS response sizes
- Structured AI responses
- Fixed configured RSS sources
- Direct publisher URL checks
- Source identifier validation
- Supporting excerpt matching
- Numerical evidence checks
- Duplicate tracking
- Private editorial review
- Disabled automatic OpenAI retries for editorial generation

Prompt injection protections are partial and require
continued evaluation.

Never expose API credentials, bot tokens, private chat
IDs, unpublished drafts or raw private history in
a public repository.

If credentials have previously been committed, rotate
them immediately and address the exposed Git history.

Adding a `.gitignore` entry does not remove
information from earlier Git commits.

The editorial workflow incorporates human oversight
as a practical responsible AI design principle.

Human review reduces certain risks but does not
guarantee that generated content is error-free.

## Data Quality and Limitations

- The public intelligence system primarily analyses
  RSS summaries and discovery feeds.

- The editorial system checks direct publisher URL
  availability and supporting RSS excerpts, but does
  not independently read or verify complete articles.

- A reachable URL does not establish factual accuracy,
  publisher authenticity or independent confirmation.

- Structured outputs and numerical validation reduce
  certain errors but cannot eliminate hallucinations.

- Educational articles contain AI-assisted commentary
  and hypothetical examples. These require technical
  and editorial review.

- The educational topic bank is finite.
  Additional topics should be introduced over time.

- Source coverage depends on RSS availability,
  publisher access restrictions, configured keywords,
  freshness filtering and candidate processing limits.

- Job eligibility, grant deadlines, commercial
  opportunities and regulatory claims must be
  verified with their original providers.

- No automatic LinkedIn publishing or automated
  approval-button workflow is implemented.

- No comprehensive article database, semantic
  duplicate detection, subscriber dashboard or
  guaranteed uptime is provided.

- The project is under active development and
  is not represented as an enterprise-certified
  or production-grade intelligence service.

- Content is informational and educational.

- The platform does not provide investment,
  financial or legal recommendations.

- Publisher terms and content rights should be
  reviewed before commercial distribution or
  syndication.

## Future Development

Planned areas of development include:

### Intelligence and Data Engineering

- Expanded African and international source coverage
- Persistent intelligence database
- Source credibility assessment
- Full-article evidence verification
- Semantic duplicate detection
- Multi-source trend analysis

### Agentic AI and Workflow Engineering

- Evaluation of LangGraph-based orchestration
- Stateful AI workflows
- Explicit approval and escalation mechanisms
- Workflow observability
- Automated evaluation and regression testing
- Improved prompt injection safeguards
- More robust output validation

### Enterprise Applications

- Executive intelligence briefings
- Industry and sector monitoring dashboards
- Reviewed professional newsletters
- Subscriber and enterprise access controls
- Enterprise knowledge retrieval
- Integration with business information systems

These items represent future development objectives
and are not claimed as implemented capabilities.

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
- Technical capacity building
- Applied AI engineering
- AI industry intelligence

The Agentic AI Africa Intelligence platform
represents an early step in our broader initiative
to develop practical AI-powered applications,
strengthen technical capabilities and support
responsible enterprise AI adoption.

**Enterprise AI • Agentic Systems • Capacity Building**

**African-focused. Globally connected.**

### Official Channels

- Telegram: https://t.me/AgenticAIAfrica
- LinkedIn: https://www.linkedin.com/company/agenticaiafrica/
