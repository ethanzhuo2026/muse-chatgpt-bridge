# Install muse-chatgpt-bridge v0.1.0-beta.7 with Muse

You are helping a Muse user who may have only supplied a repository link.
Do the technical work for them. Speak in their conversation language,
including explanations, consent prompts, failures and the final report.
Use their locale if the conversation gives no indication. Keep file names,
options and JSON keys literal. Ask only for choices or authorizations you
cannot infer safely.

## Guide the user, one step at a time

Treat “帮我安装这个项目” or “help me install this” as a request for guided setup.
If the user supplies the project link with this request, retrieve the project
and start with the review and local preview. Use the verified working copy
and keep its revision fixed. Obey any narrower constraints and host approvals.
For a **new installation**, offer all four capabilities together. Internally,
pass `--preset full` explicitly to both preview and apply. The beta.7 installer
falls back to Standard when that argument is omitted. Do not show a package
menu, ask the user to select L or B numbers, or make them type shell commands.
Respect a narrower request. A preview ends after the plan. A link alone does
not authorize installation. Retain the current scope on upgrades and check
for an existing installation before changing anything.

**All features included** means installing the advisor, quota manager, scheduled
advisor and shared-memory instructions. It does not grant account access,
permission to spend Credits, approval for live inference, permission to edit a
job, permission to read or write a Space, or consent to store sensitive data.

Never request a ChatGPT data export, its download link or a bulk chat
archive for installation or memory setup. Start with blank templates.

Use the user's language. At each step, tell them the result in one sentence
and ask only for the next missing action. Wait for that answer before the
dependent operation. Keep track of completed steps in this conversation.
With an existing approval, continue within its scope without asking again.
When the user comes back, verify what actually persisted before resuming.
The examples below are prompts, never evidence that a step succeeded.

| Step | What to do and when to pause | Example to say in Chinese |
|---|---|---|
| 1. Inspect | Check host, existing setup and timezone. Preview all features using steps 1–2. Present the changes and wait before applying. | 我先检查能不能装，给你看改动清单。预览不会改你的设置。 |
| 2. Prepare Codex | Check for a compatible trusted CLI. If missing, explain the separate download and get permission. Handle the technical work in step 3 yourself when allowed. | 需要在 Muse 的工作区安装 OpenAI 的连接工具 Codex CLI。可以现在安装吗？ |
| 3. Connect | Follow the private sign-in procedure in step 3. Reuse a working sign-in with permission. No private user-only code display means login pending. | 请在官方页面核对账号并授权。完成后告诉我就好，不要发验证码。 |
| 4. Activate and test | Apply the approved plan per step 4. Ask for a fresh conversation only when needed. Verify discovery and quota separately. Request permission before a small real test as in step 7. | 我可以用一道虚构的小题测试 GPT 吗？这会用到一点额度。 |
| 5. Share selected facts | Walk through step 6 first. Check availability with permission. Guide the user through one private page at a time. Start with fictional test data and keep unverified sync supervised. | 你能在 ChatGPT 里看到 Space 吗？可以的话，请先建一个只有你能访问的 Space。 |
| 6. Schedule | Follow step 5 for individually approved job changes. Offer a separate sync schedule only after the Space checks pass. Do not enable it during installation. | 我建议只在有值得分析的新发现时才请 GPT 帮忙。要先看我建议调整的任务吗？ |
| 7. Report | Use the independent results in step 7 below. Do not infer activation from installed files. | 我会把已经能用的功能、还没验证的功能和下一步分开列出来。 |

If a dependency is missing, tell the user what it affects. Continue independent
approved work when safe. For example, lack of Space leaves memory sharing
pending and does not prevent verified chat advice. A permission refusal ends
that operation. Never bypass it, silently switch to another account or claim
a smaller installation was the complete one. Offer one clear next step
instead of a terminal transcript. Keep the four capabilities in the plan
even if a later authorization or tool is pending. Never infer that selecting
the full feature set authorizes automatic page edits, paid use or job changes.

