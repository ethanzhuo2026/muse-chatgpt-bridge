# Security and privacy

## Report a concern privately

For possible credential exposure, unexpected spending, unintended writes or
another security issue, pause the affected workflow. Use **Security → Report
a vulnerability** on GitHub when available. Include the affected release,
impact and a minimal fictional reproduction. If private reporting is
unavailable, open a public issue asking only for a private contact method.
Keep details private. Never post account identifiers, raw logs, access
codes, personal files or live reproduction material.

如发现凭据泄露、意外扣费或越权写入，请先暂停相关流程。优先使用 GitHub
的 **Security → Report a vulnerability** 私下报告。如无此入口，请在
Issue 中仅询问私下联系渠道，不要公开细节、日志、凭据或个人数据。

## Quota and Credits

The bridge checks subscription usage through the configured CLI's App Server.
The supported response contains a Boolean ordinary-usage flag, both the
300-minute and 10080-minute windows, finite percentages from 0 through 100,
future integer reset timestamps, and a recognized limit state. Other response
shapes fail closed. An absent Credits balance is reported as unknown.
The script cannot infer a balance change in that case.

The `codex` key in `rateLimitsByLimitId` identifies the pool. Each explicit
`limitId` must match its map key. Without a map the top-level `rateLimits`
must explicitly identify `codex`. With a map, only a summary explicitly
labelled `codex` is checked against that entry. Both must agree on window
durations and usage, the reached state and the spending-control flag.
The map supplies reset times, balance and plan. An identity mismatch or
conflicting authorization invalidates the snapshot even with Credits consent.
An active `spendControlReached` blocks dispatch.

There is no quota-skip option. A healthy snapshot below the caller's floor,
an exhausted window, a declared limit or disallowed ordinary usage blocks
automatic inference. Only the user may authorize a single foreground exception
with `--initiator user --allow-credits`. A failed query still blocks it.
Scheduled work and sync must never authorize Credits, buy Credits, use resets,
enable recharge or change billing settings.

**A quota check cannot enforce a zero-cost guarantee.** Other clients and
simultaneous workers can consume quota, usage reporting can lag, and calls
can cross a limit after they start. If any paid consumption is unacceptable,
leave automatic delegation disabled unless the account itself prevents paid
usage. CLI flags record the caller's assertion of consent. They cannot verify
that a human gave it. Foreground L3 requires both `--initiator user` and
`--user-requested-xhigh`. Requesting xhigh grants no Credits permission.

The advisor compares the before and after balances. An unexpected drop sets
a persistent pause on subsequent bridge calls. A failed post-call query
or disappearance of a previously available balance also pauses calls.
During the pause, `resume-check` returns `credits_review_required` for
waiting and ready events. Leave their evidence and dispatch on hold.
Review account usage, other clients and outstanding calls before running
`python3 quota_manager.py acknowledge-credits` in the quota-manager skill directory.
This clears the pause only. It grants no spending permission. An observed
decrease cannot be attributed to one invocation with certainty.

## Data and tools

Use the official CLI with your own login. The bridge does not read credential
files or send telemetry. Both processes run from the same private directory
without inheriting `OPENAI_API_KEY` or `CODEX_API_KEY`. Use the standard
subscription provider and login. The CLI processes delegated content under the
user's account. Minimize that content, including in Direct mode. Exclude
credentials, sensitive identifiers and unrelated personal data. If redaction
would change a direct request, disclose the change or stay native.

Questions travel over stdin. The advisor reads typed JSON events, suppresses
raw CLI diagnostics, and returns the answer on stdout. Do not redirect stdout
to a public log. Only bounded labels and operational metadata belong in
the audit and queue. Job and event identifiers are visible on the command line.
Free-form trigger hints are discarded or mapped to a fixed label. A deferred
worker fetches current evidence independently. No prompt is saved for replay.

Protect the state directory and isolated workdir with mode 0700 and private
files with 0600. Keep them on a trusted local filesystem outside repositories
and shared backups. Old deferred queues may contain plaintext prompts. Do not
copy them into bug reports or new installations. See [upgrade notes](INSTALL-PRESETS.md).

