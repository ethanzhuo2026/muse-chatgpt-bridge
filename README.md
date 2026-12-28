# muse-chatgpt-bridge

![Public beta](https://img.shields.io/badge/public_beta-0.1.0--beta.7-7157C7) ![Python](https://img.shields.io/badge/Python-3.9%2B-276749) [![MIT](https://img.shields.io/badge/license-MIT-2877A8)](LICENSE)

**English** · [简体中文](README.zh-CN.md) · [Install with Muse](INSTALL_FOR_MUSE.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)

Let Muse ask a second model for help when a decision gets complicated. Muse gathers the evidence, consults ChatGPT through the official Codex CLI, checks the answer and stays responsible for any action you authorize.

**v0.1.0-beta.7 · Offline tests passed.** Live Muse integration, first-time sign-in and account compatibility still need verification. This independent project is unaffiliated with OpenAI or Meta.

**Try the public beta.** Open **Releases → v0.1.0-beta.7 → Source code (zip)**. [Attach the ZIP to Muse for a preview](docs/PREVIEW.md). You can stop before installation, sign-in or any Codex call. A blocked preview is useful feedback too.

## One decision, three outcomes

| Situation | What you should see |
|---|---|
| “Which train leaves earlier?” | Muse compares the two times directly. |
| “Is saving $30 worth a nonrefundable ticket and a tight connection?” | Muse can ask GPT to compare the risks, then check the details with you. |
| A monitor finds the same offer a second time | The scheduled advisor can reject the duplicate event before another call. |

[How requests flow](docs/ARCHITECTURE.md) · [Report an installation issue](docs/PREVIEW.md) · [Changes](CHANGELOG.md)

Muse judges complexity from the installed instructions. The Python code checks quota and enforces limits when a call reaches it. A script cannot ensure that Muse recognized every complex question.

## Preview from a repository link

Send the message below with the link to the v0.1.0-beta.7 release tag. For chat only, replace **Standard** with **Lite**.

> You may fetch the source from this link into a temporary directory. Follow INSTALL_FOR_MUSE.md, verify the revision and run only the local Standard preview. Report the version, budget timezone, proposed changes and any conflicts. Stop before installation, login, model calls, task changes or Space access.

For an offline preview, attach a reviewed copy and replace the first sentence with “Use only the attached source, without network access.”

Public downloads require no GitHub token. Keep credentials out of chat. Muse may need separate approval to run the preview. Check the paths and timezone before approving installation. Keep the reviewed copy for upgrades and removal.

| Preset | Includes | What still needs setup |
|---|---|---|
| Lite | Live advice and quota checks | Confirm the CLI, user account and model availability |
| **Standard** | Lite plus budgeted advice for scheduled tasks | Approve and verify selected task edits in Muse |
| Full | Standard plus experimental shared memory | Set up private Space pages and test access separately |

The bridge uses the Python standard library on a local POSIX filesystem with Python 3.9+ and SQLite 3.30+. Native Windows is unsupported. The default configuration expects Codex CLI 0.180.0. The installer checks a local executable and can suggest a separate installation. It never downloads the CLI or signs in for you.

For a new sign-in, Muse needs a private way to show the temporary code **only to you**. You approve in the browser. If that channel is unavailable, sign-in stays pending. Keep codes and credentials out of chat.

## Control cost and privacy

- **Live questions.** Simple requests stay with Muse. Automatic advice uses medium or high effort. Request xhigh explicitly. Asking for more reasoning never grants permission to use paid Credits.
- **Scheduled work.** A fixed check or reminder can run without delegating. Ordinary monitoring is eligible only when a new event requires judgment. The default caps are 15 background calls per month and 2 non-priority calls per day. No scheduled job has xhigh permission on a fresh install.
- **Low quota.** The lower remaining percentage of the two supported windows governs each call. Below the default 5% foreground threshold, even a direct request is blocked without separate permission for possible Credits use on that call. An invalid quota snapshot blocks all calls. Muse can continue its own work. Eligible background analysis can wait for a host-managed retry.
- **Paid use is still possible.** Other clients and calls in progress can consume the remaining quota. An unexpected balance drop or failed reconciliation pauses further bridge calls for review. If any charge is unacceptable, leave automatic advice disabled.
- **Context.** Only send the evidence needed for the task. The bridge keeps a local ledger and a diagnostic log without prompt or answer text. Read-only execution does not guarantee that every connected tool is blocked. Never share credentials, private installation backups or real logs in an issue.

Full provides a protocol and page templates for selected facts. It does not import chat history or automatically synchronize either assistant’s native memory. Space sync, sensitive recording and automated approval start disabled. Review the [experimental checklist](modules/shared-memory/space-templates/08-integration-checklist.md) before enabling any writes.

## Verify the setup

Report each result separately. A successful local installation confirms only the first step.

1. Check local files and CLI options.
2. In a fresh Muse session, verify that the selected skills are visible and the rules load once.
3. With permission, verify account access and the quota response.
4. With separate permission, send a fictional question for a live inference test. This can consume quota.
5. If task edits were approved, read back the scheduled tasks and compare the changes.
6. If experimental shared memory is enabled, verify Space sync separately.

For contributors, run the bundled offline suite from the project root.

```sh
python3 -B -m unittest discover -s tests -v
```

The beta.7 source archive includes 88 bundled tests using temporary workspaces and simulated services. No live account is needed for these tests.

[Presets and migration](docs/INSTALL-PRESETS.md) · [Settings](docs/CONFIGURATION.md) · [Architecture](docs/ARCHITECTURE.md) · [Security](docs/SECURITY.md) · [Example jobs](examples/example-jobs.md) · [MIT license](LICENSE)

[Contributing](CONTRIBUTING.md) · [Community guidelines](CODE_OF_CONDUCT.md) · [First preview](docs/PREVIEW.md)
