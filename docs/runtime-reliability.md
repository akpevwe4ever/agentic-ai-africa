# Runtime reliability and delivery failure handling

The public RSS publisher, optional OpenAI web discovery and Google Jobs
private review run in the existing serialized Actions workflow.

## Telegram connection test

Use the GitHub Actions manual mode `telegram-test` to send one test message
to the validated private review channel. It does not fetch RSS, call OpenAI
or SerpApi, publish to the public channel, or write processing history.

The local equivalent is:

    python3 script.py --test-review

A successful local test is not proof of cloud-runner connectivity.

## Bounded read-only retry policy

Telegram getMe and getChat receive at most three attempts for transient
network and server failures. Retries use short backoff; for an explicit
flood-control delay, the adapter only retries within its ten-second limit.
Longer delays are not shortened. Credential failures and certificate
validation failures are not retried. TLS verification remains enabled.

sendMessage is **never automatically retried**. A definite flood-control
rejection stops the sending cycle without recording the rejected item.
An interruption after a send attempt can mean either that delivery failed
or that the message arrived but its confirmation was lost. In production,
that candidate's fingerprints are held in the shared history, and the
cycle reports an error. Confirm the outcome in Telegram manually.

This conservative policy reduces accidental duplicates but can suppress
a message that was actually never delivered. Only confirmed deliveries are
counted as successful. A hold is not evidence of delivery. Preview/test
modes do not write holds. Lost history, concurrent local publishing, or a
runner termination between sending and recording can still cause duplicates.

## RSS host pacing

Google News feed requests are serialized per cycle, with at least one
second between starts. If the host returns HTTP 429, remaining Google News
feeds are skipped for that cycle, while independent feeds can continue.
No immediate retry storm is attempted. The cooldown is per cycle and is not
a cross-run quota tracker; persistent provider rate limits may still require
fewer feed requests or a longer schedule.

## Independent discovery steps

When the checked RSS publisher fails, Google Jobs may still run on its
normal opted-in schedule. It validates its own private Telegram destination
before spending a search slot. A failed history-validation step still
prevents publication and subsequent discovery. The history merge runs after
publisher success or failure. No credentials or private candidate contents
are added to public logs or raw history.

If the history merge fails, investigate before repeating live publication.
This is best-effort delivery, not a guaranteed exactly-once service.
