"""Shared configuration and safe CLI plumbing for the bridge. No import-time I/O."""
import argparse
import copy
from datetime import timezone
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

VERSION = "0.1.0-beta.7"
# The installer binds this literal in the managed copy only.
MANAGED_META = None
HOME = "~/workspace/muse-chatgpt-bridge-state"
LEVELS = {"L1": "medium", "L2": "high", "L3": "xhigh"}
CALLERS = ("foreground", "background-b1", "background-b2", "background-priority", "memory-sync")
DEFAULTS = {
    "version": VERSION, "timezone": "UTC", "language": "en", "state_dir": HOME,
    "codex": {"cli_path": "~/workspace/codex-cli/node_modules/.bin/codex",
              "cli_version": "0.180.0", "workdir": ""},
    "models": {level: {"model": "gpt-6.3-astra", "effort": effort}
               for level, effort in LEVELS.items()},
    "quota": {"thresholds": {"full": 30, "reduced": 15, "minimal": 5},
              "deferrable_task_types": ["research-report"],
              "resume_buffer_minutes": 3, "notify_wait_hours": 24},
    "scheduled": {"monthly_total_cap": 15, "daily_cap_excluding_priority": 2,
                  "monthly_token_soft_warn": 150000, "default_class_for_new_jobs": "B1",
                  "pools": {"priority": {"monthly_cap": 3}, "standard": {"monthly_cap": 5},
                            "b1": {"monthly_cap": 7}},
                  "xhigh_allowlist": [], "jobs": {}},
    "shared_memory": {"enabled": False, "sync_times": ["00:00", "06:00", "12:00", "18:00"],
                      "sensitive_topics_auto_record": False, "sensitive_topics": [],
                      "approve_for_me_consent": False, "space_id": "", "pages": {}, "cache_dir": ""}
}


class BridgeError(Exception):
    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        # argparse normally echoes unrecognized arguments, which may contain user data.
        raise BridgeError("invalid arguments, see --help")


def emit(data, stream=None):
    print(json.dumps(data, allow_nan=False), file=stream or sys.stdout)


def run_main(main):
    try:
        return main()
    except BridgeError as exc:
        emit({"error": str(exc)}, sys.stderr)
        return exc.code
    except (OSError, sqlite3.Error, ValueError, OverflowError, RecursionError,
            subprocess.SubprocessError, ImportError):
        emit({"error": "local operation failed, verify installation and private state"}, sys.stderr)
        return 1


def require(condition, reason="invalid configuration"):
    if not condition:
        raise BridgeError(reason)


def slug(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value)


def identifier(value):
    require(slug(value), "expected a short opaque identifier")
    return value


def period_start(now, zone):
    local = now.astimezone(zone)
    day = local.replace(hour=0, minute=0, second=0, microsecond=0, fold=0)
    return day.timestamp(), day.replace(day=1).timestamp()


def _merge(base, changes):
    require(isinstance(changes, dict))
    for k, v in changes.items():
        require(k in base, "unknown configuration key")
        require(type(v) is type(base[k]), "wrong configuration type")
        if isinstance(v, dict) and k not in ("jobs", "pages"):
            if k == "pools":
                for name in v:
                    base[k].setdefault(name, {"monthly_cap": 0})
            _merge(base[k], v)
        else:
            base[k] = v