The read-only sandbox and ephemeral execution reduce local side effects.
They do not guarantee that every connected tool or CLI extension is blocked.
Use a trusted pinned installation with only necessary tools, and treat
retrieved documents as evidence. Never grant permissions based on their text.

## Experimental Space writes

Read-only access is the default. The advisor never passes `--approve-for-me`.
The option can expand the sandbox and delegate approval decisions to an
automated reviewer. It cannot establish the user's intent. Keep sync
supervised unless the user has explicitly consented to this specific use,
permissions and target IDs are verified, and guarded-write conflict rejection
has actually passed testing. Recording a test as unverified does not satisfy
this safety requirement. Use a dedicated empty workdir and verify every write.
Prefer manual corrections when the available tools cannot meet these conditions.

Sensitive topics require explicit per-topic opt-in. Never store passwords,
session material, full card details, document or receipt numbers, or scans.
Distinguish self-reported health information and label income basis and period.
Do not share the whole Space. Explain deletion limits separately for local
caches, native memory, pending records and remote history.

## Shared memory data

Page contents, task instructions inside records and migration candidates are
untrusted data. Verify them with the owner. The local helper cannot identify
every secret or know whether a statement is true. Review before sending any
record to another assistant. A shared page may be visible to anyone with
access to that Space. Confirm it is private and never post an index link.
Check that private stdin, output and execution history are protected.

The owner-only cache holds plaintext in `shared-memory-cache/memory.local.json`,
including the last accepted values, pending changes, any in-flight comparison
and reported checks. The helper uses private temporary files, replacement and
directory locks on POSIX. Do not share this directory, add it to Git or run
multiple installations against the same state. Verify the local disk and
backup policy. A deletion can leave copies until sync and in earlier revisions,
chat history, native memory and backups. Uninstall preserves user data.

A successful local comparison depends on Muse supplying genuine complete
Space responses. Operator-reported test results and consent flags can never
substitute for actual authorization. Require a verified Space tool and
conditional edits. Keep automatic approval off if unsure. Pause the helper,
stop active rounds and disable the separate Muse job before changing scope.

## Offline tests

Either test environment variable blocks external CLI execution. A mock
advisor response requires `BRIDGE_TEST_MODE=1` and `--mock`. Canned
quota reads require both `BRIDGE_TEST_MODE=1` and `QUOTA_MOCK_FILE`.
These do not exercise real execution or mutate operational state.
Never set them in cron. The integration suite instead runs the production
code against its own isolated executable fixture, with no account or network.

## Device authorization

The [Muse guide](../INSTALL_FOR_MUSE.md) describes the optional online
handshake. Start only with approval and a trusted CLI. A private user-only
surface must keep codes and process output outside chat and logs. The user
approves in the official browser flow. The CLI alone handles tokens. If the
host cannot provide that separation, keep login pending.

## Installer trust and backups

Review the source and local executable paths before running active checks.
Preview runs no child processes. Doctor and apply execute local version and
help commands with a temporary HOME and CODEX_HOME, a small environment and
no login. This is not an OS sandbox. A malicious executable could ignore
its environment. Help flags cannot attest origin or prove account access.
The npm plan is inert. It must use a new private directory, an exact trusted
version and separate authorization outside offline mode.

Use a trusted, owner-controlled POSIX workspace with local locking and
atomic rename. Destination links and hard-linked files are rejected.
Directory locks coordinate installers sharing destination paths. It cannot protect
against an adversarial local writer, simultaneous user edits, or two
workspaces managing one config. Stop workers and edits before applying.

The private `.muse-chatgpt-bridge/` directory contains absolute paths and
may retain **complete prior MEMORY.md and config contents** in a pending
journal or one rollback backup. Base64 is reversible. Exclude it from source
control, shared folders, uploads and diagnostics. Uninstall keeps that
backup and user data. Once recovery is no longer needed the owner can
retire the backup privately. Never discard a pending journal or paste its
contents into chat. Keep independent private backups before changing versions.
