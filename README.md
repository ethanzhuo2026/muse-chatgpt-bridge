# Connect Muse and ChatGPT

[简体中文](OVERVIEW.zh-CN.md) · [Step-by-step setup](README.en.md) · [Instructions for Muse](INSTALL_FOR_MUSE.md)

This project gives Muse two core skills.

1. **Shared memory** — Muse and ChatGPT use your private ChatGPT Space to read and update the facts, plans and decisions you choose to share.
2. **Intelligent use of Codex** — Muse decides when to call on Codex to solve complex problems or help you weigh your options before making a decision.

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
| 4 · Set up shared memory | Guides you through creating a private ChatGPT Space, linking its pages and testing both directions. | Confirm the destination, choose what to share and approve writes. |
| 5 · Set a schedule | Suggests which existing tasks could use GPT and when memory should sync. | Approve individual task changes and the sync schedule separately. |

This is a **public beta**. If there is no private way to show a sign-in code, login stays pending. Never send a password or code in chat. If Space is unavailable, you can still use GPT advice once connected. Ask Muse what works and what still needs verification.

## How shared memory works

**Muse looks up memories in its own workspace. Both assistants can read the records you share in a private ChatGPT Space.** Each keeps its own built-in memory and chat history.

```mermaid
flowchart TB
    M["Muse"] <--> N["Built-in memory"]
    M <--> C["Local cache and pending changes"]
    C <-->|"Manual or scheduled sync"| S[("Shared memory · Private ChatGPT Space")]
    G["ChatGPT"] <-->|"Read and write with permission"| S
    classDef local fill:#eaf2ff,stroke:#5273ad,color:#172f53
    classDef shared fill:#def5e9,stroke:#25825d,color:#0d452e
    class N,C local
    class S shared
```

- **In Muse**, the local cache holds the last synced copy. Approved changes take effect locally right away. Looking up a memory in everyday chat uses no Codex quota.
- **In ChatGPT**, use the [instructions Muse gives you](modules/shared-memory/CHATGPT.md) to point it to the private index. ChatGPT can read or update the relevant page when authorized.
- **At sync**, Muse pulls changes from Space and writes back your approved updates. If both sides changed the same fact and disagree, Muse keeps both versions for you to resolve. Say “sync memory” or approve a schedule after testing. The default is four times a day.

### First-time setup

1. **Create the private Space.** Muse prepares nine blank pages by default. Five cover your background and work, communication preferences, projects and decisions, daily life and travel. The other four are the index, rules, test page and checklist. With approval, available tools can create them. Otherwise Muse guides you one page at a time.
2. **Connect both assistants.** Muse checks the links and sets up its local cache. Use a made-up entry to test both directions before adding personal information.
3. **Choose what to bring over.** Start empty or review selected facts from Muse and ChatGPT. A short summary is enough. No uploaded file or full chat export is required. Sensitive topics need separate approval and manual sync.

[Follow the setup guide](README.en.md) · [Get the ChatGPT prompts](modules/shared-memory/CHATGPT.md)

## How Muse decides when to ask GPT

Muse sends only the relevant context through Codex, checks the advice and replies to you.

| Level | When it applies | What Muse does |
|---|---|---|
| L0 | Simple requests with clear rules | Handles them directly. |
| L1 | Decisions with several options or constraints | Asks GPT to compare the trade-offs. |
| L2 | Complex technical work, conflicting evidence or high stakes | Requests deeper analysis and verifies the key findings. |
| L3 | You explicitly ask for maximum reasoning effort | Uses the highest tier supported by the bridge. |

You can also say “Handle it yourself,” “Ask GPT directly,” or “Have GPT check independently.”

**Scheduled tasks** follow a separate set of rules.

| Task | When GPT gets involved |
|---|---|
| **B0 · Fixed rules** | Never. Muse handles the task directly. |
| **B1 · Routine monitoring** | Only when a new finding needs judgment. This is the default. |
| **B2 · Priority tracking** | Only for agreed events, within a separate budget and effort policy. |

**Usage and cost.** A preview uses no Codex quota. The bridge checks quota before a call and skips duplicate events within a scheduled task. Advice and memory sync can use quota. Requesting more reasoning does not authorize paid Credits. A running call can cross a limit and incur charges. [Read the cost and privacy notes](docs/SECURITY.md).

---

**muse-chatgpt-bridge · v0.1.0-beta.8** is independent of Muse and OpenAI. Offline tests have passed. First-time setup, account compatibility and shared memory still need independent field testing.

[Troubleshooting](docs/TROUBLESHOOTING.md) · [Preview only](docs/PREVIEW.md) · [Architecture](docs/ARCHITECTURE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
