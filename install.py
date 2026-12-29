#!/usr/bin/env python3
"""Offline installer for a Muse workspace. No shell, login, download or cron access."""
import sys
sys.dont_write_bytecode = True

import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import quote

try:
    import sqlite3
    import zoneinfo
except ImportError:
    error = "Use Python 3.9+ with SQLite and zoneinfo support."
    if "--json" in sys.argv:
        print(json.dumps({"status": "error", "error": error, "exit_code": 2}))
    else:
        print(error, file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "modules")]
from bridge_common import (DEFAULTS, HOME, VERSION, BridgeError, Parser, _merge, identifier,
                           check_managed_overrides, require, strict_json, validate_config)
from installer_fs import (CONFIG, MANIFEST, MEMORY, META, Changes, Layout, check, digest, encoded,
                          locked, read, safe, writable)

# Only pre-beta.5 manifests lack explicit layout bindings and private references.
# New releases must keep the format of the manifest that wrote the files.
LEGACY_MANIFEST_VERSIONS = ("0.1.0-beta.2", "0.1.0-beta.3", "0.1.0-beta.4")
SUPPORTED = LEGACY_MANIFEST_VERSIONS + ("0.1.0-beta.5", "0.1.0-beta.6", "0.1.0-beta.7", VERSION)
QUOTA, ADVISOR, SCHEDULED, SHARED = "quota-manager", "codex-advisor", "scheduled-advisor", "shared-memory"
LITE = {QUOTA, ADVISOR}
STANDARD = LITE | {SCHEDULED}
PRESETS = {"lite": LITE, "standard": STANDARD, "full": STANDARD | {SHARED}}
TEMPLATES = ROOT / "templates"


def arguments():
    p = Parser(description=__doc__)
    p.add_argument("--target", help="workspace for private metadata, legacy default skills/ and MEMORY.md")
    p.add_argument("--skills-dir", help="confirmed Muse custom skills directory, pair with --memory-file")
    p.add_argument("--memory-file", help="confirmed injected MEMORY.md, pair with --skills-dir")
    p.add_argument("--json", action="store_true", help="emit one JSON object on stdout")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="commit the plan")
    mode.add_argument("--dry-run", action="store_true", help="preview without writes or subprocesses")
    action = p.add_mutually_exclusive_group()
    for name in ("upgrade", "uninstall", "rollback", "doctor"):
        action.add_argument("--" + name, action="store_const", dest="operation", const=name)
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--preset", choices=PRESETS)
    choice.add_argument("--modules", help="comma-separated module names, dependencies added automatically")
    for name in ("add", "remove"):
        p.add_argument("--" + name, action="append", help="comma-separated module names")
    p.add_argument("--config", help="private JSON configuration file to create or migrate")
    p.add_argument("--cli", "--codex-cli", help="path to a trusted Codex executable")
    p.add_argument("--cli-version", help="exact version to require")
    for name in ("timezone", "language", "model"):
        p.add_argument("--" + name)
    p.add_argument("--cron-inventory", help="JSON list of opaque job IDs and classification hints")
    a = p.parse_args()
    require(all(value is None or value.strip() for value in
                (a.target, a.skills_dir, a.memory_file, a.cli, a.config, a.cron_inventory)), "empty path")
    require(bool(a.skills_dir) == bool(a.memory_file), "pass --skills-dir and --memory-file together")
    require(a.target or a.skills_dir, "provide --skills-dir and --memory-file, or a confirmed legacy --target")
    require(a.operation or a.apply or a.dry_run, "choose --dry-run, --apply or an operation")
    require(not (a.operation == "doctor" and a.apply), "doctor cannot apply changes")
    require(not ((a.add or a.remove) and (a.preset or a.modules is not None)),
            "use either a selection or --add/--remove")
    if a.operation in ("uninstall", "rollback"):
        require(not (a.cli or a.cli_version or a.cron_inventory), "CLI and task options do not apply here")
    if a.operation in ("uninstall", "rollback", "doctor"):
        require(not (a.add or a.remove or a.preset or a.modules is not None or a.language or
                     a.timezone or a.model), "module and preference changes require install or upgrade")
    a.operation = a.operation or "install"
    return a


