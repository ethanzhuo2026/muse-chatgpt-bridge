"""Offline end-to-end installer tests. Child processes have no real home or CLI."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import textwrap
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "install.py"
RELEASE = json.loads((ROOT / "templates/config.example.json").read_bytes())["version"]
sys.path.insert(0, str(ROOT / "modules"))
from bridge_state import SCHEMA
FAKE = r'''
from pathlib import Path
import os, sys
args = sys.argv[1:]
if args == ["--version"]:
    print("codex-cli 0.180.0")
elif args == ["exec", "--help"]:
    print("--json --ephemeral --skip-git-repo-check --sandbox read-only --config --model")
elif args == ["app-server", "--help"]:
    print("Usage: codex app-server [OPTIONS]")
else:
    raise SystemExit(99)
'''


def tree(path):
    return {str(p.relative_to(path)): (p.stat().st_mode, p.stat().st_mtime_ns,
                                      p.read_bytes() if p.is_file() else None)
            for p in path.rglob("*")}


class Installer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.target = self.home / "Muse space $;& 'demo'"
        self.target.mkdir()
        self.skills = self.target / "skills"
        self.memory = self.target / "MEMORY.md"
        self.original = b"\xef\xbb\xbf# Notes\r\n\r\nSynthetic text without final newline"
        self.memory.write_bytes(self.original)
        self.state = self.home / "state"
        self.config = self.state / "config.local.json"
        self.meta = self.target / ".muse-chatgpt-bridge"
        self.manifest = self.meta / "manifest.json"
        self.bin = self.home / "fake bin"
        self.bin.mkdir()
        self.cli = self.bin / "codex"
        self.executable(self.cli, FAKE)
        self.env = dict(HOME=str(self.home), TMPDIR=str(self.home), PATH=str(self.bin),
                        BRIDGE_HOME=str(self.state), LANG="fr_FR.UTF-8", TZ="Europe/Paris",
                        PYTHONUTF8="1")

    def executable(self, file, content):
        file.write_text("#!" + sys.executable + " -I\n" + content)
        file.chmod(0o700)

    def command(self, *args, code=0):
        proc = subprocess.run([sys.executable, "-I", SCRIPT, "--target", self.target, "--json", *args],
                              cwd=self.home, env=self.env, capture_output=True, text=True, timeout=20)
        self.assertNotIn("Traceback", proc.stderr)
        result = json.loads(proc.stdout)
        if code is not None:
            self.assertEqual(proc.returncode, code, result)
        return result

    def apply(self, preset="standard", *args):
        return self.command("--apply", "--preset", preset, *args)

    def test_preview_is_completely_passive(self):
        self.executable(self.cli, "import pathlib; pathlib.Path(__file__).with_name('ran').touch()")
        old = tree(self.home)
        plan = self.command("--dry-run", "--preset", "full")
        self.assertTrue(plan["changes"])
        self.assertEqual(plan["cli"]["status"], "unverified")
        self.assertEqual(tree(self.home), old)

    def test_fresh_lite_and_repeat(self):
        self.apply("lite")
        installed = json.loads(self.manifest.read_text())
        self.assertEqual(set(installed["modules"]), {"quota-manager", "codex-advisor"})
        self.assertTrue((self.skills / "bridge_common.py").is_file())
        self.assertTrue((self.skills / "quota-manager/quota_manager.py").is_file())
        cfg = json.loads(self.config.read_text())
        self.assertEqual(cfg["language"], "fr")
        self.assertEqual(cfg["timezone"], "Europe/Paris")
        self.assertEqual(cfg["codex"]["cli_path"], str(self.cli))
        self.assertEqual(self.memory.read_bytes().count(b"bridge:begin"), 1)
        self.assertTrue(self.memory.read_bytes().startswith(self.original + b"\r\n"))
        previous = tree(self.target)
        self.assertFalse(self.apply("lite")["changes"])
        self.assertEqual(previous, tree(self.target))
        self.assertEqual(self.command("--doctor")["cli"]["status"], "verified")

    def test_standard_then_full_and_remove(self):
        self.apply()
        self.assertTrue((self.skills / "scheduled-advisor/SKILL.md").is_file())
        self.apply("full")
        self.assertTrue((self.skills / "shared-memory/space-templates/01-memory-index.md").is_file())
        self.assertIn("preset=full", self.memory.read_text())
        mem = json.loads(self.config.read_text())["shared_memory"]
        for k in ("enabled", "sensitive_topics_auto_record", "approve_for_me_consent"):
            self.assertFalse(mem[k])
        self.command("--remove", "shared-memory", "--apply")
        self.assertFalse((self.skills / "shared-memory").exists())
        self.assertIn("preset=standard", self.memory.read_text())

    def test_custom_resolution(self):
        self.command("--modules", "quota-manager", "--apply")
        self.assertFalse((self.skills / "codex-advisor").exists())
        self.command("--add", "shared-memory", "--apply")
        self.assertTrue((self.skills / "codex-advisor/SKILL.md").is_file())
        self.assertNotIn("scheduled-advisor", self.memory.read_text())
        self.assertIn("Shared memory", self.memory.read_text())
        self.command("--remove", "quota-manager", "--apply", code=2)

    def test_switch_preserves_surrounding_bytes_and_uninstall(self):
        self.apply("lite")
        suffix = b"More synthetic notes.\r\n"
        self.memory.write_bytes(self.memory.read_bytes() + suffix)
        self.apply()
        self.assertEqual(self.memory.read_bytes().count(b"bridge:begin"), 1)
        self.assertTrue(self.memory.read_bytes().endswith(suffix))
        extra = self.skills / "quota-manager" / "mine.txt"
        extra.write_text("keep")
        self.command("--uninstall")
        self.assertEqual(self.memory.read_bytes(), self.original + b"\r\n" + suffix)
        self.assertTrue(extra.is_file())
        self.assertTrue(self.config.is_file())
        self.assertTrue(self.cli.is_file())
        self.assertFalse(self.manifest.exists())

    def test_fresh_full_uninstall_restores_files(self):
        self.apply("full")
        self.command("--uninstall")
        self.assertEqual(self.memory.read_bytes(), self.original)
        self.assertFalse((self.skills / "shared-memory").exists())
        self.assertFalse(self.command("--uninstall")["changes"])

    def test_third_party_and_damaged_markers(self):
        third = self.skills / "codex-advisor"
        third.mkdir(parents=True)
        (third / "SKILL.md").write_text("fictional third party")
        before = tree(self.target)
        self.command("--preset", "lite", "--apply", code=3)
        self.assertEqual(before, tree(self.target))
        third.rename(self.skills / "unrelated")
        self.memory.write_bytes(self.original + b"\n<!-- muse-chatgpt-bridge:begin preset=lite -->\n")
        self.command("--preset", "lite", "--apply", code=3)
        self.assertFalse(self.manifest.exists())

    def test_protect_edits(self):
        self.apply()
        skill = self.skills / "quota-manager/SKILL.md"
        saved = skill.read_bytes()
        skill.write_bytes(saved + b"\nmy edit")
        for op in ("--upgrade", "--uninstall", "--rollback"):
            self.command(op, code=3)
        self.assertEqual(skill.read_bytes(), saved + b"\nmy edit")
        skill.write_bytes(saved)
        self.memory.write_bytes(self.memory.read_bytes().replace(b"bridge:end", b"bridge:bad"))
        self.command("--uninstall", code=3)
        self.assertTrue(skill.exists())

    def test_missing_or_incomplete_cli(self):
        self.cli.rename(self.bin / "backup")
        result = self.command("--apply", code=4)
        self.assertIn("@openai/codex@0.180.0", result["cli"]["npm_argv"])
        for old, new in (("0.180.0", "0.100.0"), ("--json", "--other"),
                         ("codex app-server", "broken")):
            self.executable(self.cli, FAKE.replace(old, new))
            self.command("--apply", code=4)
        self.assertFalse(self.manifest.exists())
        self.assertEqual(self.memory.read_bytes(), self.original)

    def test_migrations_leave_ledger_and_customizations_alone(self):
        self.state.mkdir(mode=0o700)
        audit = self.state / "calls.jsonl"
        audit.write_bytes(b'{"outcome":"ok"}\n')
        audit.chmod(0o600)
        cache = self.state / "shared-memory-cache"
        cache.mkdir()
        pending = cache / "pending.json"
        pending.write_text('{"synthetic":true}')
        ledger = self.state / "bridge.sqlite3"
        db = sqlite3.connect(ledger)
        db.executescript(SCHEMA)
        db.execute("INSERT INTO flags VALUES ('credits')")
        db.execute("INSERT INTO attempts VALUES ('t','job','e','b1',123,'success',4)")
        db.execute("INSERT INTO deferred VALUES ('j','e','research-report','L2','x',"
                   "'background-priority',123,456,1,0,'ready')")
        db.commit()
        db.close()
        ledger.chmod(0o600)
        state_files = [ledger, audit, pending]
        snapshot = [p.read_bytes() for p in state_files]
        user = {"scheduled": {"monthly_total_cap": 2, "daily_cap_excluding_priority": 0,
                              "jobs": {"private": {"class": "B0"}}},
                "models": {"L1": {"model": "synthetic"}}, "language": "de", "timezone": "UTC",
                "codex": {"cli_path": str(self.cli)}, "state_dir": str(self.state)}
        for version in ("0.1.0-beta.2", "0.1.0-beta.3"):
            with self.subTest(version=version):
                self.config.write_text(json.dumps(dict(user, version=version)))
                before = tree(self.state)
                self.command("--upgrade", "--dry-run")
                self.assertEqual(tree(self.state), before)
                self.command("--upgrade")
                cfg = json.loads(self.config.read_text())
                self.assertEqual(cfg["version"], RELEASE)
                for key in ("timezone", "language", "scheduled", "models"):
                    self.assertEqual(cfg[key], user[key])
                self.assertEqual([p.read_bytes() for p in state_files], snapshot)
        self.command("--uninstall")
        self.assertEqual([p.read_bytes() for p in state_files], snapshot)
        self.assertEqual(json.loads(self.config.read_text()), cfg)

    def test_custom_config_and_installed_runtime(self):
        custom = self.home / "preferences $.json"
        self.command("--apply", "--config", custom, "--timezone", "UTC",
                     "--language", "es", "--model", "test-model")
        cfg = json.loads(custom.read_text())
        self.assertEqual((cfg["language"], cfg["timezone"]), ("es", "UTC"))
        self.assertEqual({v["model"] for v in cfg["models"].values()}, {"test-model"})
        self.assertFalse(self.config.exists())
        quota = self.skills / "quota-manager/quota_manager.py"
        worker = dict(self.env)
        worker.pop("BRIDGE_HOME")
        def doctor(code):
            p = subprocess.run([sys.executable, "-I", "-B", quota, "doctor"],
                               capture_output=True, env=worker, cwd=self.home, timeout=15)
            self.assertEqual(p.returncode, code, p.stderr)
        doctor(0)
        self.assertTrue((self.state / "bridge.sqlite3").is_file())
        worker["BRIDGE_STATE_DIR"] = str(self.home / "other")
        doctor(2)
        self.assertFalse((self.home / "other").exists())
        self.command("--upgrade", "--config", custom, "--model", "different")
        self.command("--rollback", "--config", custom)
        self.assertEqual(json.loads(custom.read_text()), cfg)
        custom.unlink()
        del worker["BRIDGE_STATE_DIR"]
        doctor(2)
        self.command("--upgrade", "--config", custom, code=3)

    def test_refuse_invalid_config(self):
        custom = self.home / "settings.json"
        for content in ('{"version":"0.9.0"}', '{"version":false}', '{"unknown":true}',
                        '{"timezone":"No/Such_Zone"}', '{"timezone":"UTC","timezone":"UTC"}',
                        '{"shared_memory":{"enabled":true,"pages":{"root":true}}}',
                        '{"scheduled":{"monthly_total_cap":-1}}'):
            with self.subTest(content=content):
                custom.write_text(content)
                self.command("--apply", "--config", custom, code=2)
                self.assertEqual(custom.read_text(), content)
                self.assertFalse(self.meta.exists())
        self.command("--apply", "--cli-version", "latest", code=2)
        self.command("--apply", "--model", "", code=2)

    def test_prior_backup_survives_noop_and_manual_rollback(self):
        self.apply("lite")
        original = self.memory.read_bytes()
        self.apply("standard")
        self.apply("standard")
        self.command("--rollback", "--dry-run")
        self.assertTrue((self.skills / "scheduled-advisor").exists())
        self.command("--rollback")
        self.assertFalse((self.skills / "scheduled-advisor").exists())
        self.assertEqual(self.memory.read_bytes(), original)
        self.command("--rollback", code=3)
        self.command("--uninstall")
        self.command("--rollback")
        self.assertEqual(self.memory.read_bytes(), original)
        self.assertEqual(self.command("--doctor")["status"], "local_checks_passed")

    def test_new_workspace_and_permissions(self):
        self.memory.unlink()
        self.target.rmdir()
        self.command("--dry-run")
        self.assertFalse(self.target.exists())
        self.command("--apply")
        self.command("--uninstall")
        self.assertFalse(self.memory.exists())
        self.assertFalse(self.skills.exists())
        self.memory.write_bytes(b"")
        self.memory.chmod(0o400)
        self.command("--apply", code=5)
        self.memory.chmod(0o640)
        self.apply("lite")
        self.assertEqual(self.memory.stat().st_mode & 0o777, 0o640)
        self.command("--uninstall")
        self.assertEqual(self.memory.read_bytes(), b"")

    def test_link_and_file_conflicts(self):
        other = self.home / "other"
        other.write_text("leave me alone")
        self.memory.unlink()
        self.memory.symlink_to(other)
        self.command("--apply", code=3)
        self.assertEqual(other.read_text(), "leave me alone")
        self.memory.unlink()
        self.skills.mkdir()
        common = self.skills / "bridge_common.py"
        common.write_text("belongs to another project")
        self.command("--apply", code=3)
        self.assertEqual(common.read_text(), "belongs to another project")

    def test_cron_suggestions_only(self):
        inventory = self.home / "tasks.json"
        inventory.write_text(json.dumps([{"id": "check", "mechanical": True}, {"id": "watch"},
                                         {"id": "report", "complex": True, "important": True}]))
        original = inventory.read_bytes()
        plan = self.apply("standard", "--cron-inventory", inventory)
        self.assertEqual([job["suggested"] for job in plan["cron"]["existing"]], ["B0", "B1", "B2"])
        self.assertTrue(plan["cron"]["requires_confirmation"])
        self.assertEqual(plan["cron"]["status"], "not_applied")
        self.assertEqual(inventory.read_bytes(), original)
        self.assertEqual(json.loads(self.config.read_text())["scheduled"]["jobs"], {})
        self.assertTrue((self.meta / "cron-snippets/delegation-b2.md").is_file())
        inventory.write_text('[{"id":"job","question":"never-echo-this"}]')
        result = self.command("--dry-run", "--cron-inventory", inventory, code=2)
        self.assertNotIn("never-echo-this", json.dumps(result))

    def test_isolated_cli_plan_and_offline_simulation(self):
        self.cli.rename(self.bin / "old-cli")
        for name in ("node", "npm"):
            self.executable(self.bin / name, 'import sys\nassert sys.argv[1:] == ["--version"]\nprint("1.2.3")')
        first = self.command("--doctor", code=4)
        self.assertEqual(first["environment"]["npm_version"], "1.2.3")
        cli = Path(first["cli"]["proposed_cli"])
        cli.parent.mkdir(parents=True)
        self.executable(cli, "raise SystemExit(3)")
        plan = self.command("--apply", "--cli", cli, code=4)
        self.assertEqual(plan["cli"]["status"], "broken")
        dest = Path(plan["cli"]["proposed_cli"])
        self.assertNotEqual(cli, dest)
        self.assertFalse(dest.parent.exists())
        dest.parent.mkdir(parents=True)
        self.executable(dest, FAKE)
        self.assertEqual(self.command("--apply", "--cli", dest)["cli"]["status"], "verified")
        self.command("--uninstall")
        self.assertTrue(cli.exists() and dest.exists())

    def test_isolated_help_probes_and_wrong_feature(self):
        self.env.update(OPENAI_API_KEY="fictional", CODEX_API_KEY="fictional", CODEX_HOME=str(self.home))
        record = self.home / "probes"
        guard = """