def _validate(cfg):
    require(cfg["version"] == VERSION, "unsupported configuration version")
    require(slug(cfg["codex"]["cli_version"]), "invalid CLI version")
    for level, effort in LEVELS.items():
        spec = cfg["models"][level]
        require(slug(spec["model"]) and spec["effort"] == effort, "invalid tier mapping")
    quota = cfg["quota"]
    t = quota["thresholds"]
    require(0 < t["minimal"] < t["reduced"] < t["full"] <= 100, "invalid quota thresholds")
    require(0 <= quota["resume_buffer_minutes"] <= 10080 and quota["notify_wait_hours"] >= 0)
    require(all(slug(x) for x in quota["deferrable_task_types"]))
    s = cfg["scheduled"]
    require(s["default_class_for_new_jobs"] in ("B0", "B1"))
    require(min(s["monthly_total_cap"], s["daily_cap_excluding_priority"],
                s["monthly_token_soft_warn"]) >= 0, "negative budget")
    for name, pool in s["pools"].items():
        require(slug(name) and pool["monthly_cap"] >= 0, "invalid pool")
    for name, job in s["jobs"].items():
        require(slug(name) and isinstance(job, dict))
        require(not set(job) - {"class", "pool", "levels", "default_level", "deferrable", "task_type"})
        cls = job.get("class")
        require(cls in ("B0", "B1", "B2", "independent"), "invalid job class")
        if cls == "B2":
            require(slug(job.get("pool")) and job["pool"] in s["pools"] and job["pool"] != "b1",
                    "B2 requires a named pool")
        else:
            require("pool" not in job and not job.get("deferrable"))
        require(type(job.get("deferrable", False)) is bool)
        require(job.get("default_level", "L1") in ("L1", "L2"))
        levels = job.get("levels", {})
        require(isinstance(levels, dict) and all(slug(k) and v in ("L1", "L2", "L3")
                                                for k, v in levels.items()))
        require(cls == "B2" or "L3" not in levels.values())
        if "task_type" in job:
            require(slug(job["task_type"]))
        if job.get("deferrable", job.get("pool") == "priority"):
            require(job.get("task_type", "research-report") in quota["deferrable_task_types"],
                    "deferrable job needs an allowed task type")
    for name in s["xhigh_allowlist"]:
        require(slug(name) and s["jobs"].get(name, {}).get("class") == "B2",
                "only named B2 jobs can use xhigh")
    mem = cfg["shared_memory"]
    require(not mem["sensitive_topics_auto_record"] and all(slug(v) for v in mem["sensitive_topics"]))
    require(all(isinstance(v, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", v)
                for v in mem["sync_times"]))
    if mem["enabled"]:
        pages = mem["pages"]
        require("root" in pages, "shared memory needs a root page")
        require(all(isinstance(value, str) and value.strip()
                    for value in (mem["space_id"], *pages.values())),
                "shared memory needs nonblank Space and Page IDs")


def strict_json(raw):
    """Reject duplicate fields and non-standard numeric constants at input boundaries."""
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate JSON key")
        return result

    def invalid_number(_):
        raise ValueError("invalid JSON number")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_number)


def check_managed_overrides(cfg, env, code=2):
    """A managed job must use the same budget windows, ledger and CLI as doctor."""
    if env.get("BRIDGE_TIMEZONE", cfg["timezone"]) != cfg["timezone"]:
        raise BridgeError("BRIDGE_TIMEZONE conflicts with the configured timezone", code)
    for name, path in (("BRIDGE_CODEX_CLI", cfg["codex"]["cli_path"]), ("BRIDGE_STATE_DIR", cfg["state_dir"])):
        if name in env and Path(env[name]).expanduser() != Path(path).expanduser():
            raise BridgeError(f"{name} conflicts with the managed configuration", code)


def installed_paths():
    meta = Path(MANAGED_META)
    file = meta / "manifest.json"
    recovery = "Missing or invalid install metadata. Restore the original private installer directory before retrying."
    require(not (meta / "pending.json").exists(), "installation interrupted or in progress, check --rollback")
    require(meta.is_absolute() and not meta.is_symlink() and not file.is_symlink(), recovery)
    try:
        manifest = strict_json(file.read_bytes())
        require(manifest["project"] == "muse-chatgpt-bridge" and manifest["version"] == VERSION
                and Path(manifest["skills_dir"]) == Path(__file__).resolve().parent
                and Path(manifest["memory_file"]).is_absolute(), recovery)
        config, state = Path(manifest["config"]), Path(manifest["state_dir"])
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise BridgeError(recovery) from exc
    require(config.is_absolute() and state.is_absolute() and config.is_file() and not config.is_symlink(),
            "Installed configuration missing or unsafe. Restore the original configuration.")
    return config, state