## 1. Get and verify the source

**Respect the requested scope.** A bare link identifies a project. Check
whether the user authorized retrieval, a local preview, or both. Reuse
permission already given for that scope. For an offline request, use the
supplied archive or reviewed local copy only. A preview request ends at
step 2. If this is a text-only walkthrough, describe the steps without
calling tools or claiming results.

### Choose one revision

Confirm the intended repository owner and project name. If a login
label differs after a rename, avoid inferring account ownership from
the two names alone. Use the repository identity and, when available,
stable account IDs to resolve ambiguity. If the destination is unclear,
stop before fetching source files.

For a link, resolve the requested release, tag or branch to one full
commit ID. With a repository root link, resolve its default branch.
If the user supplied a commit, use that exact ID. Read all files at the
same revision even if a branch moves. Keep the source outside the live
skills, memory and ledger paths in a fresh private directory.

| Available source | How to get it |
|---|---|
| Git access | Clone the confirmed HTTPS repository into a new directory and check out the selected commit in detached mode. Confirm `git rev-parse HEAD` equals the chosen ID and the working tree is clean. |
| Private repository with no shell credentials | Use an existing GitHub connection with read access to that repository. Follow the file checks below. Never request tokens in chat or put them in a URL. |
| Supplied archive | Check the SHA-256 for that exact archive if the publisher supplied one. Extract only regular project files and directories into an empty private folder. Report any missing provenance. |

If access fails, request an authorized copy or leave retrieval pending.
Do not change repository visibility, broaden access or silently use a
different revision.

### Rebuilding a checkout with a connector

1. List the complete file tree at the selected commit. Include dotfiles
   such as `.gitignore`. Finish pagination and resolve any truncation.
   Reject absolute paths, parent traversal, duplicate paths, links and
   submodules in this project. Never import a `.git` directory.
2. Fetch each file at the same commit. Some connectors return a short
   success receipt alongside the file body. One Muse session exposed the
   body as `resource.text` and the receipt as `content[0].text`. Use the
   connector's documented body field and encoding. Preserve bytes, line
   endings and file modes.
3. Compare all paths, modes and Git blob IDs with the pinned tree, or
   compare the reconstructed Git tree ID with the commit's root tree ID.
   A file count alone can miss a placeholder saved as source. Stop on
   any mismatch, missing body or unverifiable reconstruction.

A Git commit ID, its root tree ID and an archive checksum identify
different objects. Compare like with like. For all routes inspect
`README.md`, `install.py`, `installer_fs.py`, the imported modules and
[security notes](docs/SECURITY.md) before execution. Keep the reviewed
copy for subsequent operations. If it changes, verify it and preview again.

### When execution needs approval

The preview runs Python from the reviewed source. An execution approval may be required
even after read access succeeds. If the host requests approval, pause and
describe the verified revision, the exact operation, its target and the
expected effects. For example, “May I run one local preview of all features?
It reads the local bridge configuration and MEMORY file to plan changes.
It leaves settings untouched and will not sign in or contact a model.”

Proceed only through the host's normal approval flow. A refusal or an
unresolved block ends the attempt. Never retry through a different shell,
agent or execution route to get around it. Report the preview as pending
or blocked. Keep existing installations intact.

### Confirm the Muse workspace

If you cannot access the files, run local commands or identify the actual
Muse workspace, say which capability is missing. Label any temporary
HOME test as a simulation. It cannot prove skill discovery in Muse.

Identify the active user's **custom skill search directory** and **injected
MEMORY.md** separately, using Muse's own settings, local file metadata and
skill search. Confirm these are the paths used by new sessions. Ask for
clarification only if Muse cannot determine them. Do not scan unrelated
homes or display existing notes. System skills stay read-only.

