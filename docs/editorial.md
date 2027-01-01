# LinkedIn editorial workflow

The optional editorial application develops original technical, business and
educational commentary, with branded visuals. It is separate from public
Telegram intelligence and never automatically receives unverified research.
LinkedIn publication is manual, after review of both the article and graphic.

## Configuration

Use the existing ignored local `.env`:

- `telegram_bot_token`: bot with permission to send to the private editorial channel
- `linkedin_review_chat_id`: the private editorial destination (not the public channel or separate research-preview channel)
- `openai_api_key`: API credential
- `linkedin_model`: a compatible model available to the API account

Install the public dependencies first. If needed for the editorial environment:

```bash
python3 -m pip install "Pillow>=10.1,<13" "httpx[socks]>=0.27,<1"
python3 -m pip check
```

## Editorial scope

| Edition | Focus |
| --- | --- |
| Monday | Enterprise AI, agentic systems, RAG, workflow integration, evaluation, security and engineering |
| Friday | African and global AI industry, business, investment, startups, governance and professional development |

News-based drafts use original publisher metadata with checked publication dates.
Optional Tavily discovery is limited to one basic request when fewer than two
RSS candidates pass verification. Search snippets are not used as evidence. Educational drafts use a
topic bank. Unsuitable output may be skipped. The editorial system checks
structured content and references, but human verification remains necessary.

## Local operations

```bash
# Syntax and offline editorial self-tests
python3 -m py_compile linkedin_drafts.py review_base.py
python3 linkedin_drafts.py --self-test

# Discover the private editorial destination
python3 linkedin_drafts.py --discover

# Send a private connectivity test and sample graphic (no model generation)
python3 linkedin_drafts.py --test

# Inspect publisher links or RSS evidence (no model generation)
python3 linkedin_drafts.py --check-links
python3 linkedin_drafts.py --evidence
```

The bot needs a channel-post update to discover a destination. A reachable
publisher URL is not proof of the article's accuracy.

### Generate and review a draft

```bash
python3 linkedin_drafts.py --preview --edition monday
python3 linkedin_drafts.py --preview --edition friday
# Educational mode instead of news discovery
python3 linkedin_drafts.py --preview --edition friday --education-only
```

Run only the desired command. Model generation may incur API charges. Preview
generates local output; it does not publish to LinkedIn or the public Telegram
channel. On macOS, open the exact draft folder printed by the application.

| Draft file | Purpose |
| --- | --- |
| `post.txt` | Proposed LinkedIn post |
| `graphic.png` | Locally generated infographic |
| `comment.txt` | Source references when applicable |
| `review.txt` | Private editorial and evidence notes |
| `meta.json` | Duplicate tracking metadata |

Review source claims against the original publishers, check technical accuracy,
edit the writing and visual where necessary, and reject unsuitable drafts.

### Replay or deliver

```bash
# Reprocess the latest compatible saved AI response without a new model request
python3 linkedin_drafts.py --replay

# Deliver an existing reviewed preview to the private editorial channel
python3 linkedin_drafts.py --send-preview "drafts/EXACT_DRAFT_FOLDER"

# Generate and send one new edition for private review (paid generation)
python3 linkedin_drafts.py --edition monday
```

Private delivery is not public approval. Publication on LinkedIn remains
manual. Generated drafts, saved model responses and private editorial history
should stay outside Git.

Use `--web-search` to opt into Tavily locally, with `TAVILY_API_KEY` in `.env`.
For cloud use, add the `TAVILY_API_KEY` secret and set
`ENABLE_LINKEDIN_WEB_SEARCH=true`. Leave it false to avoid search charges.

## Optional cloud automation

The separate `.github/workflows/linkedin-drafts.yml` supports offline
validation and private draft generation. It is intended to remain disabled
for scheduled runs unless explicitly enabled with the repository variable
`ENABLE_LINKEDIN_DRAFTS=true`.

| Repository configuration | Type |
| --- | --- |
| `TELEGRAM_BOT_TOKEN`, `OPENAI_API_KEY`, `LINKEDIN_REVIEW_CHAT_ID` | Secret |
| `LINKEDIN_MODEL`, `ENABLE_LINKEDIN_DRAFTS`, `ENABLE_LINKEDIN_WEB_SEARCH` | Variable |

The configured editorial schedule is Monday and Friday at 09:00 WAT
(08:00 UTC). This is independent of the public intelligence schedule.
Select the manual `offline` mode for tests, or `draft` for an intentional
private draft generation. GitHub Actions timing is not guaranteed.
