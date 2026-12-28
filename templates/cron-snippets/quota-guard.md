<!-- muse-chatgpt-bridge:cron-begin type=quota-guard -->
## Quota guard

Delegate B1/B2 only through scheduled-advisor. Its programmatic quota
decision uses the stricter window and the configured caller threshold.
At the default thresholds, B1 needs 30% remaining, ordinary B2 needs
15%, and priority B2 needs 5%. A failed check forbids inference.
Never authorize Credits or enable test variables in a scheduled task.

Always deliver the task's time-sensitive finding. On exit 5 finish
natively. On exit 6 schedule a deferred check and keep the event ID.
On uncertain execution, report the need for review without retrying.
<!-- muse-chatgpt-bridge:cron-end type=quota-guard -->
