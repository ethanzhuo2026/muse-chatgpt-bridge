# Changelog

## 0.1.0-beta.8 · Guided shared memory

- New installs prepare all four features. Upgrades preserve installed modules.
- Muse prepares a private index, rules, five ordinary topic pages, a test and a checklist. Optional sensitive topics use separate pages and manual sync.
- English and Chinese prompts guide ChatGPT setup and optional review of selected history. No archive is required.
- A local helper binds page IDs, caches verified records, queues corrections, checks quota and compares read-backs. Unresolved edits stay pending.
- Muse applies remote edits and manages any approved job. Automatic sync stays off until reported tests and separate approvals. Live Space behavior, independent first installs and actual scheduling still need field testing.
- Pause existing jobs and review older pages before upgrading. Never overwrite an old cache or import earlier table formats automatically. See [upgrade instructions](docs/INSTALL-PRESETS.md).

## 0.1.0-beta.7 · First public beta

The first public build focuses on one question. Can a new Muse workspace produce a trustworthy preview before changing anything?

- **Choose a scope.** Lite covers chat and quota checks. Standard adds scheduled advice. Full includes experimental shared-memory instructions and blank templates.
- **Preview locally.** Confirm the active skills directory, injected MEMORY file and budget timezone. The installer supports upgrade, rollback and removal with retained user data.
- **Control delegation.** Muse chooses the task level. Python checks quotas, effort limits and background budgets. A SQLite ledger records reservations and holds uncertain attempts for review.
- **Protect user input.** The bridge sends only the selected question through stdin and excludes question and answer text from the operational audit.
- **Test offline.** The 88 bundled tests use isolated temporary workspaces, fake account responses and simulated CLI tools.

### Known limits

Independent first-time Muse installation, skill discovery, device sign-in, live account compatibility and Space synchronization need field testing. The quota check cannot guarantee zero paid usage. Native Windows is unsupported. Keep automatic delegation disabled if you cannot accept this risk.

[Start a preview](docs/PREVIEW.md) · [Installation guide](INSTALL_FOR_MUSE.md) · [Security](docs/SECURITY.md)