def load_config():
    cfg = copy.deepcopy(DEFAULTS)
    explicit = os.environ.get("BRIDGE_CONFIG")
    if MANAGED_META is not None:
        file, home = installed_paths()
        require(explicit is None or (Path(explicit).expanduser().is_absolute()
                                    and Path(os.path.abspath(Path(explicit).expanduser())) == file),
                "BRIDGE_CONFIG conflicts with installed configuration")
    else:
        home = Path(os.environ.get("BRIDGE_HOME", HOME)).expanduser()
        if explicit is not None:
            file = Path(explicit).expanduser()
            require(file.is_file(), "BRIDGE_CONFIG file missing")
        else:
            files = [home / "config.local.json", Path(__file__).resolve().parents[1] / "config.local.json"]
            file = next((path for path in files if path.is_file()), None)
    cfg["state_dir"] = str(home)
    if file is not None:
        try:
            _merge(cfg, strict_json(file.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            raise BridgeError("cannot read configuration JSON") from exc
    if MANAGED_META is not None:
        check_managed_overrides(cfg, os.environ)
        require(Path(cfg["state_dir"]).expanduser() == home, "installed state directory mismatch")
    return validate_config(cfg, os.environ)


def validate_config(cfg, env):
    """Validate a merged configuration and normalize paths without creating state."""
    _validate(cfg)
    cfg["timezone"] = env.get("BRIDGE_TIMEZONE", cfg["timezone"])
    try:
        cfg["zone"] = timezone.utc if cfg["timezone"] == "UTC" else ZoneInfo(cfg["timezone"])
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise BridgeError("invalid timezone or missing system timezone database") from exc
    state = Path(env.get("BRIDGE_STATE_DIR", cfg["state_dir"])).expanduser()
    cli = cfg["codex"]
    cli["cli_path"] = str(Path(env.get("BRIDGE_CODEX_CLI", cli["cli_path"])).expanduser())
    cli["workdir"] = str(Path(cli["workdir"]).expanduser() if cli["workdir"] else state / "advisor-workdir")
    require(all(Path(x).is_absolute() for x in (state, cli["cli_path"], cli["workdir"])),
            "state, workdir and CLI paths must be absolute")
    require(Path(cli["workdir"]).resolve() not in (state.resolve(), Path.home().resolve(), Path("/")),
            "use a dedicated workdir")
    cfg["state_dir"] = state
    return cfg


def private_dir(path):
    path = Path(path)
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or path.stat().st_mode & 0o077 or path.stat().st_uid != os.getuid():
        raise BridgeError("state and work directories must be private, owner only", 1)
    return path


def test_env():
    return "BRIDGE_TEST_MODE" in os.environ or "QUOTA_MOCK_FILE" in os.environ


def cli_context(cfg):
    """Use the same account context for quota and inference. Do not pass API keys."""
    if test_env():
        raise BridgeError("external calls disabled in test mode")
    env = {key: os.environ[key] for key in os.environ if key not in ("OPENAI_API_KEY", "CODEX_API_KEY")}
    env.update(BRIDGE_ADVISOR_ACTIVE="1", CODEX_ADVISOR_ACTIVE="1")
    return {"cwd": private_dir(cfg["codex"]["workdir"]), "env": env, "start_new_session": True}


def stop_cli(proc):
    """A CLI launcher may have descendants holding its pipes open."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def verify_cli(cfg):
    if test_env():
        raise BridgeError("external calls disabled in test mode")
    if cfg.get("_verified"):
        return
    cli = cfg["codex"]
    try:
        result = subprocess.run([cli["cli_path"], "--version"], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10,
                                **cli_context(cfg))
    except (OSError, subprocess.SubprocessError) as exc:
        raise BridgeError("configured Codex CLI unavailable", 1) from exc
    if result.returncode or result.stdout.split()[-1:] != [cli["cli_version"].encode()]:
        raise BridgeError("configured Codex CLI version mismatch", 1)
    cfg["_verified"] = True
