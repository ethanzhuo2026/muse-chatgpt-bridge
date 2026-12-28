# quota-manager

Protects the user's ChatGPT subscription quota and Credits, prioritizing
the user's own direct use of ChatGPT. Reads quota only through the official
Codex App Server read-only methods (`account/rateLimits/read`, plus
`account/usage/read` for explicit usage questions). No inference, no
credential files, no unofficial endpoints. Script: `quota_manager.py`
(same directory). Configuration: `templates/config.example.json`
(thresholds, deferrable task types, resume buffer, timezone).

中文要点：额度保护优先保障用户本人使用；只读官方接口，不推理、不读凭据；
查询失败或数据不完整一律拒绝，绝不假定额度充足；默认不自动消耗 Credits。

## Answering quota questions

When the user asks about quota / usage / Credits / reset times / tokens,
run `quota_manager.py status` (add `--usage` only when they explicitly ask
for usage statistics). Report the 5-hour and weekly remaining percentages
and reset times in the configured timezone, the Credits balance, extra
reset opportunities, and `ordinaryUsageAllowed`. If you also report this
bridge's own call counts (from `<state_dir>/calls.jsonl`, split by
initiator), keep them clearly separate: account-wide usage is not the
bridge's usage, and other clients may also be consuming quota. Never
attribute the whole account's consumption to this bridge.

## Pre-call check (programmatically enforced)

The advisor performs preflight itself. Run a separate check before any
manual or scheduled memory sync.

```sh
python3 quota_manager.py check --caller memory-sync
```

Only exit 0 from a live check permits inference. Reject mock decisions.
Exit 5 reports a quota denial. Any other error also blocks delegation.
`ask_codex.py` already does this internally; `scheduled_advisor.py` maps
its pool to a caller (`priority` → `background-priority`, B2 →
`background-b2`, B1 → `background-b1`). A failed query or incomplete data
always rejects: never assume quota is ample.

## Dynamic policy (stricter of the 5-hour / weekly windows wins)

Thresholds come from config `quota.thresholds` (defaults shown):

- Remaining ≥ 30% (`full`): everything normal.
- 15–30% (`reduced`–`full`): foreground / B2 / priority / sync normal;
  background B1 paused.
- 5–15% (`minimal`–`reduced`): foreground essentials + priority-pool
  background only; memory sync deferred.
- 0–5% (below the default 5% foreground threshold): foreground calls are
  blocked even if the user explicitly requests GPT or xhigh. The only
  exception is separate, explicit per-call consent to possible Credits use
  (`--initiator user --allow-credits`), still subject to every other check.
  Background and sync have no such exception and stay paused.
- 0%, or `ordinaryUsageAllowed=false`, or `rate_limit_reached`: no
  automatic inference at all, including memory sync.

## Credits protection

- Never spend Credits automatically. Foreground use needs the user's
  explicit permission for that one call (`--initiator user --allow-credits` on the advisor).
  Background jobs can never self-approve Credits.
- Never buy Credits, enable auto-recharge, spend reset opportunities, or
  change billing settings.
- Real calls reconcile the Credits balance before/after
  (`credits_before` / `credits_after` / `credits_delta` in `calls.jsonl`).
  Unexpected drops or a failed post-check pause calls until review and
  `acknowledge-credits`. Other clients may also
  consume Credits — do not attribute it solely to this bridge.
- Honest limits: a pre-call check cannot prevent quota from running out
  mid-call, so zero Credits consumption cannot be guaranteed. Do not
  promise otherwise.

## Degradation when quota is tight

The primary agent completes what it can natively; never fabricate advisor
results, never stop monitoring, and time-sensitive notifications still go
out on schedule. Memory sync stays pending and is re-checked next cycle;
do not notify repeatedly within the same window. No high-frequency
polling: check quota only on user query or immediately before a model call.

## Smart wait / defer / resume

- Only task types listed in config `quota.deferrable_task_types`
  (default: `research-report`) may wait for quota recovery, via the
  deferred queue in `<state_dir>/bridge.sqlite3`. Use `queue` to inspect
  metadata. A waiting event consumes no budget and retains no question text.
- Everything else degrades immediately: B0 jobs are unaffected, B1 jobs
  finish natively without waiting or backfilling analysis later, and
  time-sensitive alerts notify now instead of waiting.
- `scheduled_advisor.py` enqueues deferrable jobs automatically on a quota
  rejection and exits 6; pending, uncertain and successful attempts block duplicate execution.
- Expected resume = the later `resetsAt` among constrained windows +
  `quota.resume_buffer_minutes` (default 3). The host scheduler should run
  `quota_manager.py resume-check` at that time; it re-queries real quota,
  marks due entries `ready`, or reschedules with `retry_count + 1` without
  repeat notifications. During a Credits pause, `credits_review_required`
  means to retain the entry without fetching facts or starting work.
  Recheck after user acknowledgement. Waits longer than `quota.notify_wait_hours`
  (default 24) notify the user once.
- On resume, re-verify the underlying facts before analyzing (sources may
  have changed while waiting). Send fresh facts to scheduled-advisor with
  the same job and event IDs. It closes the entry automatically on success.
- Foreground quota shortage: tell the user the expected recovery time and
  let them choose — wait, proceed natively, or authorize Credits. Never
  decide for them.
- Normal waiting is silent. Notify only when the wait exceeds the notify
  threshold, a time-sensitive opportunity is about to expire, an
  unrecoverable error occurs, a Credits decision is needed, or the final
  report is ready.

## Test hooks (never in production)

`QUOTA_MOCK_FILE=<json>` and `BRIDGE_TEST_MODE=1` together allow canned
quota reads. Either variable blocks external execution. A simulated decision
must never authorize real work. See the scheduled-advisor README for safe
handling of ambiguous outcomes.
