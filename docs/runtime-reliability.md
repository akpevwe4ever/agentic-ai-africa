# Runtime reliability and delivery failure handling

## Unified execution and channel separation

The public publisher uses one serialized workflow with three scheduled runs
per week at 09:15 WAT on Monday, Wednesday and Friday. RSS is always enabled;
optional web research and Google Jobs join the same independent verification
and delivery pipeline when their explicit variables are true. The workflow
does not send candidates to a private editorial channel.

An unavailable search source does not block healthy independent sources.
An editorial model failure stops further news model calls in that cycle;
source-verified job and training candidates may still use deterministic
formatting. Missing or invalid shared history blocks automatic publication.

## Telegram connection test

GitHub Actions manual telegram-test mode sends a single connectivity message
to the configured PUBLIC channel. It does not call OpenAI, Tavily or SerpApi or
write processing history. The equivalent command is:

    python3 script.py --test

Use publish for actual verified news and opportunities; it may have charges.
The preview mode only checks direct publisher dates and writes no messages.

## Bounded read-only retry policy

Telegram getMe and getChat receive at most three attempts for transient
network and server failures. Retries use short backoff; explicit flood
control waits are only honoured within the ten-second limit. Credential or
certificate validation failures are not retried. TLS verification remains
enabled.

sendMessage is never automatically retried. Definite flood-control rejection
stops the cycle without recording an unaccepted send. Ambiguous delivery
holds the affected fingerprints to reduce accidental duplicate publication
and raises an error; the send may or may not have succeeded. A hold is
not evidence of successful delivery.

Lost history, concurrent local publishing or runner termination between
sending and recording can still cause duplicates. History merges run after a
live publisher step whether it succeeds or fails. No force push is used.
If a history merge fails, investigate before repeating publication.

## RSS and search limits

Google News RSS pacing is retained for connectivity diagnostics, but its
redirect links do not enter the automatic publisher. Direct publisher and
employer requests use bounded timeouts, known domains and validation.
Search flags permit at most one respective discovery request per cycle.
The publisher considers at most three verified candidates, and no live
delivery is routed to LinkedIn's editorial channel.