The observed Muse layout has `~/workspace/custom-skills/<skill-name>/SKILL.md`
and `~/MEMORY.md`. Check those candidates on the actual host first. The
skill file is plain Markdown with a descriptive first heading. Muse supports
hyphenated skill names. Look for earlier underscore spellings too. Do not
assume the workspace contains a second MEMORY file or a `skills/` directory.

If either path is uncertain, or older manual skills, rules or a different
managed layout are present, **stop and report the conflict**. Ask the owner
to reconcile the existing setup before enabling another delegation path.
Do not move files, create symlinks, copy rules to both locations or force
ownership. A mistaken earlier managed installation can be previewed for
removal using its original locations. Preserve the original ledger and config.

Use a private local POSIX filesystem, Python 3.9 or newer and SQLite 3.30
or newer. No pip packages are needed.

For a first installation, describe the plan in ordinary language. The
user gets chat advice, quota checks, scheduled advice and instructions for
sharing selected facts. Explain that advice can send selected information
through Codex. Confirm costs and access separately. Keep the original settings
for upgrades. See [advanced configuration](docs/INSTALL-PRESETS.md) only if
the user requests a different scope.

## 2. Preview locally

Run from the reviewed source root. Let `S` and `M` be the confirmed
absolute custom skills directory and injected file. With the verified Muse
layout, `S="$HOME/workspace/custom-skills"` and `M="$HOME/MEMORY.md"`.
These are examples, never an instruction to create a guessed layout.
Repeat this pair for **every** installer operation. The metadata root
defaults to the parent of `S`. If using a separate `--target` for that
root, repeat it too. Only use `--target W` alone for a confirmed legacy
layout with `W/skills/` and `W/MEMORY.md`.

### Choose the budget timezone

Check for a saved configuration first. Removing the skills can leave
the budget timezone and ledger in place.

| Situation | What to pass |
|---|---|
| First installation, no saved config | Set `ZONE` to the user's stated IANA budget timezone or confirmed session zone. Ask once if unclear. Pass `--timezone` in both preview and apply. The VM clock may differ. |
| Reinstall after uninstall, config retained | Check the previous scope and reuse the original config and ledger. Omit `--timezone` to preserve the saved zone even if the session zone changed. |
| Routine managed upgrade | Use `--upgrade --dry-run` as in step 8. Preserve the existing preset and timezone by omitting those overrides. |
| Conflicting `BRIDGE_TIMEZONE` | Stop and explain the conflict. Do not silently move the budget boundary. |

Only change a saved zone at the user's request. Check the resulting
`configuration.timezone` before applying. The examples below assume a
first installation with no saved config.

### Preview a new installation with all features

Pass individual arguments through the command tool. With a shell, quote
every path as shown. Never interpolate task text, model answers, login
codes or untrusted command output into commands.

```sh
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --preset full --timezone "${ZONE:?}" --dry-run --json
```

Use the returned JSON, including the exit code. Omit `--json` for human
output. The tools are non-interactive. Dry-run reads local files and checks
permissions. The installer does not create directories, take locks, start
child processes, initialize SQLite or modify MEMORY. Never substitute
the quota-manager doctor for a preview. It can create state.

- Compare `environment.skills`, `environment.memory`, `target` and all
  planned changes with the confirmed locations. Stop on any mismatch.
  Check Python, SQLite, OS, Node/npm paths, presence flags, existing
  version, conflicts and the config and state location. Compare these with
  the current interactive and cron settings.
  Existing manual installations require the [migration steps](docs/INSTALL-PRESETS.md).
- Review `cli.path` and `cli.required_version`. A detected executable is
  **unverified** until an active check passes. Verify the origin and
  ownership of any executable before allowing it to run, including Node/npm
  found on PATH. Remove untrusted PATH entries from the invocation.
- For an existing user, locate the original private config and ledger. Never
  start a fresh state directory to resolve an error, credit pause or exhausted
  budget. Avoid multiple active installs for one account. Stop if the intended
  state or version is unclear.
