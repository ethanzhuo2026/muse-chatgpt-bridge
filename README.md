# Give Muse and ChatGPT a shared memory

[简体中文](OVERVIEW.zh-CN.md) · [Step-by-step setup](README.en.md) · [Instructions for Muse](INSTALL_FOR_MUSE.md)

Plan a trip in ChatGPT and pick it up in Muse. **Both assistants can use the facts, plans and decisions you save in a private ChatGPT Space.** When a choice gets complicated, Muse can ask GPT for a second opinion.

## Send this to Muse

```text
Help me install this project with all features.
Check my workspace first and show me what would change.
Guide me one step at a time when I need to sign in, approve something or create a page.
https://github.com/ethanzhuo2026/muse-chatgpt-bridge
```

You can skip the manual download and terminal commands. **No ChatGPT history export is needed.** You need a Muse workspace that can run programs and a ChatGPT account with Codex access. Shared memory also requires access to private ChatGPT Space pages. Muse checks what is available.

A new setup includes **shared memory, GPT advice, scheduled analysis and quota checks**. You control account access and what gets shared.

## What will I have to do?

| Step | Muse handles | You handle |
|---|---|---|
| 1 · Preview | Checks your workspace for conflicts and explains the planned changes. | Review the plan before approving installation. |
| 2 · Connect ChatGPT | Checks Codex CLI, the official tool Muse uses to consult GPT. Installs it with permission if needed. | Sign in and approve the device on the official site. |
| 3 · Try a question | Installs the features and checks whether a fresh chat recognizes them. | Open a new chat when asked. Decide whether to use some quota for a fictional test. |
| 4 · Set up shared memory | Prepares the pages, helps connect ChatGPT and tests both directions. | Confirm a private Space, choose what to share and approve any writes. |
| 5 · Set a schedule | Suggests which existing tasks could use GPT and when memory should sync. | Approve individual task changes and the sync schedule separately. |

This is a **public beta**. If there is no private way to show a sign-in code, login stays pending. Never send a password or code in chat. If Space is unavailable, you can still use GPT advice once connected. Ask Muse what works and what still needs verification.

## How shared memory works

Say you decide in ChatGPT to **take the train on Friday**. Ask ChatGPT to save that decision on your shared travel page. After the next sync, Muse can use it when you ask for a hotel near the station. If you later change the trip to Saturday in Muse, ask it to share the change. Once synced, ChatGPT can check the same record before updating the itinerary.

```mermaid
flowchart TD
    A["A decision in ChatGPT"] -->|"Save with permission"| B[("Your private ChatGPT Space")]
    B -->|"Read the relevant page"| C["ChatGPT uses the latest shared facts"]
    B -->|"Pull at sync"| D["Muse local copy"]
    D --> E["Everyday conversations in Muse"]
    E -->|"Approved changes"| F["Pending updates"]
    F -->|"Check and write at sync"| B
```

**What goes into the Space?** Muse prepares a private index, rules and five topic pages by default. They cover your background and work, communication preferences, projects and decisions, daily life and travel. A test page and a checklist bring the total to nine. You can start with fewer. Sensitive categories need separate approval and stay out of automatic sync.

**Already have memories?** Start empty or review a few facts from either assistant. Choose which ones to bring over. Muse flags disagreements for you. Each assistant keeps its own built-in memory and chat history.

**When does it update?** Everyday Muse chats use the local copy and pending changes. Say “sync memory” for a manual refresh. After testing, you can approve four syncs a day. ChatGPT needs access to the pages and instructions to use them. Muse gives you [a message to paste into ChatGPT](modules/shared-memory/CHATGPT.md).

**What still needs you?** Approve page creation and verify the first shared entry. If your account cannot create pages through tools, Muse walks you through them one at a time. Automatic writes stay off until the checks pass and you approve them.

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

**muse-chatgpt-bridge · v0.1.0-beta.8** is independent of Muse and OpenAI. Offline tests have passed. First-time setup, account compatibility and shared memory still need independent field testing.

[Troubleshooting](docs/TROUBLESHOOTING.md) · [Preview only](docs/PREVIEW.md) · [Architecture](docs/ARCHITECTURE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