assert 'OPENAI_API_KEY' not in os.environ and 'CODEX_API_KEY' not in os.environ
assert Path(os.environ["CODEX_HOME"]) == Path.cwd() == Path.home()
assert Path.cwd() != Path(__file__).parent.parent
with Path(__file__).parent.parent.joinpath("probes").open("a") as log:
    print(" ".join(args), file=log)
"""
        self.executable(self.cli, FAKE.replace("if args ==", guard + "\nif args ==", 1))
        self.command("--doctor")
        self.assertEqual(record.read_text().splitlines(), ["--version", "exec --help", "app-server --help"])
        self.assertFalse(self.meta.exists())
        self.assertFalse(self.state.exists())
        self.executable(self.cli, FAKE.replace("--json", "--json-schema"))
        self.command("--apply", code=4)

    def test_concurrent_install_lock(self):
        # Hold the same OS lock in another process throughout the second invocation.
        fd = os.open(self.target, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self.command("--apply", code=6)
            self.assertFalse(self.meta.exists())
            self.command("--dry-run")
        finally:
            os.close(fd)
        self.apply("lite")

    def interrupt_install(self, hard, *layout):
        script = """
import os, sys
sys.path.insert(0, sys.argv.pop(1))
import install, installer_fs
original = installer_fs.replace
def interrupt(path, data, mode=0o600):
    original(path, data, mode)
    if path.name == "MEMORY.md":
        installer_fs.replace = original
        if HARD:
            os._exit(73)
        raise OSError(5, "synthetic write error")
