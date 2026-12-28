<!-- muse-chatgpt-bridge:cron-begin type=delegation-b2 -->
## Delegation (B2 — named high-value task)

This task is class B2, pool `[pool-name]`, monthly sub-budget
`[N]` calls. Delegate only for these named event types:
`[e.g. major-version-release → high]`.
All other outcomes (no event, minor event, check failure) never
delegate. xhigh is allowed **only** for the event types listed above
as xhigh and enabled in both the job and event configuration. The default
allowlist is empty. Report the finding to the
user first and the delegated analysis second when the event is
time-sensitive. The same event delegates once. Never spend Credits.
If quota is insufficient, follow the scheduler result. Exit 6 queues
eligible work. Exit 5 means degrade immediately without later analysis.

Example shape (fictional): a travel-planning research watch finds
award space opening on a watched route → report the opening
immediately, then delegate a routing trade-off analysis at high.
<!-- muse-chatgpt-bridge:cron-end type=delegation-b2 -->
