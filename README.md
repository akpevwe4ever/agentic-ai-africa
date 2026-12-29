# Agentic AI Africa — AI Industry Intelligence & Opportunities

An automated AI intelligence and opportunity monitoring platform
that collects RSS updates, classifies and summarizes relevant
content using OpenAI, and publishes curated updates to the
official Agentic AI Africa Telegram channel.

The platform focuses on global AI innovations, enterprise AI
adoption, industry developments, business growth, investments,
career opportunities and the African AI ecosystem, with
particular emphasis on Nigeria.

## Content Coverage

- Global Agentic AI news and AI agents
- Enterprise AI adoption and implementation
- AI industry developments, research and model releases
- AI frameworks, RAG, MCP and engineering tools
- Autonomous workflows and intelligent automation
- AI business growth, funding, acquisitions and investments
- African and Nigerian AI ecosystem developments
- Remote and Africa-focused AI jobs
- Grants, fellowships and professional opportunities
- AI content creation and creator tools

## Key Features

- Automated RSS monitoring
- OpenAI-powered content classification and summarization
- OpenAI Structured Outputs
- Category-specific Telegram message formatting
- Job-specific Africa and remote eligibility checks
- Keyword-based content filtering
- Secure HTTPS certificate verification using Certifi
- Official Telegram Bot API integration
- Persistent SHA-256 duplicate-link tracking
- Configurable 30-minute monitoring interval
- GitHub Actions cloud automation
- Configurable AI processing limits
- Cost-optimized AI processing
- Local testing and content preview modes

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Core application development |
| OpenAI API | Content intelligence and summarization |
| GPT-4o-mini | Cost-efficient AI processing |
| OpenAI Structured Outputs | Structured content classification |
| Telegram Bot API | Automated content publishing |
| Feedparser | RSS feed processing |
| Certifi | Secure HTTPS certificate verification |
| Python-dotenv | Environment variable management |
| Asyncio | Asynchronous application execution |
| SHA-256 | Duplicate-link identification |
| GitHub Actions | Scheduled cloud automation |

## Project Structure

```text
agentic-ai-africa/
├── .github/
│   └── workflows/
│       └── agentic-ai.yml
├── prompts/
│   └── ai_tracker.txt
├── script.py
├── requirements.txt
├── .env
├── .gitignore
├── processed_links.txt
└── README.md
```

The `.env` file is used for local development only and
must not be uploaded to GitHub.

## Prerequisites

- Python 3
- Telegram account
- Telegram channel
- Telegram bot created using BotFather
- OpenAI API account and API key
- GitHub account for cloud deployment

## Telegram Bot Configuration

1. Open Telegram and search for the official @BotFather.
2. Create a bot using the `/newbot` command.
3. Copy the generated bot token securely.
4. Open the Agentic AI Africa Telegram channel.
5. Navigate to Administrators.
6. Add the bot as an administrator.
7. Grant the bot permission to post messages.
8. Copy the channel's public username.

The bot does not require permission to manage subscribers
or add other administrators.

## Local Setup

### 1. Create a virtual environment

If a virtual environment does not already exist:

```bash
python3 -m venv venv
```

### 2. Activate the virtual environment

On macOS or Linux:

```bash
source venv/bin/activate
```

On Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python3 -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root directory.

```dotenv
telegram_bot_token=YOUR_BOTFATHER_TOKEN
telegram_channel_username=@YOUR_CHANNEL_USERNAME
openai_api_key=YOUR_OPENAI_API_KEY
openai_model=gpt-4o-mini
max_items_per_run=5
```

Replace the placeholder values with your actual credentials.

Use the Telegram channel username, not the Telegram bot
username or discussion group username.

The selected OpenAI model must support Structured Outputs.

## Testing the Application

### 1. Test Telegram connectivity

```bash
python3 script.py --test
```

This verifies Telegram bot authentication and publishes
one test message to the configured Telegram channel.

This test does not call OpenAI.

### 2. Preview AI-generated content

```bash
python3 script.py --dry-run
```

Preview mode analyzes up to three candidate items without
publishing them to Telegram or modifying processed-link
history.

OpenAI API charges still apply to preview mode.

Preview mode may display previously processed items.