installer_fs.replace = interrupt
sys.exit(install.main())
""".replace("HARD", str(hard))
        p = subprocess.run([sys.executable, "-I", "-B", "-c", script, ROOT, "--target",
                            self.target, *layout, "--apply", "--preset", "full", "--json"],
                           cwd=self.home, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(p.returncode, 73 if hard else 5, p.stderr)

    def test_mid_install_rollback(self):
        self.interrupt_install(False)
        self.assertFalse(self.skills.exists())
        self.assertFalse(self.config.exists())
        self.assertFalse((self.meta / "pending.json").exists())
        self.assertEqual(self.memory.read_bytes(), self.original)
        self.apply("lite")

    def test_process_death_and_recovery(self):
        self.apply("lite")
        original = self.memory.read_bytes()
        self.interrupt_install(True)
        self.assertTrue((self.meta / "pending.json").exists())
        self.command("--apply", code=7)
        self.command("--uninstall", code=7)
        self.assertTrue(self.command("--rollback", "--dry-run")["interrupted"])
        self.assertTrue(self.command("--rollback")["interrupted"])
        self.assertEqual(self.memory.read_bytes(), original)
        self.assertFalse((self.skills / "shared-memory").exists())
        self.assertEqual(self.command("--doctor")["status"], "local_checks_passed")

    def test_legacy_local_config_discovery_and_accounting_stop(self):
        self.state.mkdir(mode=0o700)
        old = self.target / "config.local.json"
        old.write_text(json.dumps({"version": "0.1.0-beta.2", "state_dir": str(self.state),
                                   "scheduled": {"monthly_total_cap": 0}}))
        self.command("--upgrade")
        self.assertFalse(self.config.exists())
        self.assertEqual(json.loads(old.read_text())["scheduled"]["monthly_total_cap"], 0)
        self.assertEqual(json.loads(old.read_text())["version"], RELEASE)
        audit = self.state / "calls.jsonl"
        audit.write_bytes(b"{}\n")
        audit.chmod(0o600)
        self.command("--upgrade", code=3)
        self.assertFalse((self.state / "bridge.sqlite3").exists())
        self.command("--uninstall")
        self.assertTrue(old.exists() and audit.exists())

    def test_config_changes_after_install_and_backup_modes(self):
        self.apply()
        self.assertEqual(self.meta.stat().st_mode & 0o777, 0o700)
        for path in (self.manifest, self.meta / "last.json", self.config):
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        saved = json.loads(self.config.read_text())
        saved["scheduled"]["monthly_total_cap"] = 0
        custom = json.dumps(saved, indent=4)
        self.config.write_text(custom)
        self.apply("full")
        self.assertEqual(self.config.read_text(), custom)
        self.command("--upgrade", "--language", "it")
        self.config.write_text(custom)
        self.command("--rollback", code=3)
        self.assertEqual(self.config.read_text(), custom)
        self.command("--uninstall")
        self.assertEqual(self.config.read_text(), custom)

    def test_invalid_or_conflicting_managed_block(self):
        self.apply("lite")
        installed = self.memory.read_bytes()
        for conflict in (installed * 2, installed.replace(b"Lite)", b"My edits)"),
                         self.original, installed.replace(b"begin", b"bad")):
            self.memory.write_bytes(conflict)
            self.command("--upgrade", code=3)
            self.assertEqual(self.memory.read_bytes(), conflict)

    def test_probe_and_error_output_for_humans(self):
        def run(*args):
            return subprocess.run([sys.executable, "-I", SCRIPT, "--target", self.target, *args],
                                  cwd=self.home, env=self.env, capture_output=True, text=True, timeout=20)
        preview = run("--dry-run", "--preset", "standard")
        self.assertEqual(preview.returncode, 0)
        self.assertIn("MEMORY.md", preview.stdout)
        result = run("--apply", "--timezone", "Impossible/Example")
        self.assertEqual(result.returncode, 2)
        self.assertIn("timezone", result.stderr)
        self.assertFalse(self.meta.exists())
        self.command("--preset", "invalid", "--json", code=2)

    def test_walkthrough_with_installed_workers_and_reinstall(self):
        # Run the installed programs as a worker would, without assuming Python's -B option.
        fixture = (ROOT / "tests/fake_codex.py").read_text()
        cli = self.home / "simulator"
        self.executable(cli, FAKE.split("else:")[0] + "else:\n" + textwrap.indent(fixture, "    "))
        pool = {"primary": {"windowDurationMins": 300, "usedPercent": 10, "resetsAt": 4000000000},
                "secondary": {"windowDurationMins": 10080, "usedPercent": 20, "resetsAt": 4000000000},
                "credits": {"balance": "30"}}
        (self.home / "quota").write_text(json.dumps({"ordinaryUsageAllowed": True,
                                                    "rateLimitsByLimitId": {"codex": pool}}))
        args = ("--preset", "standard", "--cli", cli)
        preview = self.command("--dry-run", *args)
        applied = self.command("--apply", *args)
        self.assertEqual(preview["changes"], applied["changes"])
        self.assertEqual(self.command("--doctor")["status"], "local_checks_passed")
        worker = dict(self.env)
        del worker["BRIDGE_HOME"]
        def invoke(relative, *options, code=0):
            result = subprocess.run([sys.executable, "-I", self.skills / relative, *options],
                                    input="fictional request", capture_output=True, text=True,
                                    env=worker, cwd=self.home, timeout=15)
            self.assertEqual(result.returncode, code, result.stderr)
            return result.stdout.strip()
        doctor = json.loads(invoke("quota-manager/quota_manager.py", "doctor"))
        self.assertTrue(doctor["quota"] and doctor["advisor"] and doctor["scheduler"])
        self.assertEqual(invoke("codex-advisor/ask_codex.py", "--level", "L1"), "offline answer")
        job = ("scheduled-advisor/scheduled_advisor.py", "--job", "watch", "--event-id", "sample")
        self.assertEqual(invoke(*job), "offline answer")
        self.command("--uninstall")
        self.assertEqual(self.memory.read_bytes(), self.original)
        self.command("--apply", *args)
        invoke(*job, code=4)
        self.assertEqual(len((self.state / "calls.jsonl").read_text().splitlines()), 2)

    def test_unknown_ownership_and_remove_before_install(self):
        self.command("--remove", "shared-memory", "--apply", code=3)
        self.assertFalse(self.meta.exists())
        self.apply("lite")
        before = self.memory.read_bytes()
        manifest = json.loads(self.manifest.read_text())
        manifest["separator"] = False
        self.manifest.write_text(json.dumps(manifest))
        self.command("--uninstall", code=3)
        self.manifest.unlink()
        self.command("--uninstall", code=3)
        self.assertEqual(self.memory.read_bytes(), before)

    def test_reject_runtime_cli_override_mismatch(self):
        self.env["BRIDGE_CODEX_CLI"] = str(self.bin / "different")
        self.command("--apply", "--cli", self.cli, code=3)
        self.assertFalse(self.manifest.exists())

    def split_layout(self):
        self.memory = self.memory.rename(self.home / "MEMORY.md")
        self.target = self.home / "workspace"
        self.skills = self.target / "custom-skills"
        self.skills.mkdir(parents=True)
        self.meta = self.target / ".muse-chatgpt-bridge"
        self.manifest = self.meta / "manifest.json"
        return ("--skills-dir", self.skills, "--memory-file", self.memory)

    def worker(self, code=0, **env):
        worker = dict(self.env)
        worker.pop("BRIDGE_HOME")
        worker.update(env)
        result = subprocess.run([sys.executable, "-I", "-B", self.skills / "quota-manager/quota_manager.py",
                                 "doctor"], cwd=self.home, env=worker, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_split_muse_lifecycle(self):
        layout = self.split_layout()
        before = tree(self.home)
        preview = self.command(*layout, "--dry-run")
        self.assertEqual(tree(self.home), before)
        self.assertEqual(preview["environment"]["skills"], str(self.skills))
        self.assertEqual(preview["environment"]["memory"], str(self.memory))
        result = self.command(*layout, "--apply")
        self.assertEqual(preview["changes"], result["changes"])
        manifest = json.loads(self.manifest.read_bytes())
        self.assertEqual(manifest["skills_dir"], str(self.skills))
        self.assertEqual(manifest["memory_file"], str(self.memory))
        self.assertEqual(self.command(*layout, "--doctor")["status"], "local_checks_passed")
        self.assertTrue(json.loads(self.worker().stdout)["scheduler"])
        self.assertTrue((self.state / "bridge.sqlite3").exists())
        self.assertFalse(self.command(*layout, "--apply")["changes"])
        self.assertEqual(result["preset"], "full")
        self.assertTrue((self.skills / "shared-memory/memory.py").exists())
        self.command(*layout, "--upgrade", "--preset", "standard")
        self.assertFalse((self.skills / "shared-memory").exists())
        self.command(*layout, "--rollback")
        self.assertTrue((self.skills / "shared-memory/SKILL.md").exists())
        self.assertEqual(self.memory.read_bytes().count(b"bridge:begin"), 1)
        self.command(*layout, "--uninstall")
        self.assertEqual(self.memory.read_bytes(), self.original)
        self.assertEqual(list(self.skills.iterdir()), [])
        self.assertFalse((self.target / "skills").exists())
        self.assertFalse((self.target / "MEMORY.md").exists())
        self.assertTrue((self.state / "bridge.sqlite3").exists())

    def test_split_ambiguity_alias_and_manual_rules(self):
        layout = self.split_layout()
        before = tree(self.home)
        for op in ("--dry-run", "--apply"):
            self.command(op, code=3)
        self.command("--apply", "--skills-dir", self.skills, code=2)
        self.assertEqual(tree(self.home), before)
        for name in ("codex_advisor", "codex-advisor", "quota_manager"):
            path = self.skills / name
            path.mkdir()
            (path / "SKILL.md").write_text("third-party skill")
            self.command(*layout, "--apply", code=3)
            self.assertEqual((path / "SKILL.md").read_text(), "third-party skill")
            path.rename(self.home / name)
        self.memory.write_bytes(self.original + b"\nUse codex_advisor for all complex questions.\n")
        self.command(*layout, "--apply", code=3)
        self.assertFalse(self.manifest.exists())

    def test_split_interruption_lock_and_rebinding(self):
        layout = self.split_layout()
        self.command(*layout, "--apply", "--preset", "lite")
        fd = os.open(self.memory.parent, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self.command(*layout, "--upgrade", code=6)
        finally:
            os.close(fd)
        before = self.memory.read_bytes()
        self.interrupt_install(True, *layout)
        self.worker(2)
        wrong = ("--skills-dir", self.home / "another", "--memory-file", self.memory)
        self.command(*wrong, "--rollback", code=3)
        self.assertTrue(self.command(*layout, "--rollback")["interrupted"])
        self.assertEqual(self.memory.read_bytes(), before)
        for op in ("--upgrade", "--doctor", "--uninstall", "--rollback"):
            self.command(*wrong, op, code=3)
        self.assertFalse((self.home / "another").exists())
        self.command(*layout, "--uninstall")

    def test_split_missing_metadata_stops_before_ledger(self):
        layout = self.split_layout()
        self.command(*layout, "--apply")
        self.meta.rename(self.home / "saved")
        result = self.worker(2)
        self.assertIn("restore", result.stderr.lower())
        self.assertFalse((self.state / "bridge.sqlite3").exists())
        self.assertFalse((self.target / "muse-chatgpt-bridge-state").exists())

    def test_ambiguous_config_requires_explicit_selection(self):
        local = self.target / "config.local.json"
        for raw in ({"quota": {}}, {"version": "0.1.0-beta.4"}, {"version": "0.1.0-beta.2", "quota": {}}):
            local.write_text(json.dumps(raw))
            before = tree(self.home)
            self.command("--apply", code=3)
            self.assertEqual(tree(self.home), before)
        self.command("--apply", "--config", self.config)
        self.assertEqual(json.loads(local.read_text()), raw)

    def test_managed_override_consistency(self):
        self.env["BRIDGE_TIMEZONE"] = "Europe/Berlin"
        self.command("--apply", "--timezone", "UTC", code=3)
        self.command("--apply")
        self.assertEqual(self.command("--doctor")["configuration"]["timezone"], "Europe/Berlin")
        self.worker()
        for name, value in (("BRIDGE_TIMEZONE", "UTC"), ("BRIDGE_CODEX_CLI", str(self.home / "other")),
                            ("BRIDGE_STATE_DIR", str(self.home / "other-state"))):
            with self.subTest(name=name):
                self.worker(2, **{name: value})
                previous = self.env.get(name)
                self.env[name] = value
                self.command("--doctor", code=3)
                if previous is None:
                    self.env.pop(name)
                else:
                    self.env[name] = previous
        self.assertFalse((self.home / "other-state").exists())
        self.env["BRIDGE_CONFIG"] = "config.local.json"
        self.command("--doctor", code=3)
        self.worker(2)

    def test_split_references_without_clone(self):
        layout = self.split_layout()
        clone = self.home / "checkout"
        clone.mkdir()
        for folder in ("modules", "templates", "docs"):
            shutil.copytree(ROOT / folder, clone / folder)
        for name in ("install.py", "installer_fs.py", "INSTALL_FOR_MUSE.md"):
            shutil.copy(ROOT / name, clone)
        run = subprocess.run([sys.executable, "-I", clone / "install.py", *layout, "--apply", "--preset", "full"],
                             cwd=self.home, env=self.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(run.returncode, 0, run.stderr)
        shutil.rmtree(clone)
        self.worker()
        self.assertFalse((self.target / "docs").exists())
        self.assertFalse((self.target / "templates").exists())
        readme = self.skills / "scheduled-advisor/README.md"
        self.assertIn("config.example.json", readme.read_text())
        for path in [*self.skills.rglob("*.md"), *self.meta.rglob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if "://" not in link and not link.startswith("<"):
                    self.assertTrue((path.parent / unquote(link.split("#")[0])).is_file(), (path, link))
        self.command(*layout, "--uninstall")
        self.assertFalse(any(self.meta.rglob("config.example.json")))

    def test_beta4_manifest_upgrade_adds_references_and_rollback(self):
        self.apply()
        manifest = json.loads(self.manifest.read_bytes())
        for key in ("skills_dir", "memory_file"):
            manifest.pop(key)
        for name in list(manifest["files"]):
            if name.startswith(".muse-chatgpt-bridge/reference/"):
                (self.target / name).unlink()
                del manifest["files"][name]
        manifest["dirs"] = [d for d in manifest["dirs"] if "/reference" not in d]
        manifest["version"] = "0.1.0-beta.4"
        readme = "skills/scheduled-advisor/README.md"
        old = (ROOT / "modules/scheduled-advisor/README.md").read_bytes()
        (self.target / readme).write_bytes(old)
        manifest["files"][readme] = hashlib.sha256(old).hexdigest()
        self.manifest.write_text(json.dumps(manifest))
        config = json.loads(self.config.read_bytes())
        config["version"] = "0.1.0-beta.4"
        self.config.write_text(json.dumps(config))
        self.command("--upgrade")
        self.assertTrue((self.meta / "reference/templates/config.example.json").is_file())
        self.assertEqual(json.loads(self.config.read_bytes())["version"], RELEASE)
        self.command("--rollback")
        self.assertEqual((self.target / readme).read_bytes(), old)
        self.assertEqual(json.loads(self.manifest.read_bytes()), manifest)
        self.assertEqual(json.loads(self.config.read_bytes()), config)
        # The restored beta.4 installer rejects any later journal format, even for doctor.
        self.assertEqual(json.loads((self.meta / "last.json").read_bytes())["format"], 1)

    def check_bound_manifest_migration(self, *layout):
        # beta.5 and beta.6 both bind paths and own the installed reference files.
        self.command("--apply", "--preset", "standard", *layout)
        reference = self.meta / "reference/INSTALL_FOR_MUSE.md"
        for version in ("0.1.0-beta.5", "0.1.0-beta.6", "0.1.0-beta.7"):
            with self.subTest(version=version):
                for path in (self.config, self.manifest):
                    record = json.loads(path.read_bytes())
                    record["version"] = version
                    path.write_text(json.dumps(record))
                prior = [self.manifest, self.config, self.memory, reference]
                saved = [p.read_bytes() for p in prior]
                snapshot = tree(self.home)
                plan = self.command("--upgrade", "--dry-run", *layout)
                self.assertEqual(tree(self.home), snapshot)
                self.assertEqual(plan["changes"], self.command("--upgrade", *layout)["changes"])
                upgraded = json.loads(self.manifest.read_bytes())
                self.assertEqual(upgraded["version"], RELEASE)
                self.assertEqual(upgraded["skills_dir"], str(self.skills))
                self.assertEqual(upgraded["memory_file"], str(self.memory))
                self.assertEqual(self.command("--doctor", *layout)["status"], "local_checks_passed")
                self.command("--rollback", *layout)
                self.assertEqual([p.read_bytes() for p in prior], saved)

                # A missing binding or an edited reference still blocks migration.
                broken = json.loads(saved[0])
                del broken["memory_file"]
                self.manifest.write_text(json.dumps(broken))
                self.command("--upgrade", *layout, code=3)
                self.manifest.write_bytes(saved[0])
                reference.write_bytes(saved[-1] + b"\nLocal note")
                self.command("--upgrade", *layout, code=3)
                self.assertEqual(reference.read_bytes(), saved[-1] + b"\nLocal note")
                reference.write_bytes(saved[-1])
        self.command("--uninstall", *layout)
        self.assertEqual(self.memory.read_bytes(), self.original)

    def test_bound_manifest_migration_single_root(self):
        self.check_bound_manifest_migration()

    def test_bound_manifest_migration_split(self):
        self.check_bound_manifest_migration(*self.split_layout())

    def test_split_separate_metadata_root_and_sibling_protection(self):
        layout = self.split_layout()
        self.target = self.home / "private metadata"
        self.target.mkdir()
        legacy = self.skills.parent / "skills/codex_advisor"
        legacy.mkdir(parents=True)
        (legacy / "SKILL.md").write_text("existing manual advisor")
        self.command(*layout, "--apply", code=3)
        legacy.rename(self.home / "old-skill")
        alias = self.home / "alias"
        alias.symlink_to(self.skills)
        self.command("--apply", "--skills-dir", alias, "--memory-file", self.memory, code=3)
        self.command(*layout, "--apply", "--preset", "full")
        self.assertTrue((self.target / ".muse-chatgpt-bridge/manifest.json").exists())
        self.assertFalse((self.skills.parent / ".muse-chatgpt-bridge").exists())
        self.worker()
        self.command(*layout, "--doctor")
        self.command(*layout, "--uninstall")
        self.assertEqual(self.memory.read_bytes(), self.original)
