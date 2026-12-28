<!-- muse-chatgpt-bridge:begin preset=standard -->
## ChatGPT delegation (muse-chatgpt-bridge, Standard)

Modules: codex-advisor + quota-manager + scheduled-advisor. Before any
delegation, load the codex-advisor skill and follow it; background tasks
additionally go through scheduled-advisor. Do not improvise invocations.

### Foreground (live chat)

- **Complexity trigger (judge internally first):** delegate when a task
  involves multi-option trade-offs, multiple interacting constraints,
  an important personalized/professional decision, contradictory
  information, complex technical design or debugging, or high cost of
  being wrong. Simple lookups, formatting, and routine edits: handle
  directly (L0). Do not skip delegation out of confidence when a
  trigger fires; do not delegate trivia to look thorough.
- **Tiers:** L1 (medium effort) multi-option / multi-constraint /
  complex planning; L2 (high) important medical, legal, tax, financial,
  immigration, complex coding/debugging, or major-risk questions.
- **Foreground L3 (xhigh)** requires an explicit user request for maximum
  effort and both `--initiator user` and `--user-requested-xhigh`. These
  flags record the caller's declaration. Credits require separate consent.
  Automatic escalation stops at L2. Never use max/ultra/persistent modes.
- **Modes:** Auto is default. "Ask GPT directly" = pass verbatim,
  return raw answer. "Have GPT review" = withhold your conclusion in
  round one. "Don't call GPT" = don't, for that task.
- **Dynamic escalation:** two failed attempts, contradictory sources,
  unexplainable result, or needed redesign → escalate one tier up to
  L2 with the failure context. At most 2 automatic delegations per task.
  Log every call (tier, mode, outcome — never prompt/answer text).

### Background (scheduled tasks)

- **Classification:** every scheduled task is B0 (never delegate:
  pure checks, reminders, status polls), B1 (delegate at medium only
  when there is a genuinely new event needing complex judgment;
  may escalate to high), or B2 (named high-value task types with
  their own monthly sub-budget and tier rules). New tasks default to
  B1 and must carry the matching cron snippet; prefer merging similar
  tasks over creating new ones.
- **Budgets (tune in config; defaults are conservative):** background
  total ≤ 15/month across pools, ordinary day ≤ 2; only B2 tasks
  may use xhigh, and only for their named event types. No new event,
  simple result, or a failure → no delegation. Report the finding
  first, analysis second, for time-sensitive alerts.
- **De-duplication:** the same event delegates once; pending and uncertain
  calls hold their slots until reviewed. Successful calls consume budget.

### Quota guard (both paths)

Checked programmatically before every call; stricter of 5-hour and
weekly windows wins. ≥30% remaining: normal. 15–30%: stop B1.
5–15%: only necessary foreground + priority B2. <5% (below the default
foreground threshold): blocked even on explicit user request for GPT or
xhigh; the only foreground exception is separate per-call consent to
possible Credits use. Background/sync have no such exception.
0% / ordinary usage not allowed: no automatic calls.
Credits are never spent by default (foreground: per-call permission;
background: never auto-approved). On insufficient quota: B0/B1 skip
without waiting; deferrable B2 work enters the deferred queue and
resumes once, shortly after the later reset time, re-checking real
quota first; if the wait exceeds 24h, notify once. Waiting is silent
and does not consume budget. Foreground: state recovery time and let
the user choose wait / proceed alone / spend Credits.

Example (fictional): a daily "software release watch" finds a new
major version with breaking changes → B1 event → medium delegation to
assess upgrade impact; a day with no release → no call, no message.
<!-- muse-chatgpt-bridge:end preset=standard -->
