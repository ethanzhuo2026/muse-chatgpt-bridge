# Architecture for v0.1.0-beta.8

## From a request to a decision

```mermaid
flowchart TD
  M["Muse reviews the task"] -->|Simple or opted out| N["Answer in Muse"]
  M -->|Complex request| A["Prepare the minimum context"]
  M -->|New scheduled event| B{"Eligible, unique and within budget?"}
  B -->|Yes| A
  B -->|No| S["Skip the extra analysis"]
  A --> Q{"Quota and consent checks pass?"}
  Q -->|No| D["Hold, defer or continue locally"]
  Q -->|Yes| C["Codex CLI returns advice"]
  C --> V["Reconcile usage and verify evidence"]
  V --> R["Muse responds within your permissions"]
```

The scheduled route reserves capacity before checking account quota.
A user may authorize a single eligible foreground Credits exception.
The optional shared-memory protocol has its own setup and consent checks.

## Installation boundary

`install.py` computes a file plan for the confirmed custom skills directory
and injected MEMORY file. Metadata defaults to the skills directory's
parent. The manifest and journal record both absolute paths. Up to beta.4,
records are accepted only for the original single-root layout. From beta.5,
manifest validation checks both path bindings and the private references,
even when all files are under the same root.
It uses the same configuration validation as the runtime. The manifest
binds installed workers to one config and state directory, lists selected
modules and records hashes of owned files and the managed MEMORY block.
The managed copy of `bridge_common.py` embeds the metadata path. Losing
the private directory stops execution even with a custom skills path.
Manual copies keep the original configuration lookup. Public references
are installed privately and checked like other managed files.
The installer never starts the ledger or executes a delegation. Its doctor
probes local binaries with a temporary home. The runtime doctor's separate
job includes checking or creating the ledger. Muse owns task configuration,
account authorization and any Space acceptance testing.

`installer_fs.py` locks the metadata root and destination directories
during mutations. Only fixed payload keys can map to the confirmed paths.
It persists the old bytes, modes and expected new hashes before the first
replacement. Updates use same-directory temporary files, fsync and rename.
The pending journal becomes the last backup on commit. On failure or
interruption the reverse plan accepts only expected file states. A changed
file stops restoration. Stop workers for mutations since the set of files
changes one file at a time. See [the guide](../INSTALL_FOR_MUSE.md).

## What makes a decision

Muse applies the skill and the installed MEMORY block. It chooses L0 (no call),
L1, L2 or L3, selects Auto, Direct, Review or Native, and judges whether an
event deserves analysis. Automatic foreground calls stop at L2. The L3
gate requires a declared user initiator and explicit xhigh request. Muse
tracks the two automatic calls per task. Each audit ID identifies one call.

The Python commands share common runtime code. All use the standard library.

- `bridge_common.py` loads one validated configuration per invocation, resolves
  paths, validates the CLI version and provides safe command-line errors.
- `bridge_state.py` owns the private SQLite ledger and audit writer.
- `quota-manager/quota_manager.py` owns App Server reads, snapshot validation,
  quota decisions, queue operations and manual reconciliation. It runs alone
  with the two common files.
- `codex-advisor/ask_codex.py` owns the foreground command and shared execution
  function. A background identity is accepted only by the internal function.
- `scheduled-advisor/scheduled_advisor.py` selects a class, pool, caller and
  allowed effort, then calls the shared execution function in process.
- `shared-memory/memory.py` prepares topic pages and binds a private cache
  to the selected Space. It reviews approved candidate lists, holds pending
  corrections, compares the baseline with fresh page data and verifies
  supplied read-backs. A process lock serializes private file changes. An
  active round ID prevents overlapping rounds across separate invocations.
  The helper checks ordinary quota before a round. Muse owns remote tool
  calls, verification of permissions and actual job registration.
- The helper checks the identified table on each selected page. It rejects
  inconsistent links, missing rows, duplicate keys and changes outside the
  planned records. A disputed value stays pending alongside the current
  remote value until resolved. An interrupted round requires reconciliation.
  A schedule request records consent and reported tests. It cannot prove
  that a platform performed the tests or ran a job.

## Execution and failure boundaries

Scheduled work reserves a slot before the quota check. One validated
`account/rateLimits/read` result supplies the decision and starting balance.
The advisor sends the question over stdin to `codex exec --json --ephemeral`
in a private working directory with a read-only sandbox. It selects the last
completed agent message and requires a completed turn. It counts input plus
output tokens from structured usage when available. Cached input is already
included. Actual model and effort stay unknown without trusted evidence.

There is a separate post-call snapshot, including on timeout. A balance drop
without explicit authorization or failed reconciliation latches a local pause. Neither the CLI nor
the external account participates in a local database transaction. See
[Security](SECURITY.md) for the limitations.

## Durable state

Use a single private, local state directory per account for all cron workers
and foreground sessions. Sharing across machines or network filesystems is
unsupported. SQLite supplies transactions and unique constraints without a
daemon or third-party package. No database lock spans a network call.

- `bridge.sqlite3` stores attempts, deferred events and the Credits pause.
  An immediate transaction counts successful, pending and uncertain attempts
  by reservation time and recorded pool. A unique index prevents a second live
  attempt for the same job and event. Confirmed pre-execution failures release
  their reservations. UTC instants are compared to local midnight and month
  boundaries in the configured timezone. Priority bypasses only the daily cap.
- A single transaction records the outcome and corresponding queue transition.
  Success consumes the slot. A rejected quota check can transition to waiting.
  Missing completion evidence, a timeout or an abnormal CLI exit leaves an
  uncertain outcome. Worker death can leave an attempt pending. Both hold the
  event for operator review. See the [recovery guide](../modules/scheduled-advisor/README.md).
- `calls.jsonl` is an append-only diagnostic log. The writer serializes a
  single append under the same database's write lock, after committing the
  outcome. No backfill or log parsing occurs. An interrupted append can leave
  a missing or partial line. Restoring or editing the log cannot authorize
  another execution. Preserve the ledger and reconcile unclear results.
- Deferral stores only event metadata. The host re-fetches evidence. A ready
  item is offered again until claimed, except during a Credits pause.
  Recovery checks the pause inside the queue transaction. A worker with
  an earlier ready signal must also pass the pause check at reservation.
  Concurrent workers compete for the same reservation. On another rejection, the same row returns to waiting.
  A notification flag records the first threshold crossing, not delivery
  acknowledgement by the host.

This design deliberately favors operator review over blindly replaying a
possibly billed request. It cannot guarantee exactly-once external execution.

## Verification

Run `python3 -B -m unittest discover -s tests -v`. Each case constructs a
private temporary HOME, an isolated environment and an executable fixture.
The integration tests use real bridge subprocesses and simulated App Server
messages. They establish local behavior only. CLI availability, subscription
response compatibility, Muse skill loading and Space support require separate
deployment verification.
