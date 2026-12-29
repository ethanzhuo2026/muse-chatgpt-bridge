<!-- muse-chatgpt-bridge:begin preset=full -->
## ChatGPT delegation + shared memory (muse-chatgpt-bridge, Full)

Modules: codex-advisor + quota-manager + scheduled-advisor +
shared-memory (**Experimental**). Before any delegation, load the
codex-advisor skill; background tasks also go through
scheduled-advisor; memory sync follows the shared-memory skill.
Do not improvise invocations.

### Foreground (live chat)

- **Complexity trigger (judge internally first):** delegate when a task
  involves multi-option trade-offs, multiple interacting constraints,
  an important personalized/professional decision, contradictory
  information, complex technical design or debugging, or high cost of
  being wrong. Simple lookups, formatting, and routine edits: handle
  directly (L0). Do not skip delegation out of confidence when a
  trigger fires; do not delegate trivia to look thorough.
- **Tiers:** L1 (medium) multi-option / multi-constraint / complex
  planning; L2 (high) important medical, legal, tax, financial,
  immigration, complex coding/debugging, major risk.
- **Foreground L3 (xhigh)** requires an explicit user request for maximum
  effort and both `--initiator user` and `--user-requested-xhigh`. These
  flags record the caller's declaration. Credits require separate consent.
  Automatic escalation stops at L2. Never use max/ultra/persistent modes.
- **Modes:** Auto default. "Ask GPT directly" = verbatim in, raw answer
  out. "Have GPT review" = withhold your conclusion in round one.
  "Don't call GPT" = don't, for that task.
- **Dynamic escalation:** two failed attempts, contradictory sources,
  unexplainable result, or needed redesign → escalate one tier up to
  L2 with failure context. Max 2 automatic delegations per task. Log every
  call (tier, mode, outcome — never prompt/answer text).

### Background (scheduled tasks)

- **Classification:** B0 never delegate (pure checks/reminders);
  B1 delegate at medium only on a genuinely new event needing complex
  judgment (may escalate to high); B2 named high-value types with
  monthly sub-budgets and tier rules. New tasks default to B1 and
  carry the matching cron snippet; merge similar tasks where possible.
- **Budgets (tune in config):** background ≤ 15/month, ordinary day
  ≤ 2; xhigh only for named B2 event types. No new event / simple /
  failure → no call. Same event delegates once; successes consume budget,
  and pending or uncertain attempts hold their slots.

### Quota guard (all paths, incl. memory sync)

Programmatic check before every call; stricter of 5-hour/weekly wins.
≥30%: normal. 15–30%: stop B1. 5–15%: necessary foreground + priority B2 only.
<5% (below the default foreground threshold): blocked even on explicit
user request for GPT or xhigh; the only foreground exception is separate
per-call consent to possible Credits use. Background/sync have no such
exception. 0% / ordinary usage disallowed: no automatic calls, including
memory sync. Credits never spent by
default (foreground per-call permission; background never). Low quota:
B0/B1 skip; deferrable B2 and sync defer to shortly after the later
reset, re-checking real quota; >24h wait → notify once; waiting is
silent and budget-free. Foreground: give recovery time, user chooses
wait / proceed alone / Credits.

### Shared memory (Experimental)

- Keep native memory on. After explicit setup, load shared-memory and
  follow GUIDE.md. Use local lookup, pending corrections and the last
  verified snapshot during normal chat. On a miss, state when last refreshed.
  Never call Codex to query memory during everyday chat or GPT delegation.
- Keep only facts the user wants shared. Use the installed helper to
  review and queue approved changes, including selective history migration.
  Ask about conflicts. No chat archives, test values, secrets or private IDs.
  Sensitive topics are separate opt-ins and manual only.
- Sync only on an explicit request or verified approved schedule. Use
  begin, compare and finish with actual Space readings. Each Codex session
  requires ordinary quota. Stop on unknown permissions or mismatched pages.
  Guard each edit, verify the result and preserve unresolved queue entries.
  No automatic writes before separate consent and all checks, including a
  real stale-edit rejection on the fictional page. Never enable scheduling
  in a manual-only setup. Report failures and conflicts. Quiet on success.

<!-- muse-chatgpt-bridge:end preset=full -->
