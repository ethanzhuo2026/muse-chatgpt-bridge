# Let Muse and ChatGPT work together

[简体中文](OVERVIEW.zh-CN.md) · [Step-by-step setup](README.en.md) · [Instructions for Muse](INSTALL_FOR_MUSE.md)

Keep chatting with Muse as usual. **Share the preferences you choose with ChatGPT, and let Muse ask GPT for a second opinion when a decision gets complicated.**

## Send this to Muse

```text
Help me install this project with all features.
Check my workspace first and show me what would change.
Guide me one step at a time when I need to sign in, approve something or create a page.
https://github.com/ethanzhuo2026/muse-chatgpt-bridge
```

You can skip the manual download and terminal commands. **No ChatGPT history export is needed.** You need a Muse workspace that can run programs and a ChatGPT account with Codex access. Sharing preferences also requires ChatGPT Space. Muse checks what is available.

A new setup includes **shared memory, GPT advice, scheduled analysis and quota checks**. You control account access and what gets shared.

## What will I have to do?

| Step | Muse handles | You handle |
|---|---|---|
| 1 · Preview | Checks your workspace for conflicts and explains the planned changes. | Review the plan before approving installation. |
| 2 · Connect ChatGPT | Checks Codex CLI, the official tool Muse uses to consult GPT. Installs it with permission if needed. | Sign in and approve the device on the official site. |
| 3 · Try a question | Installs the features and checks whether a fresh chat recognizes them. | Open a new chat when asked. Decide whether to use some quota for a fictional test. |
| 4 · Share preferences | Supplies page templates one at a time and checks whether both assistants can read a test entry. | Create a private Space and its pages in ChatGPT. Choose what to share. |
| 5 · Set a schedule | Suggests which existing tasks could use GPT and when memory should sync. | Approve individual task changes and the sync schedule separately. |

This is a **public beta**. If there is no private way to show a sign-in code, login stays pending. Never send a password or code in chat. If Space is unavailable, you can still use GPT advice once connected. Ask Muse what works and what still needs verification.

## Shared memory · Tell them once

Tell Muse, “When you compare hotels, start with a table.” Muse can use that preference right away. If you choose to share it, the next sync writes it to your private ChatGPT Space. Ask ChatGPT to read the shared preferences before comparing hotels.

```mermaid
flowchart TD
    A["Tell Muse a preference"] --> B["Muse memory and pending changes"]
    B -->|"Save approved changes at sync"| C[("Your private ChatGPT Space")]
    C -->|"Refresh the local copy at sync"| B
    D["Decide something in ChatGPT"] -->|"Ask it to update the page"| C
    C -->|"Read when asked"| E["ChatGPT uses the preference"]
```

It works in the other direction too. Ask ChatGPT to save “Only show refundable rooms” on the shared page. After the next sync, Muse can filter the results accordingly.

- **Everyday chat** uses Muse memory, the last local copy and pending corrections. Looking up a preference does not need a Codex call on every message.
- **Say “sync memory”** to request an update. Once the checks pass and you approve a schedule, Muse can sync four times a day by default. If two edits conflict and the right answer is unclear, Muse keeps both and asks you.
- **You choose the scope.** Only shared entries travel through these pages. Your chat history and each assistant’s built-in memory stay separate. Shared memory is experimental. Writes and sensitive topics start disabled.

## How Muse decides when to ask GPT

Muse judges the task, sends only relevant context through Codex when needed, checks the advice and replies to you.

| Your question | What Muse does |
|---|---|
| “Which train arrives earlier?” | **L0 · Handle directly.** Compare the times. |
| “Is saving $30 worth a tight connection and a nonrefundable ticket?” | **L1 · Compare options.** Ask GPT to weigh cost, time and risk. |
| “Two refund policies disagree. Which applies here?” | **L2 · Investigate.** Check the evidence and flag remaining uncertainty. |
| “Use maximum effort for this review.” | **L3 · Maximum effort.** Available in chat only on an explicit request. |

You can also say “Handle it yourself,” “Ask GPT directly,” or “Have GPT check independently.”

**Scheduled tasks** have their own rules. Checking prices every day need not mean asking GPT every day.

| Task | When GPT gets involved |
|---|---|
| **B0 · Fixed rule** such as an alert below a price | Never. Muse checks the condition directly. |
| **B1 · Routine monitoring** such as a deal search | Only when a new finding needs judgment. This is the default. |
| **B2 · Priority tracking** such as an important rule change | Only for agreed events, within a separate budget and effort policy. |

**Usage and cost.** A preview uses no Codex quota. The bridge checks quota before a call and skips duplicate events within a scheduled task. Advice and memory sync can use quota. Requesting more reasoning does not authorize paid Credits. A running call can cross a limit and incur charges. [Read the cost and privacy notes](docs/SECURITY.md).

---

**muse-chatgpt-bridge · v0.1.0-beta.7** is independent of Muse and OpenAI. Offline tests have passed. First-time setup, account compatibility and shared memory still need independent field testing.

[Troubleshooting](docs/TROUBLESHOOTING.md) · [Preview only](docs/PREVIEW.md) · [Architecture](docs/ARCHITECTURE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
