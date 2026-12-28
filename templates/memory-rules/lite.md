<!-- muse-chatgpt-bridge:begin preset=lite -->
## ChatGPT delegation (muse-chatgpt-bridge, Lite)

Modules: codex-advisor + quota-manager. Before any delegation, load the
codex-advisor skill and follow it; do not improvise the invocation.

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
- **Modes:** Auto is default. If the user says "ask GPT directly", pass
  the question verbatim and return the raw answer. "Have GPT review"
  means do not include your own conclusion in the first round.
  "Don't call GPT" means don't, for that task.
- **Dynamic escalation:** after two failed attempts, contradictory
  sources, an unexplainable result, or a needed redesign, escalate one
  tier up to L2 and include what failed.
- **Budget:** at most 2 automatic delegations per task by default.
  Log every call (tier, mode, outcome — never prompt/answer text).
- **Quota guard (quota-manager, checked programmatically before every
  call; the stricter of the 5-hour and weekly windows wins):**
  ≥30% remaining: normal. 15–30%: foreground normal.
  5–15%: only necessary foreground calls. <5% (below the default
  foreground threshold): blocked even if the user explicitly requests GPT
  or xhigh; the only exception is separate per-call consent to possible
  Credits use. 0% / ordinary usage not allowed: no automatic
  calls at all. Credits are never spent by default; foreground use
  needs per-call user permission. If quota is insufficient, tell the
  user the recovery time and let them choose wait / proceed alone /
  spend Credits. Other clients share the account — do not attribute
  all consumption to this bridge.

Example (fictional): "Which of these three laptops fits my docking
setup and travel weight limit?" → multi-option + multi-constraint →
L1 Auto delegation, then synthesize with the user's stated priorities.
<!-- muse-chatgpt-bridge:end preset=lite -->
