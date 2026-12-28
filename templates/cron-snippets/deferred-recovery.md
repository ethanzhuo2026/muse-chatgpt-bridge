<!-- muse-chatgpt-bridge:cron-begin type=deferred-recovery -->
## Deferred recovery

Run `quota_manager.py resume-check`. On `credits_review_required`, leave
the event queued. Do not re-fetch evidence or dispatch work. Recheck after
the user reviews and clears the pause. For each `ready_to_resume` entry,
re-fetch and verify current facts from the original source. Do not
store questions in scheduler arguments, logs or the queue. Supply a new
question through stdin to scheduled-advisor with the same job and event ID.
It restores the saved level and event type, applies current guards and
closes successful work. Report the result as a deferred follow-up.

Arrange the next check for entries still waiting using expected_resume_ts.
Notify on notify_user only once. If evidence cannot be recovered or the
outcome is uncertain, report the problem and retain the entry for review.
Never spend Credits, replay an original alert or change an event ID to retry.
<!-- muse-chatgpt-bridge:cron-end type=deferred-recovery -->
