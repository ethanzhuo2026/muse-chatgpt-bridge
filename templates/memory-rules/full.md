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

- Only enable this section after explicit setup and opt-in. Native memory stays on. Daily conversation uses native memory +
  local cache + pending queue. **Never call Codex just to query or
  update Space memory**. Sync only on an explicit "sync memory" request
  or an approved schedule if the preset supports it. Missing data →
  state last successful sync time; do not fetch on demand.
- New facts/corrections: write native memory now, queue in pending
  (base version, key, source, time, deletion flag); remote updates at
  sync. Sync = pull pages, compare baseline/local/remote per key,
  push pending with guarded edits (`block_id` + `expected_hash`),
  read back to verify, refresh cache/manifest/last-sync, clear only
  verified items. Unresolvable conflicts keep both versions and are
  reported. Scheduled sync silent on success; failures reported.
- Records keep fixed key, value, status, source, update time; one
  current record per key; idempotent writes; never whole-page
  overwrite. Reasoning delegation never piggybacks a sync.
- **Sensitive topics off by default**, opt-in per topic. Never store
  passwords/tokens/cookies, full card numbers, document numbers, or
  scans. Page IDs live in local config only.
- `--approve-for-me` (Space writes): not enabled by default; first
  use needs explicit user consent and an isolated working directory.
  Keep all writes supervised until the acceptance checklist passes,
  including guarded conflict rejection. Follow the shared-memory skill.

Example (fictional): user says "I switched my home airport to
Springfield" → update native memory, queue `profile.travel.home_airport`
in pending, confirm locally; the Space copy updates at the next sync.
<!-- muse-chatgpt-bridge:end preset=full -->