def selection(a, old):
    def names(values):
        result = {item.strip() for value in values for item in value.split(",")}
        require(result <= PRESETS["full"], "unknown module, see docs/INSTALL-PRESETS.md")
        return result

    check(not a.remove or old, "No managed installation to remove modules from")
    if a.modules is not None:
        selected = names([a.modules])
    elif a.preset:
        selected = PRESETS[a.preset].copy()
    else:
        selected = set(old["modules"]) if old else (set() if a.add else PRESETS["full"].copy())
    removed = names(a.remove or [])
    added = names(a.add or [])
    require(not added & removed, "cannot add and remove the same module")
    selected = (selected | added) - removed
    require(selected, "use --uninstall to remove all modules")
    if selected & {SCHEDULED, SHARED}:
        selected.update(LITE)
    if ADVISOR in selected:
        selected.add(QUOTA)
    require(not selected & removed, "cannot remove a required dependency")
    preset = next((name for name, group in PRESETS.items() if group == selected), "custom")
    return preset, selected


REFERENCE = META + "/reference"
PUBLIC_FILES = ("INSTALL_FOR_MUSE.md", "docs/CONFIGURATION.md", "docs/SECURITY.md",
                "docs/INSTALL-PRESETS.md", "templates/config.example.json",
                "templates/memory-rules/lite.md", "templates/memory-rules/standard.md",
                "templates/memory-rules/full.md")


def payload(modules, legacy=False, previous=False):
    files = {}
    if not modules:
        return files
    if not legacy:
        for name in PUBLIC_FILES:
            files[REFERENCE + "/" + name] = ROOT / name
    for name in ("bridge_common.py", "bridge_state.py"):
        files["skills/" + name] = ROOT / "modules" / name
    for module in sorted(modules):
        names = ["SKILL.md"]
        if module == SHARED:
            if not previous:
                names += ["memory.py", "GUIDE.md", "CHATGPT.md",
                          "space-templates/09-life.md", "space-templates/10-travel.md"]
            names += ["space-templates/" + page + ".md" for page in (
                "01-memory-index", "02-memory-protocol", "03-personal-profile",
                "04-communication-preferences", "05-projects-and-decisions",
                "06-optional-sensitive-topics", "07-sync-test", "08-integration-checklist")]
        else:
            names.append({ADVISOR: "ask_codex.py", QUOTA: "quota_manager.py",
                          SCHEDULED: "scheduled_advisor.py"}[module])
        if module == SCHEDULED:
            names.append("README.md")
        for name in names:
            files[f"skills/{module}/{name}"] = ROOT / "modules" / module / name
    snippets = ["quota-guard", "delegation-b1", "delegation-b2", "deferred-recovery"] if SCHEDULED in modules else []
    if SHARED in modules and SCHEDULED in modules:
        snippets.append("memory-sync")
    for snippet in snippets:
        name = "cron-snippets/" + snippet + ".md"
        files[META + "/" + name] = TEMPLATES / name
    return files


