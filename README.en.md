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

If Muse cannot reach GitHub, attach the original [beta ZIP](https://github.com/ethanzhuo2026/muse-chatgpt-bridge/archive/refs/tags/v0.1.0-beta.8.zip) and send the message below. If the host blocks execution, stop and leave your existing setup intact.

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

## 4 · Build your shared memory

> Muse might ask, “I can prepare pages for your background, preferences, projects, daily life and trips. Would you like to start with these?”

1. **Confirm the destination.** Muse prepares an empty kit with an index, rules, the chosen topics, a test page and a checklist. Let it guide you through creating a private Space. Where tools permit, approve creation together. Otherwise follow the one-page steps.
2. **Connect ChatGPT.** Ask Muse for [the ChatGPT prompts](modules/shared-memory/CHATGPT.md). Use the continuing instructions with your private index link in relevant conversations. Muse handles page identifiers and the local copy. Never publish private links.
3. **Test both directions.** Ask ChatGPT to save a made-up phrase on the test page. Ask Muse to read it without telling it the answer. Approve a different test entry from Muse and ask a fresh ChatGPT chat to find it. Muse also checks repeats and conflicting edits.
4. **Choose what to keep.** Start empty or ask each assistant for up to five facts it can actually see. Approve just the entries you want. Review any disagreement. No export is needed. Sensitive topics require separate permission and manual sync.
5. **Check a real correction.** Choose one ordinary fact, update it and verify both assistants read the same value once. If you skip this step or a check fails, keep automatic writes off. Ask Muse what is pending.

## 5 · Decide what runs on a schedule

> Muse might ask, “I can keep checking prices on the same schedule and only ask GPT about new offers that need judgment. Should I update this task?”

Review each proposed change. Approve memory sync separately. You can schedule it four times a day or say “sync memory” whenever you need an update.

## What is ready?

Ask Muse, **“What works now, and what still needs verification?”** It should report installation, discovery in a fresh chat, account access and quota, a live GPT call, scheduled tasks and shared memory separately. For anything pending, ask for the next step.

For help, choose **Issues → New issue → Installation or compatibility**. Share only the version, symptoms and redacted messages. Keep personal data, credentials and logs private.