### 3. Run a single processing cycle

```bash
python3 script.py --once
```

The application:

- Retrieves RSS updates.
- Filters irrelevant content.
- Checks previously processed links.
- Analyzes up to five candidate items.
- Generates structured AI summaries.
- Publishes approved posts to Telegram.
- Updates processed-link history.
- Terminates after completing the cycle.

### 4. Run continuously on a local computer

```bash
python3 script.py
```

The application checks RSS sources immediately and waits
30 minutes after each completed processing cycle.

Press `Ctrl+C` to stop the application.

Local continuous monitoring requires the computer to
remain powered on and connected to the internet.

Use GitHub Actions for monitoring without relying on
a local computer.

## Application Workflow

```text
RSS News and Job Sources
          |
          v
    RSS Data Collection
          |
          v
     Keyword Filtering
          |
          v
 SHA-256 Duplicate Detection
          |
          v
    AI Processing Limit
          |
          v
 OpenAI Classification and
       Summarization
          |
          v
 Category-Specific Message
        Formatting
          |
          v
   Official Telegram Bot API
          |
          v
 Agentic AI Africa Telegram
          Channel
          |
          v
  Processed-Link History
```

## Content Classification

The application organizes relevant content into the
following categories:

| Category | Description |
|----------|-------------|
| Agentic AI | AI agents, frameworks and autonomous workflows |
| Enterprise AI | Business adoption and enterprise AI implementation |
| AI Industry | Research, model releases and industry developments |
| Africa AI | African and Nigerian AI ecosystem developments |
| AI Business | Funding, investments and business growth |
| AI Jobs | Relevant AI and machine learning career opportunities |
| Opportunities | Grants, fellowships and professional opportunities |
| Creator Tools | AI-powered content creation technologies |

Irrelevant, low-value or unrelated content is rejected
before publication.

## Telegram Message Formatting

Published content includes:

- Article or opportunity title
- Content category
- Original information source
- Concise AI-generated summary
- Practical next step
- Original article or application link
- Agentic AI Africa branding

The Africa and Remote Check section appears only in
posts classified as jobs.

News, industry updates, investments and creator tools
use category-specific formatting without unnecessary
job eligibility information.

## GitHub Actions Deployment

GitHub Actions allows the application to run automatically
in the cloud without requiring the local computer to
remain powered on.

### 1. Create a GitHub repository

Create a dedicated repository for the project.

Recommended repository name:

```text
agentic-ai-africa
```

Upload the following application files:

```text
script.py
requirements.txt
README.md
.gitignore
prompts/ai_tracker.txt
.github/workflows/agentic-ai.yml
```

Do not upload your `.env` file, API keys, Telegram
session files or virtual environment.

### 2. Configure repository secrets

Navigate to:

```text
Repository
  Settings
    Secrets and variables
      Actions
        Secrets
```

Create the following repository secrets:

| Secret Name | Description |
|-------------|-------------|
| TELEGRAM_BOT_TOKEN | Telegram BotFather token |
| OPENAI_API_KEY | OpenAI API key |

Store actual credentials in these secrets.

### 3. Configure repository variables

Navigate to:

```text
Repository
  Settings
    Secrets and variables
      Actions
        Variables
```

Create the following repository variables:

| Variable Name | Value |
|---------------|-------|
| TELEGRAM_CHANNEL_USERNAME | Your Telegram channel username |
| OPENAI_MODEL | gpt-4o-mini |
| ENABLE_SCHEDULE | false |

Keep `ENABLE_SCHEDULE` set to `false` until the first
successful manual deployment test.

### 4. Configure workflow permissions

Navigate to:

```text
Repository
  Settings
    Actions
      General
        Workflow permissions
```

Ensure the workflow has permission to write its
processed-link history to the repository.

The workflow requires `contents: write` permission to
persist processed-link identifiers between executions.

### 5. Configure the monitoring schedule

The GitHub Actions workflow uses the following schedule:

```yaml
schedule:
  - cron: '7,37 * * * *'
```

The workflow is scheduled to execute at seven and
37 minutes past each hour.

The recommended AI processing limit is:

```yaml
max_items_per_run: "5"
```

