# Agentic AI Africa — AI Industry Intelligence & Opportunities

An AI-powered RSS intelligence and opportunity monitoring application for
African builders, businesses, government institutions, developers and creators.
It classifies and summarizes RSS items with OpenAI and publishes curated updates
through the official Telegram Bot API.

African-focused. Globally connected.

## Coverage

- Agentic AI & engineering
- Enterprise AI & automation
- AI industry & research
- Emerging AI trends
- Africa & Nigeria AI ecosystem
- AI startups & innovation
- AI business, funding & investment
- AI governance, security & regulation
- Government & public sector AI
- AI contracts & partnerships
- AI jobs & careers
- AI training, courses & certifications
- AI grants, fellowships & scholarships
- AI creator tools

The application distinguishes free course access from free certificates,
paid exams and scholarship-funded training. It does not independently
verify those details. Africa & Remote Check appears only in job posts.

## Architecture

RSS feeds → freshness and AI keyword filtering → exact-link/normalized-title
duplicate checks → rotating topic groups → capped OpenAI Structured Outputs
analysis → Python output validation → Telegram (public or private review)
→ persistent SHA-256 history.

Python, OpenAI API, Feedparser, Certifi, Python-dotenv, Asyncio, GitHub Actions.
No Gemini, Telethon, Telegram personal session, LangChain or multi-agent
framework is needed for this version.

## Files

```text
agentic-ai-africa/
├── .github/workflows/agentic-ai.yml
├── prompts/ai_tracker.txt
├── tests/test_bot.py
├── script.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── .env                 # local only; create or keep your existing file
└── processed_links.txt  # automatically created; preserve existing history
```

## Upgrade an existing installation

1. Stop the local bot using Ctrl+C. If the GitHub schedule is already enabled,
   set ENABLE_SCHEDULE to false and wait for active executions to finish.
2. Back up the current project locally, including processed_links.txt.
3. Replace script.py, prompts/ai_tracker.txt, requirements.txt, .gitignore,
   the workflow and README. Add tests/test_bot.py and .env.example.
4. Keep the existing private .env and processed_links.txt. The new package
   deliberately contains neither. Do not reset history or expose credentials.
5. Check max_items_per_run=5 in your actual .env.
6. Before making a public repo, migrate any legacy raw URLs into SHA-256 IDs:

```bash
python3 -c "import script; print('Saved IDs:', len(script.load_processed_links()))"
```

   If credentials or private URLs were previously committed, a .gitignore
   cannot erase history. Rotate exposed credentials and address old commits
   before publicizing the repository.

The history format remains one SHA-256 identifier per line. New accepted
deliveries also save a normalized-title identifier and a URL identifier
without fragments. The history is not a complete article database.

## Local setup

Use Python 3.10+ (Python 3.12 is used in the cloud workflow).

```bash
python3 -m venv venv   # only if you do not already have a virtual environment
source venv/bin/activate
python3 -m pip install --upgrade -r requirements.txt
```

If you do not have .env, copy .env.example to .env and enter your own values.

```dotenv
telegram_bot_token=YOUR_BOTFATHER_TOKEN
telegram_channel_username=@YOUR_ACTUAL_CHANNEL
openai_api_key=YOUR_OPENAI_API_KEY
openai_model=gpt-4o-mini
max_items_per_run=5
telegram_review_channel=
```

Use the channel username, not the bot or discussion-group username.
A numeric Telegram chat ID is also supported. The bot must have permission to
post messages in the selected channel. Do not commit your actual .env file.

## Testing in order

### Offline unit tests (no network, no paid API calls)

```bash
python3 -m unittest discover -s tests -v
```

### Check RSS only (no OpenAI, no posting, no history writes)

```bash
python3 script.py --feeds-only
```

This logs source connectivity and prints up to ten new candidate titles.
It does not classify them. Some feeds can be unavailable or return no results.

### Telegram connection test (no OpenAI)

```bash
python3 script.py --test
```

Sends one test message to the public channel.

### AI preview (paid API calls, no posts or history changes)

```bash
python3 script.py --dry-run
```

Analyzes up to three items, including possibly previously processed items.
Preview shows approved content only; rejected items are reported in logs.

### One complete cycle

```bash
python3 script.py --once
```

Analyzes up to five candidates with the example configuration, publishes or
routes approved posts, saves history, and stops. Five analyses do not mean
five posts.

### Local continuous mode

```bash
python3 script.py
```

Runs immediately and waits 30 minutes after each completed cycle.
Press Ctrl+C to stop gracefully. Do not run locally and in the cloud at the
same time because their histories can diverge and posts can repeat.

## Optional editorial review channel

To review sensitive material before public publication, create a separate
private Telegram channel, add the bot with posting permission, and set
telegram_review_channel in .env (numeric chat ID or channel username).

In GitHub set TELEGRAM_REVIEW_CHANNEL as a repository variable.

