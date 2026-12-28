# Agentic AI Africa — AI Industry Intelligence & Opportunities

An automated AI intelligence and opportunity monitoring
platform that collects RSS updates, classifies and summarizes
relevant content using OpenAI, and publishes curated updates
to the official Agentic AI Africa Telegram channel.

## Content Coverage

- Global Agentic AI news and AI agents
- Enterprise AI adoption and implementation
- AI industry developments, research and model releases
- AI frameworks, RAG, MCP and engineering tools
- AI business growth, funding and investments
- African and Nigerian AI ecosystem developments
- Remote and Africa-focused AI jobs
- Grants, fellowships and professional opportunities
- AI content creation and creator tools

## Key Features

- Automated RSS monitoring
- OpenAI-powered content classification and summarization
- Structured AI outputs
- Category-specific Telegram message formatting
- Job-specific Africa and remote eligibility checks
- Secure HTTPS certificate verification using Certifi
- Official Telegram Bot API integration
- Persistent SHA-256 duplicate-link tracking
- Configurable 30-minute monitoring interval
- GitHub Actions cloud automation
- Configurable AI processing limits

## Technology Stack

- Python
- OpenAI API
- OpenAI Structured Outputs
- Telegram Bot API
- Feedparser
- Certifi
- Python-dotenv
- Asyncio
- GitHub Actions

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

## Local Setup

### 1. Activate the virtual environment

```bash
source venv/bin/activate
```

### 2. Install dependencies

```bash
python3 -m pip install -r requirements.txt
```

### 3. Configure environment variables

```dotenv
telegram_bot_token=YOUR_BOTFATHER_TOKEN
telegram_channel_username=@YOUR_CHANNEL_USERNAME
openai_api_key=YOUR_OPENAI_API_KEY
openai_model=gpt-4o-mini
max_items_per_run=10
```

Use your actual Telegram channel username.

The OpenAI model must support Structured Outputs.

### 4. Test Telegram connectivity

```bash
python3 script.py --test
```

This verifies Telegram bot authentication and sends
one test message without calling OpenAI.

### 5. Preview AI-generated content

```bash
python3 script.py --dry-run
```

Preview mode analyzes up to three candidate items
without publishing to Telegram or modifying history.

OpenAI API charges still apply to preview mode.
Preview mode may display previously processed items.

### 6. Run a single processing cycle

```bash
python3 script.py --once
```

The application collects RSS updates, filters and
summarizes relevant content, publishes approved posts
and stops after one cycle.

### 7. Run continuously

```bash
python3 script.py
```

The application checks RSS sources immediately and
waits 30 minutes after each completed processing cycle.

Press Ctrl+C to stop.

## Application Workflow

RSS Sources
    |
    v
Keyword Filtering
    |
    v
SHA-256 Duplicate Detection
    |
    v
OpenAI Classification and Summarization
    |
    v
Category-Specific Message Formatting
    |
    v
Official Telegram Bot API
    |
    v
Agentic AI Africa Telegram Channel

## GitHub Actions Deployment

Create a GitHub repository containing the application
files, prompt, dependency file and workflow.

Configure the following GitHub repository secrets:

- TELEGRAM_BOT_TOKEN
- OPENAI_API_KEY

Configure the following repository variables:

- TELEGRAM_CHANNEL_USERNAME
- OPENAI_MODEL
- ENABLE_SCHEDULE

Set ENABLE_SCHEDULE to false initially.

Run the GitHub Actions workflow manually and verify
successful publication.

Once successful, set ENABLE_SCHEDULE to true.

The workflow executes at seven and 37 minutes past
each hour, subject to GitHub scheduling delays.

The workflow persists processed-link identifiers
between executions to reduce duplicate publications.

Repository permissions must allow the workflow to
commit its processed-link history.

## Customization

- Add valid RSS feeds to RSS_FEEDS.
- Edit RELEVANT_KW and SKIP_KW to adjust content topics.
- Edit prompts/ai_tracker.txt for editorial instructions.
- Update CHECK_INTERVAL for local continuous monitoring.
- Update the cron schedule for GitHub Actions monitoring.
- Update max_items_per_run to control OpenAI usage.

## Cost Management

The default maximum is 10 candidate analyses per cycle,
including rejected items.

OpenAI API usage is paid separately from GitHub hosting.
Monitor API usage and configure suitable spending controls.

## Data Limitations

The application analyzes information supplied by RSS feeds.
It does not independently verify the full linked article.

Job eligibility, deadlines, funding amounts and business
claims should be checked against the original source.

AI business and financial posts are factual news summaries,
not investment recommendations.

Different URLs referring to the same story may still
produce duplicate posts.

Items may be missed if excluded by the feed depth or
processing limit.

A crash or failed history commit immediately after posting
may also cause duplicates.

## Security

Never commit:

- Telegram bot tokens
- OpenAI API keys
- .env files
- Personal Telegram session files
- Private logs or raw history backups

Store credentials using GitHub Actions encrypted secrets.

## About Agentic AI Africa

Agentic AI Africa connects AI builders, developers,
enterprise leaders, technology professionals and creators
with industry intelligence, emerging AI innovations,
career opportunities and ecosystem developments.

African-focused. Globally connected.