GitHub Actions schedules use UTC unless otherwise
configured.

Actual execution times may vary because of GitHub
scheduling delays.

### 6. Test the workflow manually

1. Open the GitHub repository.
2. Navigate to the Actions tab.
3. Select the Agentic AI Africa workflow.
4. Click Run workflow.
5. Wait for the workflow to complete.
6. Review the workflow execution logs.
7. Confirm that approved updates appear on Telegram,
   if relevant new items are available.

### 7. Enable automated monitoring

After a successful manual test, update the repository
variable:

```text
ENABLE_SCHEDULE=true
```

The application will now run automatically according
to the configured GitHub Actions schedule.

## Automated Monitoring

The application is scheduled to run every 30 minutes,
including when the local computer is switched off.

Each scheduled execution:

1. Retrieves updates from configured RSS sources.
2. Filters irrelevant content.
3. Checks previously processed links.
4. Analyzes up to five candidate items using OpenAI.
5. Publishes approved content to Telegram.
6. Saves processed-link identifiers.
7. Terminates until the next scheduled execution.

GitHub Actions starts a new execution for each
scheduled monitoring cycle.

The application does not require a permanently running
cloud server.

Scheduled executions may be delayed or missed due to
GitHub Actions scheduling conditions.

Public repositories may also have scheduled workflows
disabled after prolonged repository inactivity.

## Stopping the Automation

To pause scheduled cloud processing, change the
following GitHub repository variable:

```text
ENABLE_SCHEDULE=false
```

This prevents future scheduled processing but does
not cancel an execution that is already running.

An active execution can be cancelled from the
GitHub Actions tab.

The workflow can also be disabled entirely through
GitHub Actions.

For local continuous monitoring, press:

```text
Ctrl+C
```

## Cost Management

The application is designed to minimize unnecessary
OpenAI API usage while maintaining useful and timely
AI industry updates.

### Recommended Configuration

| Setting | Value |
|---------|-------|
| AI provider | OpenAI |
| AI model | GPT-4o-mini |
| Monitoring interval | 30 minutes |
| Maximum candidate analyses per cycle | 5 |
| Scheduled cycles per day | 48 |
| Maximum scheduled analyses per day | 240 |
| Estimated monthly OpenAI API cost | $2–$3 |
| Suggested initial monthly budget | $5 |

The monthly cost estimate assumes approximately 1,500
input tokens and 200 output tokens per analysis.

Actual API expenditure depends on token consumption,
model pricing, content availability and processing
frequency.

Manual executions and preview tests may generate
additional API charges.

### Cost Optimization Strategies

- Use the lightweight GPT-4o-mini model.
- Apply keyword filtering before calling OpenAI.
- Skip previously processed links.
- Track rejected items to avoid repeated AI analysis.
- Limit AI processing to five candidates per cycle.
- Use concise editorial prompts and structured outputs.
- Schedule monitoring every 30 minutes instead of
  continuous polling.
- Monitor OpenAI API usage regularly.

### Hosting Costs

GitHub Actions standard hosted runners can be used
without Actions minute charges in public repositories,
subject to GitHub's applicable usage policies.

Private repositories are subject to their included
usage allowances and applicable billing rules.

OpenAI API usage is billed separately from GitHub
Actions and ChatGPT subscriptions.

### Budget Monitoring

Monitor API consumption using:

- OpenAI Usage Dashboard:
  https://platform.openai.com/usage

- OpenAI Project Settings:
  https://platform.openai.com/settings/organization/projects

Configure appropriate spending limits and budget alerts.

Budget alerts alone should not be treated as a guaranteed
automatic spending cutoff.

## Duplicate Detection

The application uses SHA-256 identifiers to track
previously processed RSS links.

Processed identifiers are stored in:

```text
processed_links.txt
```

GitHub Actions saves this history between scheduled
executions to reduce duplicate processing, unnecessary
OpenAI API calls and repeated Telegram publications.

Previously analyzed and rejected items are also tracked,
reducing the cost of repeated classification.

Different URLs referring to the same story may still
produce duplicate posts.

## Customization

### Add RSS Sources

Edit the `RSS_FEEDS` list in `script.py` to add valid
RSS feed URLs.

