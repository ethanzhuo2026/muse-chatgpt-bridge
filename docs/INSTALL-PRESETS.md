# Install presets

For new guided installs, Muse explicitly requests all four modules with
`--preset full`. The choices below are for custom setups and maintainers.
In beta.8 fresh installs default to Full. Existing installations retain their selected modules.
Use the installer to maintain the MEMORY block. Muse handles cron separately.

## Presets

| Preset | Modules | MEMORY.md template | Cron snippets |
|---|---|---|---|
| **Lite** | codex-advisor + quota-manager | `templates/memory-rules/lite.md` | none required |
| **Standard** | Lite + scheduled-advisor | `templates/memory-rules/standard.md` | `delegation-b1`, `delegation-b2`, `deferred-recovery`, `quota-guard` |
| **Full** | Standard + shared-memory (Experimental) | `templates/memory-rules/full.md` | Standard set + `memory-sync` |

- **Lite** — foreground delegation with quota protection. No
  background spending, no Space writes, no `--approve-for-me`.
- **Standard** — adds budgeted delegation from scheduled tasks
  (B0/B1/B2 classification, pools, de-duplication, deferral).
- **Full** — adds shared memory via a ChatGPT Space. Experimental:
  manual setup, read-only by default. Keep writes supervised. See SECURITY.md.

## Custom combinations: dependency validation

| Module | Requires | Notes |
|---|---|---|
| quota-manager | — | Stands alone: quota status + policy + deferred queue. |
| codex-advisor | quota-manager | The quota check is mandatory. |
| scheduled-advisor | codex-advisor + quota-manager | Background delegation needs both the invocation path and the budget/quota gates. |
| shared-memory | codex-advisor + quota-manager | May omit scheduled-advisor. Sync still needs a cron entry (or manual-only sync) and a pre-sync quota check. |

## Install a preset

Use a POSIX host with Python 3.9 or later, SQLite 3.30 or later through the
standard library, and local storage. UTC works without a timezone database.
Install system zone data for other IANA zones. Native Windows is untested
and unsupported. No pip packages or background daemon are required.

Follow [INSTALL_FOR_MUSE.md](../INSTALL_FOR_MUSE.md) for preview, the
approval sequence, CLI verification, user login, cron, acceptance and removal.
First confirm the actual skills directory `S` and injected MEMORY file `M`
in Muse. A verified layout uses `~/workspace/custom-skills` and
`~/MEMORY.md`. Run from a reviewed checkout with a trusted local CLI.
The example below is for a new installation with all modules with no saved
configuration. Set `ZONE` to the user's IANA budget timezone. Run the
preview first and check `configuration.timezone`.

Reinstalling with a retained config? Confirm the preset, use the original
config and ledger and omit `--timezone` in both commands to preserve the
saved value. For a managed upgrade, use the upgrade section below.

```sh
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --preset full --timezone "${ZONE:?}" --dry-run --json
```

Stop here for a preview request. Only after the user approves this plan
and local CLI checks, use the same source and settings to install and
verify the saved timezone.

```sh
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --preset full --timezone "${ZONE:?}" --apply --json
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --doctor --json
```

The installer copies both common files beside the selected skill directories
under `S`. It owns one marked block in `M`. Cron templates, references and
a private backup live under `.muse-chatgpt-bridge/` in the parent of `S`
unless a separate metadata root is supplied via `--target`. Repeat the
same arguments for all operations. Use `--target` alone only for the
original layout with both `skills/` and `MEMORY.md` under that root. Full installs the Space
instructions with sync disabled by default. Use a private local workspace.

## Upgrading an existing SQLite installation

Stop workers and keep the same private state directory. Preview with
`--upgrade --dry-run`. Apply with `--upgrade` only after checking the config,
CLI version and state path. Supported beta.2 through beta.7 config versions
migrate to `0.1.0-beta.8` without rewriting the ledger or audit. Installations made with beta.5 through beta.7 keep
their original path bindings. Use the exact same paths when upgrading.
If the beta.6 installer reports a layout mismatch or damaged manifest for
a beta.5 installation, keep all existing files. Check the installation
with the original beta.5 doctor, then preview a direct upgrade to beta.8.
If the checks still fail, stop and review the original manifest and paths.

With earlier manual installs, identify and back up all prior files, check for local edits
and ask the owner to reconcile old bridge skills, common files and marked
rules before installing. Never move user files automatically. The installer
cannot assert ownership of manual copies.
Pass the original config location explicitly when needed. Restore that
manual backup separately if reverting the transition.

## Upgrading from the original JSONL beta

Stop workers and keep a private backup. The old JSONL files can contain
questions, missing events and inconsistent pool assignments. The bridge refuses
to infer a reliable spending history from those files. There is no automatic
import. Reconcile pending work and already analyzed event IDs, retire obsolete
cron entries, and rebuild local settings from the new example. Remove legacy
pool membership lists and use the job's pool field. Remove `modules_dir`
and `quota.allow_credits_default`. Module discovery now uses siblings. Use one new private state
directory after reconciliation. Preserve the old state privately until any
questions about usage and recovery are resolved.

Keep scheduled delegation disabled with `scheduled.monthly_total_cap` set to
zero until a new budget period starts, or explicitly reduce caps by verified
prior usage. Do not replay previously completed events. Never point two active
installs at different state directories for one account.
