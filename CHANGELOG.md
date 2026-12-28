# Changelog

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