def installed_bytes(tx, name, source, selected):
    data = read(source)
    check(data, f"Missing source payload for {name}")
    if name == "skills/bridge_common.py":
        marker = b"MANAGED_META = None"
        check(data.count(marker) == 1, "Cannot bind the managed configuration loader")
        return data.replace(marker, b"MANAGED_META = " + ascii(str(tx.meta)).encode())
    if source.suffix != ".md":
        return data
    parent = tx.path(name).parent
    text = data.decode()
    if name == REFERENCE + "/INSTALL_FOR_MUSE.md":
        # Optional setup links must refer to the installed module, if selected.
        def local_link(match):
            if SHARED not in selected:
                return match[1] + " (requires shared-memory)"
            path = tx.layout.skills / match[2]
            return f"[{match[1]}]({quote(os.path.relpath(path, parent))})"

        text = re.sub(r"\[([^\]]+)\]\(modules/(shared-memory/[^)]+)\)", local_link, text)
    elif "/space-templates/" in name:
        # These pages may be shared. Never insert host-specific paths into their content.
        text = text.replace("docs/SECURITY.md", "the local bridge security guide")
    elif not name.startswith(REFERENCE + "/"):
        relative = os.path.relpath(tx.target / REFERENCE, parent)
        # Keep plain code spans readable and escape link destinations for Markdown.
        text = re.sub(r"\]\(\.\./\.\./(docs|templates)/", lambda m: f"]({quote(relative)}/{m[1]}/", text)
        text = re.sub(r"(?<![/\w-])(docs/[\w-]+\.md|templates/config\.example\.json)",
                      lambda m: f"{relative}/{m[1]}", text)
    return text.encode()


def rules(preset, modules):
    def template(name):
        return (TEMPLATES / "memory-rules" / (name + ".md")).read_text(encoding="utf8")

    if preset in PRESETS:
        return template(preset)
    if SHARED in modules:
        foreground = template("lite").splitlines()[1:-1]
        section = template("full").split("### Shared memory", 1)[1].splitlines()[:-1]
        text = "\n".join(foreground).replace(", Lite)", ", custom)")
        text = text.replace("Modules: codex-advisor + quota-manager.",
                            "Modules: codex-advisor + quota-manager + shared-memory (manual sync only).")
        body = text + "\n\n### Shared memory" + "\n".join(section)
    else:
        body = ("## ChatGPT quota\nUse quota-manager for quota status only. "
                "Do not delegate or spend Credits.")
    return f"<!-- muse-chatgpt-bridge:begin preset=custom -->\n{body}\n<!-- muse-chatgpt-bridge:end preset=custom -->\n"


def memory_plan(tx, old, preset, modules):
    original = read(tx.path(MEMORY))
    data = original or b""
    nl = b"\r\n" if b"\r\n" in data else b"\n"
    tag = b"muse-chatgpt-bridge:"
    error = "Conflicting or damaged managed block in MEMORY.md. Review markers and restore from backup."
    markers = re.findall(rb"<!--\s*muse-chatgpt-bridge\b", data, re.I)
    if old:
        label = old["preset"].encode()
        begin = b"<!-- " + tag + b"begin preset=" + label + b" -->"
        end = b"<!-- " + tag + b"end preset=" + label + b" -->"
        start = data.find(begin)
        stop = data.find(end) + len(end)
        check(len(markers) == 2 and data.count(tag) == 2 and start >= 0 and stop > start and
              (start == 0 or data[start-1:start] == b"\n"), error)
        nl = b"\r\n" if data[stop:].startswith(b"\r\n") else b"\n"
        stop += len(nl)
        check(digest(data[start:stop]) == old["block"], error)
        prefix, suffix = data[:start], data[stop:]
        separator = old["separator"].encode()
        created = old["memory_created"]
        check(separator in (b"", b"\n", b"\r\n") and type(created) is bool, error)
    else:
        check(tag not in data and not markers, error)
        if not modules:
            return {}
        separator = nl if data and not data.endswith(b"\n") else b""
        prefix, suffix = data + separator, b""
        created = original is None
    if not modules:
        if separator and not suffix and prefix.endswith(separator) and digest(prefix) == old["prefix"]:
            prefix = prefix[:-len(separator)]
        result = prefix + suffix
        tx.add(MEMORY, original, None if created and not result else result)
        return {}
    check(not re.search(rb"\b(?:muse-chatgpt-bridge|codex[-_]advisor|quota[-_]manager|scheduled[-_]advisor|ask_codex\.py)\b",
                        prefix + suffix, re.I),
          "Possible manual delegation rules in MEMORY.md. Ask the owner to reconcile them before installing.")
    block = rules(preset, modules).encode().replace(b"\n", nl)
    tx.add(MEMORY, original, prefix + block + suffix)
    return {"block": digest(block), "separator": separator.decode(), "memory_created": created,
            "prefix": old["prefix"] if old else digest(prefix)}


