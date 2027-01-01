# Optional Google Jobs discovery and employer verification

Google Jobs via SerpApi is an optional input to the unified publisher.
Enable it with ENABLE_GOOGLE_JOBS=true in GitHub Actions and add
SERPAPI_API_KEY as a repository secret. Keep it false when conserving quota.
The integrated workflow does not invoke the separate private-review script.

Each opted-in run searches once for a rotating career category. Search
results are discovery hints, not verified vacancies. Automatic publication
accepts only direct Greenhouse employer job URLs, matching employer/title
and listing ID, original employer publication within seven days, a relevant
role, explicit supported African or worldwide-remote location and no known
expired deadline. Direct employer API records are retrieved before delivery.
Aggregators, generic remote geography, stale and ambiguous records are
withheld rather than posted to either channel.

These checks establish that a listing was returned by the employer API
and support the displayed publication date and stated location; they do not
prove continued availability, work authorisation or visa sponsorship.
A deadline omitted by the employer is displayed as not specified.

The shared public processing history prevents repeat delivery where the
same URL or supported story fingerprint matches. A unified live run has a
shared cap of three candidates, not three per source; verified jobs use
deterministic source facts with no additional OpenAI call.

## Manual commands

```bash
# Unified intentional public cycle (one paid search, plus RSS)
python3 script.py --once --google-jobs
# Unified terminal preview (one paid search; no messages/history writes)
python3 script.py --dry-run --google-jobs
# Standalone broader, unverified manual research in the terminal
python3 google_jobs.py --query data
```

The standalone tool is available for manual research and can emit unverified
leads that the integrated publisher would withhold. It is not injected into
the LinkedIn editorial channel. Its explicit private send mode requires a
dedicated research channel and never falls back to the LinkedIn review ID.
Do not run the legacy standalone scheduled mode concurrently with the live
public publisher. Monitor the SerpApi account's actual quota.
