<!-- muse-chatgpt-bridge:cron-begin type=delegation-b1 -->
## Delegation (B1 — smart background delegation)

This task is class B1. Delegate to ChatGPT (via scheduled-advisor,
medium effort; escalate to high only if the judgment is genuinely
hard) **only when all of these hold**: (1) this run found a genuinely
new event, (2) deciding what it means needs complex judgment
(trade-offs, interacting constraints, contradictory sources), and
(3) quota policy and budget allow it. No new event, a simple result,
or a failed check → do not delegate; follow the task's normal
silent/report rules. The same event delegates once (de-duplicated by
event key). Never spend Credits. If quota is insufficient, skip
delegation silently and still deliver the task's own result.

Example shape (fictional): a daily software-version watch finds a new
major release with breaking changes → delegate an upgrade-impact
assessment. A day with no release → no call.
<!-- muse-chatgpt-bridge:cron-end type=delegation-b1 -->