- Show a short change summary, including the single managed MEMORY block,
  private config, module files and private rollback backup. Do not show
  existing notes or the contents of a backup.

Use the same options for preview and apply. `--config FILE` selects the
private bridge JSON file to create or migrate. `--timezone Europe/Paris`,
`--language fr` and `--model MODEL` override detected or existing settings.
The model option sets all three levels. Check subscription availability
independently. The bundled model name is an example. Preserve the existing
tier choices if no change was requested. When config ownership is unclear,
select the verified bridge file explicitly. A generic quota or version field
does not establish ownership. Align conflicting `BRIDGE_TIMEZONE`,
`BRIDGE_STATE_DIR`, `BRIDGE_CONFIG` and `BRIDGE_CODEX_CLI` settings across
workers before proceeding. See [configuration](docs/CONFIGURATION.md).

For a successful preview, check that `exit_code` is 0 and `status` is
`preview`. Confirm the effective `configuration.timezone`. Give the user
the source revision, proposed
modules, change count, budget timezone, CLI status and any blockers.
Do not claim that login, quota, live inference or task changes were tested.
If the request was preview only, stop here after reporting the plan.

## 3. Check the CLI and obtain authorization

Get authorization for the specific local changes and for running trusted
local version/help checks, together if practical. Prior authorization for
the same actions is sufficient. Do not bundle download, authentication,
paid Credits, scheduled task edits or Space access into local installation
consent. If an authorization is declined, skip that step and report the limit.

```sh
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --doctor --json
```

Repeat the config and CLI path options when applicable. The installer
`--doctor` does not accept `--timezone`, `--language`, `--model` or preset
selection. Check the proposed timezone in the preview and the saved
timezone in the post-install doctor report. Before installation,
doctor evaluates the CLI with its built-in defaults or existing selection.
Use the explicit Full preview to see the actual file plan. Doctor and apply probe local Node/npm
versions if present, then the exact Codex version and help for
`exec` and `app-server` in a temporary home. No account or inference
command is part of these probes. Check for JSON events, ephemeral calls,
working outside Git, read-only sandbox, model and config options. A working
standalone CLI can be reused without installing Node/npm. A version string
alone is insufficient.

### If Codex is absent, broken or a different version

1. Prefer an existing trusted matching installation. Supply its absolute path
   using `--cli FILE`. Check an alternative exact version with
   `--cli-version X.Y.Z` only after reviewing compatibility. Do not bypass
   failed features or replace an existing installation.
2. Otherwise present `cli.npm_argv` and `cli.proposed_cli` as a **proposal**.
   The installer never runs npm install. The default pin is
   `@openai/codex@0.180.0`. The proposed prefix is a new, isolated,
   versioned directory below the user's private local directory. No global
   install, administrator privileges, shell profile edits or PATH changes.
3. Offline, stop here until a trusted CLI is supplied. For a separately
   authorized online installation, verify Node/npm availability, package
   provenance and the exact release first. Review the argument array, confirm
   that the prefix is still absent, reserve it as a new private directory
   without following links and use the reviewed npm executable with that
   array. Never reuse a partial installation. If any prerequisite is missing,
   report it. Do not execute an arbitrary command from output.
4. Re-run doctor and the preset preview with `--cli` pointing to the new
   executable. Compare the changes with the authorized plan before applying.

### Guide the user through official device authorization

A terminal-only login leaves some Muse users unable to finish setup. Use
this design when a later online session is authorized and Muse supports the
private interaction below. The installer itself never logs in. In offline
mode skip this step and report authentication as unverified.

1. Explain that the user will approve linking the official CLI to their
   ChatGPT account on the host running Muse. A separate authorized quota
   check can confirm an existing session. Do not replace a working login
   or infer account access from local CLI help. Obtain permission before
   starting a new sign-in.
