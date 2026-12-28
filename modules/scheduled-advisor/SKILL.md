# scheduled-advisor

Smart delegation for background (scheduled) jobs: a scheduled job consults
the advisor only when a genuinely new event needs complex judgment — never
on a fixed "always ask" basis, and never for deterministic work. Budgets,
allowlists, and de-duplication are enforced by `scheduled_advisor.py`
(same directory); whether an event qualifies is the calling agent's
judgment. Configuration: `scheduled` section of
`templates/config.example.json`.

中文要点：后台任务只在「真有新事件 + 需要复杂判断」时才咨询；B0 永不调用；
预算、xhigh 白名单、去重由程序强制；无新事件、简单问题、故障本身都不调用。

## Job classes

Every scheduled job is classified in config `scheduled.jobs`; unknown jobs
default to `scheduled.default_class_for_new_jobs` (B1). Classify new jobs
when they are created — do not leave them unclassified by accident.

- **B0 — deterministic execution.** Fixed rules, scraping, checking,
  notifying. Automatic advisor calls are refused by the script. A B0 job
  that hits something odd reports it; it does not escalate itself into an
  analysis.
- **B1 — smart delegation (default).** Call only when both hold: (a) a
  genuinely new event (not a re-check of known state), and (b) the event
  needs complex judgment (multi-option trade-offs, conflicting evidence,
  high cost of a wrong call). No new event, a simple question, or a plain
  infrastructure failure → no call. Capped at L2 (high); xhigh is never
  available to B1. Monthly cap via the `b1` pool.
- **B2 — named pools.** Jobs that justify their own budget pool (e.g.
  `priority`, `standard`), each with a per-pool monthly cap, per-event-type
  levels (`levels`, falling back to `default_level`), and optionally
  deferral while quota recovers (`"deferrable": true` + `"task_type"`).

Prefer merging similar jobs and reusing an existing pool/cadence over
creating many near-duplicate scheduled jobs.

## Budgets (programmatically enforced)

Defaults from the example config — tune them to your own quota, and treat
the numbers as a budget you chose, not a guarantee of sufficiency:

- Monthly total cap across all background advisor calls
  (`scheduled.monthly_total_cap`, default 15).
- Per-pool monthly caps (`scheduled.pools.<pool>.monthly_cap`;
  defaults: priority 3, standard 5, b1 7).
- Daily cap for non-priority background calls
  (`scheduled.daily_cap_excluding_priority`, default 2), so a burst of
  routine jobs cannot drain the month in a day; priority-pool jobs are
  exempt from the daily cap but not from their pool/monthly caps.
- Monthly token soft-warning (`scheduled.monthly_token_soft_warn`,
  default 150,000): recorded in the audit log and stderr metadata when
  crossed. It warns; it does not block. Surface it to the user instead of
  silently continuing to spend.
- Successful, pending and uncertain background attempts hold budget.
  Pre-execution denials and waiting entries consume none.

## xhigh (L3) gate

Background L3 requires an allowlisted B2 job and an event type explicitly
mapped to L3. The allowlist defaults to empty. Neither an override nor a
default level can grant this permission.

## Event de-duplication

Every call carries `--event-id`, a fingerprint of the event being
analyzed. Use opaque non-personal identifiers. A reservation blocks a
concurrent attempt. An interrupted or uncertain execution requires review.
Quota rejections release the slot. Successful events remain occupied.
Choose fingerprints that change when the underlying facts
materially change — a fingerprint that never changes silently suppresses
genuinely new analysis, and one that always changes defeats the guard.

## Quota interaction and deferral

`scheduled_advisor.py` maps pool → quota caller (`priority` →
`background-priority`, B2 → `background-b2`, B1 → `background-b1`) and
`ask_codex.py` runs the quota pre-check; see the quota-manager skill for
the bands. On a quota rejection:

- Deferrable jobs (config `"deferrable": true`, or priority-pool jobs by
  default) are queued in the deferred queue with their `task_type`
  (validated against `quota.deferrable_task_types`) and the script exits
  **6**. The host scheduler arranges a one-off resume check at the
  expected recovery time; on resume, re-verify the facts, run one complete
  analysis from fresh evidence, and let the scheduler close it.
- Non-deferrable jobs exit **5**: degrade immediately — finish natively,
  send time-sensitive notifications now, do not wait and do not backfill
  analysis later.
- Background jobs never approve Credits spend for themselves.

## Exit codes

0 success (or mock success) · 2 empty package / mock refused · 4 rejected
by rule (B0, budget exhausted, duplicate event, xhigh not allowlisted) ·
5 quota-rejected, degrade now · 6 quota-rejected, deferred to wait ·
anything else passes through from `ask_codex.py`. A rejection is a normal,
reportable outcome — never retry around it by renaming the job or event.

## Concurrency and state

SQLite transactions protect budget reservations, event uniqueness and
deferred status changes. `calls.jsonl` receives one append per invocation
that reaches preflight and finishes. It never stores deferred questions.
Use the recovery procedure in README.md after interruptions.

## Test hooks

`--mock` requires `BRIDGE_TEST_MODE=1`. This validates invocation and
tier selection only. Offline integration tests use a local executable
fixture to exercise the actual scheduling and accounting paths.