Jobs, training, grants, business opportunities, funding/business news,
governance and public-sector items will be sent to that review channel
instead of the public channel. Other categories still publish automatically.
Review items manually and only share them publicly after checking official
sources. The application does not implement approval buttons or automatically
republish reviewed items. Items successfully delivered for review are tracked
as processed, so they will not be sent to the public channel automatically.

Leave the setting blank if you prefer automatic public posting for all
categories. Every post includes a source-verification notice.

## GitHub Actions: MacBook can be switched off

1. Create a dedicated repository and upload the project files (including
   the hidden .github folder and .gitignore). Do not upload .env, venv,
   personal Telegram sessions or raw URL history.
2. Go to Settings → Secrets and variables → Actions → Secrets.
   Add TELEGRAM_BOT_TOKEN and OPENAI_API_KEY as repository secrets.
3. In Variables, add:

   | Variable | Value |
   |---|---|
   | TELEGRAM_CHANNEL_USERNAME | Your real @channel username or chat ID |
   | OPENAI_MODEL | gpt-4o-mini |
   | ENABLE_SCHEDULE | false initially |
   | TELEGRAM_REVIEW_CHANNEL | Optional separate private review chat ID/username |

4. Ensure repository Actions and the workflow's contents: write permission
   are permitted. Protected default branches may require an alternative state
   storage design.
5. Open Actions → Agentic AI Africa Intelligence → Run workflow.
6. Confirm offline tests pass, inspect the execution log and check Telegram.
7. When satisfied, change ENABLE_SCHEDULE to true.

The workflow starts at minute 7 and 37 each hour (UTC by default; minute 7 and
37 also align with Nigeria's WAT because the UTC offset is exactly one hour).
It runs only one cycle then stops. GitHub may delay or miss scheduled runs;
public repository schedules can be disabled after prolonged inactivity.
To pause, set ENABLE_SCHEDULE=false or disable the workflow. An already
running job must finish or be cancelled separately.

The workflow persists only hashed history even when the publishing step fails.
A failed history push can cause repeated delivery, so check the final step.

## Cost controls

The default is five candidate analyses per run, with 48 scheduled cycles in a
full day: at most 240 scheduled candidate analyses/day or 7,200 over 30 days
assuming every run executes and has enough candidates. Manual runs and previews
are additional. Rejected items count toward the analysis cap.

The lightweight default model is gpt-4o-mini. The application caps response
tokens at 500, logs reported input/output/total tokens, avoids analyzing
already processed links, and stops the cycle upon an API or output error
rather than repeatedly retrying. Set max_items_per_run in both .env and the
workflow to change the cap. These are not hard monetary spending limits.

Monitor API usage at https://platform.openai.com/usage and set appropriate
project budgets and alerts. Actual expenditure varies by model, prompt length,
article length, token usage and pricing. OpenAI API costs are separate from
ChatGPT and GitHub hosting. Public standard GitHub-hosted runner usage is
generally free subject to GitHub policies; private repository allowances vary.

## Safeguards and limitations

- HTTPS certificate verification uses system trust plus Certifi; feed response size is bounded.
- RSS items are untrusted, never executable instructions. Only fixed configured
  feed URLs are fetched; article links are not visited by the application.
- Output schema, field types, category-specific fields, text lengths and
  basic URL rules are checked in Python. Telegram text is HTML-escaped.
- The application only summarizes the supplied RSS text; Google News snippets
  may be too thin to support publication. Source names and links are not proof
  of authenticity. No live full-article verification or fact-checking occurs.
- Known stale dates are filtered; missing dates and actual application expiry
  cannot be determined reliably from all feeds.
- Site-scoped Google News feeds are discovery searches, not comprehensive
  official portals or guaranteed live feeds. Some official training portals and
  tender platforms need separate API integrations or manual monitoring.
- Duplicate tracking catches exact links and normalized identical titles, not
  paraphrased headlines. A crash after a successful send, network timeouts,
  duplicate jobs or a failed state commit can still lead to repeat posts.
- All information is informational; no legal, financial or investment advice.
- Prompt injection safeguards are partial; a strict schema does not guarantee
  factual accuracy, safe URLs, or editorial quality.
- Human verification is strongly recommended before offering paid reports or
  sharing high-impact regulatory, tender, grant, recruitment or funding claims.
- Check publisher terms and rights before commercial syndication; no long
  excerpts are requested. Use original analysis and link to sources.
- Keep credentials in local .env or encrypted GitHub repository secrets.
  Do not log or publish client data; never share bot/API credentials.
- No hosted dashboard, subscriber payment system, independently verified
  research database, semantic dedupe or guaranteed uptime is included.

## Future development

Persistent article database, source credibility and verification pipeline,
semantic duplicate detection, multi-source trend analysis, reviewed executive
briefings, opt-in newsletters, corporate dashboards and subscriber controls.

Agentic AI Africa connects AI builders, enterprise leaders, technology
professionals and creators with industry intelligence and practical opportunities.