2. Confirm device authorization is supported by the verified official
   CLI. Muse needs a private, short-lived process with output excluded
   from transcripts, model context, logs and MEMORY, plus a secure
   user-only display. If unavailable, leave login pending and point to a
   supported private sign-in surface. Do not ask the user to paste secrets
   or run a terminal command as the routine next step.
3. Muse starts the verified executable with separate arguments `login` and
   `--device-auth` under the same user and CLI account context as the workers.
   Use the real private CLI session for this authorized step only. Never
   pass API keys or use the temporary probe home. The trusted interface
   should relay only the CLI's official HTTPS verification address and
   short-lived user code directly to that user. Keep raw process output
   and internal device credentials out of chat. Reject unexpected domains,
   redirects or requests for credentials in Muse.
4. Tell the user in their language to open that official site in their
   browser, sign in there, enter the displayed code if requested, check
   the account and device, and approve only the request they just started.
   They can cancel. They never send a code, password, cookie, token or
   screenshot back to Muse.
5. Let the CLI complete its own polling and credential storage. Muse observes
   completion status only. On timeout, cancellation or failure, stop the
   process, dismiss the code and report login pending. Never retry silently.
   Do not open, copy or modify the CLI's credential files. Even after a
   successful exit, verify account quota separately with permission.

## 4. Apply and verify local files

Pause workers, avoid concurrent edits and keep a private backup. Use the
reviewed source and the exact selection and overrides from the approved
preview. If the plan has changed, preview again. The following example
is for a **new** Full installation with an approved timezone.

```sh
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --preset full --timezone "${ZONE:?}" --apply --json
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --doctor --json
```

The installer locks the bound locations, recalculates changes and verifies
the CLI before writing the payload. It checks managed file hashes and
preserves user text around one marked MEMORY block. An identical re-run
reports `unchanged`. Confirm the installed version, modules, CLI status
and a doctor result of `local_checks_passed`. Compare the saved
`configuration.timezone` with the approved preview before enabling
jobs. A preview, a successful probe with `changes_needed`, or a zero exit
code alone does not confirm installation. Check skill search or a subsequent Muse session for each
selected skill and confirm the managed rules are injected once. No explicit
reload command has been verified. Leave discovery pending if you cannot
observe it. Local reference files are under `.muse-chatgpt-bridge/reference/`
in the metadata root. Workers can run without the source checkout. Use the
reviewed release for installer commands.

For custom selection replace `--preset full` in both the preview and
apply commands with one option below. Preserve existing settings when
adding or removing modules. Never pass the selection to `--doctor`.

| Option | Result |
|---|---|
| `--modules quota-manager` | Only quota policy and recovery commands |
| `--modules scheduled-advisor` | Also resolves advisor and quota dependencies |
| `--modules shared-memory` | Adds advisor and quota with manual Space sync |
| `--add scheduled-advisor` | Extends the current selection |
| `--remove shared-memory` | Removes the experimental module and its rules |

Module lists are comma-separated. Remove dependents together with a required
module. Removing the final module requires `--uninstall`. Stop or update
affected Muse jobs with consent first. Removing a module leaves its private
configuration and data intact.

## 5. Onboard background tasks in Muse

Only use this step with scheduled-advisor. Python has no Muse cron access.
With permission, use Muse's own task list and tools. If they are unavailable,
mark onboarding pending. Never infer that copying templates changed a job.

1. Inspect the minimum task metadata. Keep a local mapping to opaque labels.
   For optional structured suggestions, pass `--cron-inventory FILE` to the
   preview with a private JSON list such as the following. Do not include
   prompts, names, schedules, private events or notifications.

   ```json
   [
     {"id":"check","mechanical":true},
     {"id":"watch"},
     {"id":"report","important":true,"complex":true}
   ]
   ```

2. Show a short per-task list and a reason. Mechanical checks or reminders
   are B0, with no delegation. New and ordinary monitoring tasks default
   to B1, eligible only on a genuinely new event requiring judgment.
   Important complex work can be B2 with a named pool, specific event
   types and limits. Respect stricter existing settings. Keep L3 allowlists
   empty by default. Independent maintenance jobs stay independent.
