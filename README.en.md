# Set up Muse and ChatGPT together

[Overview](README.md) · [简体中文](README.zh-CN.md)

**Send the message below to Muse.** It will walk you through the steps that need your input. You can leave the terminal commands to Muse.

```text
Help me install this project with all features.
Check my workspace first and show me what would change.
Guide me one step at a time when I need to sign in, approve something or create a page.
https://github.com/ethanzhuo2026/muse-chatgpt-bridge
```

## 1 · Review the plan

> Muse might ask, “May I check your workspace and show you what would change?”

The preview reads local settings and the memory file to check for conflicts. It leaves the workspace unchanged. Review the features, any previous installation and the timezone used for daily limits before approving installation.

If Muse cannot reach GitHub, attach the original [beta ZIP](https://github.com/ethanzhuo2026/muse-chatgpt-bridge/archive/refs/tags/v0.1.0-beta.7.zip) and send the message below. If the host blocks execution, stop and leave your existing setup intact.

```text
Use the attached instructions to preview all features, including shared memory.
Show me the plan and wait for approval before installing.
Then guide me through sign-in, testing and Space setup.
Ask before accessing shared pages or changing scheduled tasks.
```

## 2 · Connect your account

> Muse might ask, “I need Codex CLI to connect to ChatGPT. May I install it in this workspace?”

Muse can reuse a trusted compatible installation. If it needs to install Codex, it should explain the source and ask first. Sign in on the official site and confirm your account and device. Enter any temporary device code only on the official verification page. **Never send a code, password or sign-in screenshot in chat.**

If Muse has no private way to show the code, leave sign-in pending. If you are already signed in, have Muse verify the connection and available quota with your permission.

## 3 · Check that it works

> Muse might ask, “Can you open a fresh chat to see whether the new features appear? May I try a fictional question with GPT? It will use some quota.”

You can decline the live test. In that case, the connection remains unverified. Approving a test does not authorize paid Credits.

## 4 · Try sharing one preference

> Muse might ask, “Do you see Space in ChatGPT? If so, please create a private Space and tell me when it is ready.”

1. Muse supplies templates for the index, memory rules, preferences, projects and a test page. Create one page at a time.
2. Keep the pages private. Let Muse confirm their locations and check read access. Approve a test write separately. Never post private page links on GitHub.
3. Ask ChatGPT to put a made-up phrase such as “blue kite” on the test page. Ask Muse to sync and read it back without revealing the answer. Then have Muse change the phrase and ask ChatGPT to read it in a fresh chat.
4. After the read, write, repeat and conflict checks pass, verify one non-sensitive preference you want to share. Leave automatic writes off until the checks pass and you approve them.

If Space is unavailable or the two sides disagree, ask Muse where it stopped. Keep unsynced changes local.

## 5 · Decide what runs on a schedule

> Muse might ask, “I can keep checking prices on the same schedule and only ask GPT about new offers that need judgment. Should I update this task?”

Review each proposed change. Approve memory sync separately. You can schedule it four times a day or say “sync memory” whenever you need an update.

## What is ready?

Ask Muse, **“What works now, and what still needs verification?”** It should report installation, discovery in a fresh chat, account access and quota, a live GPT call, scheduled tasks and shared memory separately. For anything pending, ask for the next step.

For help, choose **Issues → New issue → Installation or compatibility**. Share only the version, symptoms and redacted messages. Keep personal data, credentials and logs private.