def locale_defaults():
    locale = next((os.environ[k] for k in ("LC_ALL", "LC_MESSAGES", "LANG") if os.environ.get(k)), "")
    language = re.split("[_.@-]", locale)[0].lower()
    if not re.fullmatch("[a-z]{2,3}", language):
        language = "en"
    local = str(Path("/etc/localtime").resolve()).partition("/zoneinfo/")[2]
    zone = os.environ.get("BRIDGE_TIMEZONE") or os.environ.get("TZ") or local or "UTC"
    return language, zone


def absolute(value):
    return Path(os.path.abspath(Path(value).expanduser()))


def configuration(a, tx, old, report):
    before = read(tx.config)
    check(a.operation != "upgrade" or old or before is not None, "No installation or config to upgrade. Use --apply.")
    check(not old or before is not None, "Installed configuration is missing. Restore it before upgrading.")
    raw = strict_json(before) if before is not None else copy.deepcopy(DEFAULTS)
    require(isinstance(raw, dict), "expected a JSON object in the configuration file")
    if before is not None and not (old or a.config or os.environ.get("BRIDGE_CONFIG")):
        # Version and quota keys also occur in other applications' local settings.
        signatures = {"scheduled": {"monthly_total_cap", "daily_cap_excluding_priority", "xhigh_allowlist"},
                      "codex": {"cli_path", "cli_version"}, "shared_memory": {"approve_for_me_consent"}}
        check(any(isinstance(raw.get(k), dict) and raw[k].keys() & names for k, names in signatures.items()),
              "Config ownership unclear. Confirm the bridge's private file with --config before proceeding.")
    previous = copy.deepcopy(raw)
    version = raw.get("version", VERSION)
    require(version in SUPPORTED, "unknown config version, migration stopped")
    raw["version"] = VERSION
    language, zone = locale_defaults()
    home = Path(os.environ.get("BRIDGE_HOME", HOME)).expanduser()
    default_state = old["state_dir"] if old else os.environ.get("BRIDGE_STATE_DIR", str(home))
    if before is None:
        raw.update(language=language, timezone=zone, state_dir=default_state)
    raw.setdefault("state_dir", default_state)
    for key in ("language", "timezone"):
        if getattr(a, key) is not None:
            raw[key] = getattr(a, key)
    cfg = copy.deepcopy(DEFAULTS)
    _merge(cfg, raw)
    require(cfg["language"].strip(), "language must not be blank")
    if a.model is not None:
        for level, spec in cfg["models"].items():
            raw.setdefault("models", {}).setdefault(level, {})["model"] = spec["model"] = a.model
    cli = cfg["codex"]
    env_cli = os.environ.get("BRIDGE_CODEX_CLI")
    if a.cli and env_cli:
        check(absolute(a.cli) == absolute(env_cli), "Unset conflicting BRIDGE_CODEX_CLI before changing --cli")
    path = a.cli or env_cli
    if not a.cli and before is not None and path and "cli_path" in raw.get("codex", {}):
        check(absolute(path) == absolute(cli["cli_path"]),
              "BRIDGE_CODEX_CLI conflicts with config. Review and explicitly select --cli.")
    if path:
        cli["cli_path"] = str(absolute(path))
    elif before is None or "cli_path" not in raw.get("codex", {}):
        default = Path(cli["cli_path"]).expanduser()
        cli["cli_path"] = str(default if default.exists() else absolute(shutil.which("codex") or default))
    if a.cli_version is not None:
        cli["cli_version"] = a.cli_version
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9.-]+)?", cli["cli_version"]),
            "require an exact Codex CLI version")
    raw.setdefault("codex", {}).update(cli_path=cli["cli_path"], cli_version=cli["cli_version"])
    check_managed_overrides(cfg, os.environ, code=3)
    validate_config(cfg, os.environ)
    state = cfg["state_dir"]
    if old:
        check(state.resolve() == Path(old["state_dir"]).resolve(), "Refusing to switch the installed ledger")
    for directory in (state, Path(cli["workdir"])):
        safe(directory)
        if directory.exists():
            st = directory.stat()
            check(directory.is_dir() and not st.st_mode & 0o077 and st.st_uid == os.getuid(),
                  f"Require an owner-only directory at {directory}", 5)
        writable(directory / ".check")
    audit, ledger = state / "calls.jsonl", state / "bridge.sqlite3"
    for file in (audit, ledger):
        if safe(file).exists():
            st = file.stat()
            check(file.is_file() and st.st_uid == os.getuid() and not st.st_mode & 0o077,
                  "Unsafe accounting file permissions", 5)
    check(not audit.exists() or ledger.exists(), "Missing ledger beside existing audit. Reconcile before install.")
    for name in ("scheduled-events.jsonl", "deferred-queue.jsonl"):
        check(not (state / name).exists(), "Legacy accounting needs manual reconciliation before install")
    after = before if before is not None and previous == raw else encoded(raw)
    tx.add(CONFIG, before, after, 0o600)
    report["configuration"] = {"path": str(tx.config), "from_version": version if before else None,
                               "state_dir": str(state), "timezone": cfg["timezone"], "language": cfg["language"],
                               "models": {k: v["model"] for k, v in cfg["models"].items()},
                               "shared_memory_enabled": cfg["shared_memory"]["enabled"]}
    return cfg