3. **Wait for confirmation of the selected task edits and budgets.** Keep a
   private copy of each affected task. Register approved policies under
   `scheduled.jobs` in the private config and validate with doctor. B0 must
   never invoke the advisor. For B1/B2, use the corresponding delegation
   and quota templates from `.muse-chatgpt-bridge/cron-snippets/`. Replace
   B2 placeholders with approved pool and level values. Update only the
   marked snippet, reject damaged markers and keep the task's original
   logic, timing, destinations, notifications and failure handling.
4. Read tasks back through Muse. Compare every field outside the managed
   text. Restore from the private copy on mismatch. Never silently enable
   additional jobs. For new tasks, apply the same classification and
   confirmation process. Default caps are 15 per month and 2 ordinary calls
   per day with separate pool limits. Existing caps win.
5. For approved deferrable work use the deferred-recovery snippet. Keep job
   and event IDs stable. On a Credits pause leave the queue alone. Only
   re-fetch evidence for ready events and recheck quota and budgets through
   the scheduler. Never save questions in task arguments or retry uncertain
   executions. Verify a fictional no-event case stays silent before enabling
   a schedule. Do not trigger a live run just to prove onboarding.

## 6. Full and experimental shared memory

A local module is only a set of instructions and blank templates. Leave
`shared_memory.enabled`, sensitive recording and automated approval off for
new users. Preserve an existing user's settings without treating a stored
value as permission. Keep native memory active. Do not create a sync job or
perform unattended writes during installation.

With separate explicit setup and access approval, follow the installed
[skill](modules/shared-memory/SKILL.md) and
[acceptance checklist](modules/shared-memory/space-templates/08-integration-checklist.md).
The user controls the Space. Start with the index and protocol, selected
non-sensitive topic pages and a fictional test page. Keep IDs, cache,
baseline and pending records local and private. Do not invent missing
protocol fields. Stop if required tools or guarded edits are unavailable.
A local config check only validates ID strings. Verify actual target identity,
read permission, supervised write permission, read-back, no-op repeat,
cross-session visibility and rejection of stale edits separately. Require
fresh quota approval for each sync. Keep sync disabled or supervised while
any gate is unverified. Never enable unattended writes without all acceptance
checks and separate explicit consent.

### Help the user build the Space without technical setup work

1. Explain why a private Space is needed and obtain consent before accessing
   it. Confirm that this account exposes Space and the required tools.
   If unavailable, keep this feature pending. Do not offer public links as a workaround.
2. Ask the user to create a private Space. Supply the contents for **one page
   at a time** from the selected templates, in the user's language. Start with
   the index and protocol, then ordinary topic pages, a sync test and a checklist.
   Leave out the sensitive page unless the user opts in. Do not populate real
   personal data from older conversations during setup.
3. Help link the pages from the index. Identify each approved page privately
   using authorized tools when available. Handle IDs and configuration yourself.
   Ask the user to confirm page titles and ownership without posting private links
   or secrets publicly. Configure the local cache, pending changes and last-sync
   record only with approval. The installer copies templates, not a running sync service.
4. With read access, ask the user to put an invented marker on the test page
   in ChatGPT. Read it back without being told the answer. With separate write
   consent, change only that test entry and have the user ask ChatGPT to read it
   in a fresh conversation. Keep the invented values out of native memory.
5. Work through the full acceptance checklist, including repeat and conflict
   tests and an approved non-sensitive correction. Only after all required
   checks pass, offer scheduled sync as a separate opt-in. Suggest four times
   daily in the confirmed local timezone. Verify the schedule and the first
   actual run independently. Until then keep unverified writes supervised.

## 7. Acceptance and truthful handoff

