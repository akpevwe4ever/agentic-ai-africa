# Optional Tavily web discovery

Tavily is an alternative to OpenAI's web-research tool, not a second web
search running in parallel with it. The OpenAI editorial model still
summarizes verified news. Official job and training records use
deterministic fields and do not require an additional model request.
Direct publisher RSS and optional Google Jobs via SerpApi join the same
verification, duplicate detection, and three-candidate budget.

## Credentials

Use the API key already issued by Tavily. Do not paste it in chat, in a
command argument, in a repository variable, or in tracked files.
For local tests, edit the existing ignored .env file:

```dotenv
WEB_SEARCH_PROVIDER=tavily
TAVILY_API_KEY=
```

Fill the blank only in the local file. Verify with `git check-ignore -v .env`
and `git ls-files -- .env` (the latter should produce no output).

For GitHub Actions, add TAVILY_API_KEY as a repository **secret** under
Settings / Secrets and variables / Actions. Set the non-secret variables
WEB_SEARCH_PROVIDER=tavily and ENABLE_WEB_SEARCH=true. ENABLE_GOOGLE_JOBS
and ENABLE_LINKEDIN_DRAFTS stay independent. Set ENABLE_SCHEDULE=false while
deploying and testing; re-enable it only after a successful intentional run.

The old provider is still available as WEB_SEARCH_PROVIDER=openai
(the compatibility default when unset). There is no automatic provider
switch or retry when Tavily is unavailable. No extra package is needed;
the integration uses HTTPS with certificate verification and a bounded
JSON response.

## Test and publish

```bash
python3 -m unittest discover -s tests -q
python3 script.py --verify-tavily --web-topic agentic_ai
```

The second command makes one basic Tavily search and checks original sources
without creating an OpenAI client, contacting Telegram, or writing history.
It is not a free offline test. The search respects processing history.
No results is a valid outcome.

```bash
# Intentional local terminal-only preview (may use OpenAI credits)
python3 script.py --dry-run --web-search --web-provider tavily
# Intentional live public cycle, including optional Google Jobs
python3 script.py --once --web-search --web-provider tavily --google-jobs
```

Do not run local live publishing concurrently with a cloud publication.
The GitHub workflow publish mode respects the repository variables and
secret configuration; offline, preview and telegram-test do not call Tavily.

## Quality and budget

One basic search per enabled cycle asks for up to eight links with
date and supported-domain hints. Up to six distinct supported URLs are
examined by the independent source verifiers, stopping at three accepted
web candidates. The public cap is three TOTAL candidates across all sources.
Search-index dates, snippets, titles and answers are never substituted for
original publisher metadata or employer records. No unverified research is
sent automatically to either Telegram channel. Missing, stale or conflicting
original dates and unverifiable opportunity requirements are rejected.

A search timeout, quota error or missing credential does not prevent
healthy RSS or Google Jobs from continuing. A basic search normally costs one
Tavily credit, so seven scheduled weekly cycles consume at most seven basic
search credits each week for this integration, excluding manual runs.
Actual usage depends on the provider's billing and account plan.
See the [Tavily Search API reference](https://docs.tavily.com/documentation/api-reference/endpoint/search).