def probe(path, args, temp):
    env = {"HOME": temp, "CODEX_HOME": temp, "TMPDIR": temp, "PATH": os.environ.get("PATH", ""),
           "npm_config_offline": "true", "npm_config_update_notifier": "false", "NO_COLOR": "1"}
    try:
        proc = subprocess.run([path, *args], cwd=temp, env=env, timeout=8,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if proc.returncode == 0:
            return proc.stdout.decode("utf8", "replace").strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def inspect_cli(a, cfg, report):
    cli = cfg["codex"]
    path, version = cli["cli_path"], cli["cli_version"]
    present = Path(path).is_file() and os.access(path, os.X_OK)
    info = report["cli"] = {"path": path, "required_version": version,
                            "status": "unverified" if present else "missing"}
    env = report["environment"]
    if not a.dry_run:
        with tempfile.TemporaryDirectory(prefix="bridge-probe-") as temp:
            for tool in ("node", "npm"):
                if env[tool]:
                    output = probe(env[tool], ["--version"], temp)
                    env[tool + "_version"] = output if re.fullmatch(r"v?[\d.]+", output) else "unverified"
            if present:
                output = probe(path, ["--version"], temp)
                match = re.fullmatch(r"(?:codex(?:-cli)?\s+)?([\w.-]+)", output)
                info["version"] = match[1] if match else None
                info["status"] = "broken" if not match else "version_mismatch"
                if match and match[1] == version:
                    help_text = probe(path, ["exec", "--help"], temp)
                    flags = set(re.findall(r"(?<![\w-])--?[\w-]+", help_text))
                    required = [("--json",), ("--ephemeral",), ("--skip-git-repo-check",),
                                ("-s", "--sandbox"), ("-m", "--model"), ("-c", "--config")]
                    missing = [group[-1] for group in required if not flags.intersection(group)]
                    if "read-only" not in help_text:
                        missing.append("read-only")
                    if "app-server" not in probe(path, ["app-server", "--help"], temp):
                        missing.append("app-server")
                    info["missing_features"] = missing
                    info["status"] = "broken" if missing else "verified"
    if info["status"] == "verified":
        info["user_login_argv"] = [path, "login", "--device-auth"]
        return
    if info["status"] != "unverified":
        root = Path.home() / ".local" / "muse-chatgpt-bridge"
        dest = root / ("codex-" + version)
        for i in range(1, 1001):
            if not os.path.lexists(dest):
                break
            dest = root / f"codex-{version}-{i}"
        check(not os.path.lexists(dest), "Cannot find an unused CLI directory")
        info.update(npm_argv=[env["npm"] or "npm", "install", "--prefix", str(dest),
                              "--no-audit", "--no-fund", "--save-exact", "@openai/codex@" + version],
                    proposed_cli=str(dest / "node_modules/.bin/codex"))
        check(a.dry_run, "Codex CLI missing, broken or wrong version. Review the isolated npm plan or supply --cli.", 4)


def onboarding(a, modules):
    if SCHEDULED not in modules:
        require(not a.cron_inventory, "cron onboarding requires scheduled-advisor")
        return None
    hints = []
    if a.cron_inventory:
        data = read(absolute(a.cron_inventory))
        require(data is not None, "Missing cron inventory file")
        hints = strict_json(data)
    require(isinstance(hints, list), "cron inventory must be a JSON list")
    suggestions = []
    seen = set()
    for item in hints:
        require(isinstance(item, dict) and set(item) <= {"id", "mechanical", "important", "complex"}
                and all(type(v) is bool for k, v in item.items() if k != "id"), "invalid cron hints")
        job = identifier(item.get("id"))
        require(job not in seen, "duplicate cron job ID")
        seen.add(job)
        cls = "B0" if item.get("mechanical") else "B2" if item.get("important") and item.get("complex") else "B1"
        suggestions.append({"id": job, "suggested": cls})
    return {"status": "not_applied", "requires_confirmation": True, "existing": suggestions,
            "new_tasks": {"mechanical": "B0", "default": "B1", "important_and_complex": "B2"},
            "preserve": ["logic", "frequency", "notifications"],
            "templates": META + "/cron-snippets", "B0": [], "B1": ["quota-guard", "delegation-b1"],
            "B2": ["quota-guard", "delegation-b2"], "deferrable": "deferred-recovery"}


def manifest(tx):
    data = read(tx.target / MANIFEST)
    if data is None:
        return {}, data
    old = strict_json(data)
    error = "Unrecognized or damaged installation manifest"
    check(isinstance(old, dict), error)
    legacy = old.get("version") in LEGACY_MANIFEST_VERSIONS
    tx.layout.verify(old, legacy)
    check(old.get("project") == "muse-chatgpt-bridge"
          and old.get("version") in SUPPORTED and old.get("preset") in (*PRESETS, "custom")
          and isinstance(old.get("modules"), list) and old["modules"]
          and set(old["modules"]) <= PRESETS["full"] and isinstance(old.get("files"), dict)
          and set(old["files"]) == set(payload(old["modules"], legacy, old["version"] != VERSION))
          and old.get("separator") in ("", "\n", "\r\n") and type(old.get("memory_created")) is bool
          and all(isinstance(old.get(k), str) for k in ("block", "prefix", "config", "state_dir"))
          and isinstance(old.get("dirs"), list) and set(old["dirs"]) <= tx.directories, error)
    return old, data


def plan(a, tx, report):
    writable(tx.pending)
    report["environment"]["metadata_writable"] = True
    if a.operation == "rollback":
        undo, interrupted = tx.rollback_plan()
        report["interrupted"] = interrupted
        return undo
    check(not tx.pending.exists(), "Interrupted change. Run --rollback first.", 7)
    old, prior = manifest(tx)
    report["installed_version"] = old.get("version")
    uninstall = a.operation == "uninstall"
    if uninstall and not old:
        memory_plan(tx, {}, None, set())
        return tx
    if uninstall:
        preset, selected = None, set()
    else:
        preset, selected = selection(a, old)
    report.update(preset=preset, modules=sorted(selected))
    current = old.get("files", {})
    sources = payload(selected)
    dirs = set()
    if not uninstall:
        # Older manual installations also used underscore spellings.
        for module in sorted(PRESETS["full"]):
            for spelling in (module, module.replace("-", "_")):
                if spelling in old.get("modules", []):
                    continue
                directory = safe(tx.layout.skills / spelling)
                check(not directory.exists(),
                      f"Unmanaged skill at {directory}. Ask the owner to reconcile existing skills first.")
    hashes = {}
    for name in sorted(set(current) | set(sources)):
        path = tx.path(name)
        before = read(path)
        if name in current:
            check(before is not None and digest(before) == current[name],
                  f"Missing or edited managed file at {path}. Save edits separately and restore the original.")
        else:
            check(before is None, f"Unmanaged file at {path}")
        after = None
        if name in sources:
            after = installed_bytes(tx, name, sources[name], selected)
            hashes[name] = digest(after)
            for parent in Path(name).parents:
                if str(parent) not in (".", META) and (not tx.layout.locate(str(parent)).exists()
                                                       or str(parent) in old.get("dirs", [])):
                    dirs.add(str(parent))
        tx.add(name, before, after)
    tx.prune = set(old.get("dirs", [])) - dirs
    memory = memory_plan(tx, old, preset, selected)
    new = None
    if not uninstall:
        if old:
            check(old["config"] == str(tx.config), "Use the original --config or BRIDGE_HOME for this install")
        cfg = configuration(a, tx, old, report)
        report["cron"] = onboarding(a, selected)
        if SHARED in selected:
            report["memory_setup"] = {
                "guide": "shared-memory/GUIDE.md", "helper": "shared-memory/memory.py",
                "next": "confirm_private_space", "space_access": "unverified",
                "migration": "separate_opt_in", "schedule": "not_applied",
            }
        new = encoded(dict(project="muse-chatgpt-bridge", version=VERSION, preset=preset,
                           modules=sorted(selected), files=hashes, dirs=sorted(dirs),
                           config=str(tx.config), state_dir=str(cfg["state_dir"]), **tx.layout.binding(), **memory))
    tx.add(MANIFEST, prior, new)
    if not uninstall:
        report["changes"] = tx.report()
        inspect_cli(a, cfg, report)
    return tx


def locations(a):
    skills = safe(absolute(a.skills_dir)) if a.skills_dir else None
    target = safe(absolute(a.target)) if a.target else skills.parent
    skills = skills or safe(target / "skills")
    memory = safe(absolute(a.memory_file) if a.memory_file else target / MEMORY)
    meta = target / META
    check(skills != target and skills not in target.parents and skills != meta and meta not in skills.parents
          and memory != target and memory not in target.parents and memory not in skills.parents
          and memory != skills and skills not in memory.parents and meta not in memory.parents
          and memory.name == MEMORY, "Choose separate skills, MEMORY.md and private metadata locations")
    check(not skills.exists() or skills.is_dir(), "Expected a custom skills directory")
    check(not memory.exists() or memory.is_file(), "Expected a regular MEMORY.md")
    if a.operation not in ("rollback", "uninstall"):
        # These are ambiguity checks only. Never select another location implicitly.
        home = Path.home()
        roots = {target, skills.parent}
        observed = {home / "workspace/custom-skills"} | {root / "custom-skills" for root in roots}
        message = ("Conflicting Muse locations. Confirm the real --skills-dir and --memory-file, "
                   "then reconcile any older installation with the owner.")
        check(not any(os.path.lexists(p) for p in observed if p != skills), message)
        candidates = {home / MEMORY} | {root / MEMORY for root in roots}
        candidates.update(root.parent / MEMORY for root in roots if root.name == "workspace")
        check(not any(os.path.lexists(p) for p in candidates if p != memory), message)
        for other in {root / "skills" for root in roots} - {skills}:
            for module in PRESETS["full"]:
                for name in (module, module.replace("-", "_")):
                    check(not os.path.lexists(other / name), message)
    return Layout(target, skills, memory)


def run(a, report):
    layout = locations(a)
    target = layout.target
    check(not target.exists() or target.is_dir(), "Target must be a Muse workspace directory")
    check(target != Path("/") and target != ROOT, "Choose a separate Muse workspace")
    if "BRIDGE_CONFIG" in os.environ:
        check(Path(os.environ["BRIDGE_CONFIG"]).expanduser().is_absolute(),
              "BRIDGE_CONFIG must select an absolute bridge configuration file")
    explicit = a.config or os.environ.get("BRIDGE_CONFIG")
    config = absolute(explicit or Path(os.environ.get("BRIDGE_HOME", HOME)) / "config.local.json")
    local = target / "config.local.json"
    if not explicit and not os.path.lexists(config) and os.path.lexists(local):
        config = local
    if a.config and os.environ.get("BRIDGE_CONFIG"):
        check(config == absolute(os.environ["BRIDGE_CONFIG"]), "Conflicting --config and BRIDGE_CONFIG")
    check(config.suffix == ".json" and config.name not in ("auth.json", "credentials.json")
          and ".codex" not in config.parts
          and target / META not in config.parents and layout.skills not in config.parents
          and config != layout.skills,
          "Choose a separate bridge JSON config path")
    report.update(operation=a.operation, dry_run=a.dry_run, target=str(target),
                  environment={"python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
                               "os": sys.platform, "node": shutil.which("node"), "npm": shutil.which("npm"),
                               "skills": str(layout.skills), "skills_exists": layout.skills.is_dir(),
                               "memory": str(layout.memory), "memory_exists": layout.memory.exists()},
                  auth="unverified", quota="unverified", shared_memory="unverified")
    require(sys.version_info >= (3, 9) and os.name == "posix" and sqlite3.sqlite_version_info >= (3, 30),
            "Requires POSIX, Python 3.9+ and SQLite 3.30+")
    allowed = set(payload(PRESETS["full"]))
    apply = not a.dry_run and a.operation != "doctor"
    if apply and not target.exists() and a.operation == "uninstall":
        report.update(status="unchanged", installed_version=None, changes=[])
        return
    if apply:
        with locked(layout):
            tx = plan(a, Changes(layout, config, allowed), report)
            report["changes"] = tx.report()
            if report.get("interrupted"):
                tx.recover()
            else:
                tx.commit(a.operation)
        status = "applied" if tx.files or report.get("interrupted") else "unchanged"
    else:
        tx = plan(a, Changes(layout, config, allowed), report)
        report["changes"] = tx.report()
        status = "preview" if a.dry_run else ("changes_needed" if tx.files else "local_checks_passed")
    report["status"] = status
    if apply and a.operation != "rollback":
        report["installed_version"] = None if a.operation == "uninstall" else VERSION


def main():
    os.umask(0o077)
    report = {"version": VERSION}
    code = 0
    try:
        run(arguments(), report)
    except BridgeError as exc:
        code, report["error"] = exc.code, str(exc)
    except OSError as exc:
        code, report["error"] = 5, f"File operation failed ({exc.strerror}). Check permissions, paths and free space."
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, RuntimeError):
        code, report["error"] = 2, "Invalid configuration, inventory or installation metadata. Check JSON and paths."
    if code:
        report["status"] = "error"
    report["exit_code"] = code
    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    else:
        print(f"muse-chatgpt-bridge {VERSION} — {report['status']}")
        for change in report.get("changes", []):
            print(f"  {change['action']:7} {change['path']}")
        for key in ("environment", "installed_version", "modules", "configuration", "cli", "cron", "memory_setup"):
            if key in report:
                print(key, json.dumps(report[key], indent=2))
        if code:
            print(report["error"], file=sys.stderr)
        else:
            print("Login, quota, Muse tasks and Space are unverified.")
    return code


if __name__ == "__main__":
    sys.exit(main())