Record each stage as verified, pending, skipped or failed. Use the user's
language. Report only facts you checked and the smallest remaining action.
Six states are independent and none implies the next: (1) local files
installed, (2) real Muse skill discovery and one-time rule injection in a
fresh session, (3) account access verified, (4) a live inference test
succeeded, (5) existing scheduled tasks actually changed and read back,
(6) experimental Space sync works. Device authorization depends on a
private user-only display channel; without one, sign-in stays pending and
must be reported as such. Never report an unverified state as success.

| Stage | Evidence required |
|---|---|
| Local files and CLI | Matching manifest, clean installer doctor and verified CLI features |
| Muse integration | Actual skill discovery and the selected MEMORY rules loaded once |
| Ledger | With permission, run the installed quota-manager `doctor` shown below and inspect its module and Credits pause flags |
| Account and quota | Separately authorized live `status` result for the intended account with no test variables |
| Delegation | Optional, authorized small fictional L1 question through stdin, successful answer and post-call reconciliation |
| Background | Confirmed task diffs, read-back and safe classification checks |
| Shared memory | Report each Space acceptance result separately |

```sh
python3 -I -B "${S:?}/quota-manager/quota_manager.py" doctor
```

That runtime doctor can initialize private state. Never run it in preview.
Offline, keep account, inference and remote features unverified. For later
live testing explain possible subscription usage and Credits risk first.
Never pass `--allow-credits` for acceptance. On a denial, malformed quota,
uncertain result or active pause, stop delegation. Do not clear a pause on
the user's behalf. A foreground maximum-effort request requires an explicit
user request and both declaration flags. Automatic escalation stops at L2.

An example offline handoff is “All four modules and local CLI checks passed.
Muse discovery and login are still unverified. No scheduled tasks changed.
Space is disabled. No live request was sent.”

## 8. Upgrade, rollback and uninstall

Pause workers first. Preview each operation by adding `--dry-run`. After
authorization run the same command without that flag. These operations
commit by default. Repeat the original private config selection.

```sh
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --upgrade --json
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --rollback --json
python3 -I -B install.py --skills-dir "${S:?}" --memory-file "${M:?}" --uninstall --json
```

- Upgrade keeps the selected modules unless changed. Verify the config and
  state paths before migrating beta.2 through beta.6. Unknown versions require
  review. No automatic import of the older JSONL ledger is safe.
- If metadata is missing, stop workers and restore the original private
  metadata directory at the recorded location. Never initialize a replacement
  ledger to clear this error.
- Rollback restores an interrupted change first, otherwise the last committed
  change. It refuses to overwrite subsequent edits. The private journal
  contains prior file bytes including MEMORY and possibly config. Never
  upload it. A new config remains user-owned after a committed install.
  Rollback does not undo real calls, budgets, task edits or remote actions.
  Recheck the restored version using the corresponding source release.
- For uninstall, obtain permission to remove only bridge additions from
  Muse tasks. Save unrelated logic and recheck schedules. Uninstall removes
  managed files and the marked MEMORY block. It leaves the CLI, login,
  configuration, ledger, audit, cache, pending records, Space and private
  rollback backup. Verify the remaining user content without displaying it.

| Exit | Response |
|---|---|
| 0 | Inspect status, changes and per-feature evidence before reporting success. |
| 2 | Correct usage, config, environment or JSON input. Stop on unsupported versions. |
| 3 | Resolve conflicting ownership, edited files, unsafe links or markers. Never force overwrite. |
| 4 | Review the CLI diagnostic and isolated installation proposal. |
| 5 | Check ownership, private modes, free space and filesystem support. Avoid elevated installs. |
| 6 | Another installer is active. Wait and preview again. |
| 7 | Stop workers. Inspect the failed operation, preview rollback and recover with approval. |

If recovery detects further edits, preserve both versions privately and
request review. Never bypass an error by deleting the manifest, pending
journal, config or state. After any recovery, verify the files and the
original ledger location before resuming work.
