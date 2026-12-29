# Configuration

The [installer](../INSTALL_FOR_MUSE.md) creates a working config with no
example jobs. The [example](../templates/config.example.json) is for
reference. Keep the default home `~/workspace/muse-chatgpt-bridge-state`
private. See [installation and upgrade](INSTALL-PRESETS.md) before migration.

The installer selects `--config FILE` or the absolute path in `BRIDGE_CONFIG`, then
`$BRIDGE_HOME/config.local.json`, with an existing workspace
`config.local.json` as a fallback. Automatic adoption requires recognizable
bridge settings. A version or quota field alone is ambiguous. Confirm the
intended bridge file using `--config` in that case. A fresh file uses the home location
unless explicitly directed elsewhere. Repeat custom path arguments for
upgrades and rollback. Managed workers use the absolute config and ledger
directory in the manifest. The installed loader records where the manifest
must be found. Missing metadata, a pending transaction or a version mismatch
stops workers before they open a ledger. Restore the original private
metadata directory in place if it was omitted during a backup restore.
For managed workers, conflicting config, state, CLI and timezone overrides
are rejected. The installer's doctor uses the same policy. Keep the same
home and settings across workers. A different `BRIDGE_HOME` cannot redirect
a managed worker's ledger.

Without explicit settings, fresh installs infer language from the process
locale and timezone from `BRIDGE_TIMEZONE`, `TZ` or the system zone, falling
back to English and UTC. For a new configuration, Muse should pass the
user's intended IANA budget timezone to both preview and apply. On
reinstall or upgrade, omit `--timezone` to preserve existing settings.
Compare `configuration.timezone` in the preview and post-install doctor.
The doctor command reads the configuration and rejects `--timezone`.
Use `--language`, `--timezone`, `--model` (all three tiers), `--cli` and
`--cli-version` to select preferences explicitly. The installer preserves
existing settings and migrates compatible beta.2 through beta.7 versions to
beta.8 before validation. Unknown versions stop the operation.

For manual installs, an explicit `BRIDGE_CONFIG` selects exactly that file. A missing explicit file
stops the command. Otherwise the bridge checks the home file, then the project
root file one level above the directory containing `bridge_common.py`, then
built-in defaults. The first file found wins. Unknown keys, duplicate keys,
invalid types and unsupported configuration versions stop startup.

Omitted settings keep their defaults. Nested objects merge, except that
`scheduled.jobs` and `shared_memory.pages` replace their maps. Lists replace
lists. No fictional jobs are built into the program.

## General

The environment overrides in this table apply to manual runs. Managed
installs require overrides to match the selected settings.

| Key | Default or rule |
|---|---|
| `version` | `0.1.0-beta.8` |
| `state_dir` | Bridge home. Override with `BRIDGE_STATE_DIR` |
| `timezone` | `UTC`. Override with `BRIDGE_TIMEZONE`. Named zones need system timezone data |
| `language` | `en`, a preference for Muse |
| `codex.cli_path` | Absolute path to the standalone executable. `BRIDGE_CODEX_CLI` wins |
| `codex.cli_version` | Exact version checked against local `--version`. The example uses `0.180.0` |
| `codex.workdir` | Dedicated private working directory, defaults to `advisor-workdir` under state |
| `models.L1.model`, `models.L2.model`, `models.L3.model` | Replace the example model with a supported subscription model |
| `models.<level>.effort` | Fixed to medium, high and xhigh respectively. Mismatched tiers fail validation |

Paths may start with `~/`. Use absolute paths after expansion. Keep the same
configuration and state location in interactive and scheduled sessions.
L0 and Native do not invoke a Python command. Automatic foreground
escalation stops at L2. For an explicit user request for xhigh, use
`--level L3 --initiator user --user-requested-xhigh`. These flags record
the caller's declaration. Spending Credits requires separate permission.

## Quota

The lower remaining percentage of the two supported windows controls admission.
Thresholds are integer percentages ordered from 1 through 100.

| Key | Default | Effect |
|---|---:|---|
| `quota.thresholds.full` | 30 | Minimum for background B1 |
| `quota.thresholds.reduced` | 15 | Minimum for ordinary B2 and memory sync |
| `quota.thresholds.minimal` | 5 | Minimum for ordinary foreground and priority B2 |
| `quota.deferrable_task_types` | `["research-report"]` | Eligible waiting work |
| `quota.resume_buffer_minutes` | 3 | Added after the last reset constraining that caller |
| `quota.notify_wait_hours` | 24 | Notify once if projected total wait exceeds this duration |

Missing or invalid quota data denies all inference. There is no standing
Credits permission. A foreground exception requires explicit permission for
the current call and both `--initiator user` and `--allow-credits`.

## Scheduled

| Key | Default | Effect |
|---|---:|---|
| `scheduled.monthly_total_cap` | 15 | All pools combined |
| `scheduled.daily_cap_excluding_priority` | 2 | All pools except priority |
| `scheduled.monthly_token_soft_warn` | 150000 | Warn on crossing based on reported tokens |
| `scheduled.pools.<name>.monthly_cap` | priority 3, standard 5, b1 7 | Cap for each pool |
| `scheduled.default_class_for_new_jobs` | B1 | B0 disables unknown jobs |
| `scheduled.jobs` | `{}` | Map job identifiers to policies |
| `scheduled.xhigh_allowlist` | `[]` | B2 jobs permitted to use explicitly mapped L3 event types |

Caps are nonnegative integers. A zero monthly total disables all background
delegation. Each job has a `class`. B0 and independent system jobs cannot
delegate. B1 always uses the b1 pool. B2 requires one `pool` other than b1.
A job's `default_level` can be L1 or L2. Its `levels` maps event types to
tiers. Even an explicit L3 override requires both an allowlisted job and an
event type mapped to L3. Priority jobs default to `deferrable: true` with
`task_type: "research-report"`. Set both explicitly for clarity.

Use short opaque labels for jobs, event IDs and types. They must start with
an ASCII letter or digit and contain at most 128 characters from letters,
digits, dot, underscore, colon and hyphen. Never use a question or personal
information as a label.

## Experimental shared memory

Use the installed shared-memory GUIDE.md. Fresh installs leave
`shared_memory.enabled` false. After approval the helper's `connect` command
records the private Space ID, root and unique page IDs in the local config
and initializes a private cache. Enabling local use does not enable writes
or a scheduled job. Keep `shared_memory.cache_dir` empty for the default
`shared-memory-cache` under the private state directory. A custom cache must
be a separate owner-only subdirectory of state, outside the advisor workdir.
Only a managed installation can use live state commands. The format 1 table
marker is required. Reconcile legacy layouts by hand before any import.

The example `shared_memory.sync_times` lists four local times. They do not
create cron entries. Leave `sensitive_topics_auto_record` false. Explicit
per-topic choices belong in `shared_memory.sensitive_topics`, initially empty.
`shared_memory.approve_for_me_consent` defaults to false. A stored Boolean
alone never authorizes a tool. Read [Security](SECURITY.md) before any writes.