### Customize Content Topics

Edit the `RELEVANT_KW` and `SKIP_KW` lists in
`script.py` to adjust relevant and excluded topics.

### Customize Editorial Instructions

Edit:

```text
prompts/ai_tracker.txt
```

This file controls content classification,
summarization, editorial quality and relevance.

### Change the AI Model

Update `openai_model` in the local `.env` file and
`OPENAI_MODEL` in GitHub repository variables.

The selected model must support Structured Outputs.

### Change the Monitoring Interval

For local continuous execution, update
`CHECK_INTERVAL` in `script.py`.

For GitHub Actions, update the cron schedule in:

```text
.github/workflows/agentic-ai.yml
```

### Change the AI Processing Limit

For local execution, update:

```dotenv
max_items_per_run=5
```

For GitHub Actions, update:

```yaml
max_items_per_run: "5"
```

Increasing the processing limit or monitoring frequency
may increase OpenAI API expenditure.

## Troubleshooting

### SSL Certificate Verification Errors

Ensure Certifi is installed and up to date.

```bash
python3 -m pip install --upgrade certifi
```

Do not disable HTTPS certificate verification.

### Telegram Authentication Errors

Confirm that:

- The Telegram bot token is correct.
- The channel username is correct.
- The bot is an administrator of the channel.
- The bot has permission to publish messages.

Run:

```bash
python3 script.py --test
```

### OpenAI API Errors

Confirm that:

- The API key is valid.
- API billing or available credits are configured.
- The selected model is accessible.
- The selected model supports Structured Outputs.
- Applicable usage limits have not been exceeded.

### No Updates Published

This may occur when:

- No new relevant RSS items are available.
- Items have already been processed.
- Items are rejected by the keyword filter.
- Items are rejected during AI classification.
- RSS sources are temporarily unavailable.
- API requests or Telegram publishing fail.

Review application or GitHub Actions execution logs
to identify the cause.

### GitHub Actions Not Running Automatically

Confirm that:

- The workflow file is correctly configured.
- GitHub Actions is enabled for the repository.
- The workflow exists on the default branch.
- ENABLE_SCHEDULE is set to true.
- Required secrets and variables are available.
- Workflow permissions are correctly configured.

## Data Limitations

The application analyzes information supplied by RSS
feeds and does not independently verify every full
linked article.

Job eligibility, application deadlines, funding
amounts and business claims should be checked against
the original source.

Remote employment does not automatically imply
worldwide or African applicant eligibility.

AI business and financial posts are intended as
informational news summaries, not investment
recommendations.

AI-generated summaries may contain inaccuracies or
omit important context.

Different URLs referring to the same story may still
produce duplicate posts.

Items may be missed if excluded by feed depth,
keyword filtering or processing limits.

A crash or failed history commit immediately after
publishing may also result in duplicate posts.

RSS monitoring provides near-real-time updates rather
than guaranteed instantaneous alerts.

## Security

Never commit:

- Telegram bot tokens
- OpenAI API keys
- .env files
- Personal Telegram session files
- Virtual environments
- Private logs
- Raw history backups

Store cloud credentials using GitHub Actions
encrypted repository secrets.

Use a dedicated Telegram bot with only the necessary
channel publishing permissions.

Enable two-step verification on Telegram and GitHub
accounts.

Rotate API keys and bot tokens immediately if they
are exposed.

## Future Enhancements

Potential future improvements include:

- Semantic duplicate detection
- AI industry intelligence dashboard
- Advanced content relevance scoring
- Source credibility assessment
- Daily and weekly AI industry digests
- Advanced job eligibility verification
- AI funding and investment tracking
- African AI startup ecosystem directory
- Multi-platform content publishing
- Community engagement analytics
- Automated newsletter generation
- Human-in-the-loop editorial review

## About Agentic AI Africa

Agentic AI Africa connects AI builders, developers,
enterprise leaders, technology professionals,
entrepreneurs and creators with industry intelligence,
emerging AI innovations, career opportunities and
ecosystem developments.

The initiative aims to promote AI awareness, practical
AI adoption, professional development, innovation
and collaboration across Nigeria, Africa and the
global AI ecosystem.

African-focused. Globally connected.
