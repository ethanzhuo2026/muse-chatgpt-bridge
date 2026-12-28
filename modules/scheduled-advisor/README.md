# Scheduled advisor

Install [Standard](../../docs/INSTALL-PRESETS.md) and configure jobs using
[the example](../../templates/config.example.json). Run from this directory.

```sh
printf '%s' 'Fictional findings for review' | python3 scheduled_advisor.py \
  --job example-research-report --event-id report-01 --event-type major_event
```

The example selects L2. No job has automatic xhigh permission by default.
For L3, deliberately add a B2 job name to `scheduled.xhigh_allowlist`
and map an individual event type to L3 under that job's `levels`.
The optional `--level` cannot override either gate. Use opaque stable event
identifiers and provide all required evidence through stdin.

The result goes to stdout. Stderr contains safe JSON metadata. Exit codes
are 0 success, 1 execution or local failure, 2 invalid invocation or config,
3 recursion, 4 rule or duplicate rejection, 5 quota rejection without waiting
and 6 deferred. A test-only mock checks invocation wiring without spending,
reserving slots or testing the service.

## Recovery

1. On exit 6, arrange a host recovery check at the reported
   `expected_resume_ts`. Do not put the prompt in the scheduled command.
   Deliver the underlying alert immediately. Surface `notify_user` once.
2. Run `python3 ../quota-manager/quota_manager.py resume-check`. Schedule
   the next check for waiting entries. Review policy conflicts manually.
   On `credits_review_required`, leave the event in place and do not
   fetch evidence or dispatch. Run the check again after the user has
   reviewed and cleared the pause.
3. For `ready_to_resume`, obtain fresh facts from the original source.
   If they cannot be recovered, keep the item pending and report the problem.
   Pipe a new question to the scheduler with the same job and event ID.
   It restores the original tier and event type and checks current permissions,
   budget and quota. A successful call closes the queue entry automatically.
4. Inspect `queue` to see all statuses. To abandon obsolete waiting or
   ready work use `queue-set --job JOB --event-id ID --status cancelled`
   on the quota command. Completed and cancelled IDs are terminal.

## Interrupted calls

Use `python3 ../quota-manager/quota_manager.py unresolved` to list pending
and uncertain attempts. A pending attempt can still be active. Stop workers
and verify the actual outcome before resolving it. With the quota command,
use `resolve-event --job JOB --event-id ID --outcome completed` for a call
that ran, or `--outcome retry` only after confirming it did not run.
If the outcome remains unknown, keep the reservation. Retrying does not
launch inference by itself.

The authoritative database is `bridge.sqlite3` under the private state
directory. Successful events and unresolved calls occupy budget. The
append-only `calls.jsonl` is for diagnostics only. Never reset spending
limits by deleting state.
