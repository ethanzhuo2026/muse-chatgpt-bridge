"""Offline regression tests. Run with python3 -B -m unittest discover -s tests."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "modules"
ASK = MOD / "codex-advisor/ask_codex.py"
SCHED = MOD / "scheduled-advisor/scheduled_advisor.py"
QM = MOD / "quota-manager/quota_manager.py"
sys.path.insert(0, str(MOD))


def limits(primary=20, secondary=20, ordinary=True, balance="100", delay=3600):
    now = int(time.time())
    return {"ordinaryUsageAllowed": ordinary, "rateLimitsByLimitId": {"codex": {
        "primary": {"usedPercent": primary, "windowDurationMins": 300, "resetsAt": now + delay},
        "secondary": {"usedPercent": secondary, "windowDurationMins": 10080, "resetsAt": now + 300000},
        "credits": {"balance": balance}, "planType": "plus",
        "rateLimitReachedType": "rate_limit_reached" if primary == 100 or secondary == 100 else None}}}


class Offline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root / "state"
        self.config = self.root / "config.local.json"
        cli = self.root / "offline"
        cli.write_text("#!" + sys.executable + " -B\n" +
                       Path(__file__).with_name("fake_codex.py").read_text())
        cli.chmod(0o700)
        self.env = {"HOME": str(self.root), "TMPDIR": str(self.root),
                    "BRIDGE_HOME": str(self.state), "BRIDGE_STATE_DIR": str(self.state),
                    "BRIDGE_CONFIG": str(self.config), "BRIDGE_CODEX_CLI": str(cli),
                    "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC", "PYTHONUTF8": "1"}
        self.configure()
        self.quota(limits())

    def configure(self, **settings):
        self.config.write_text(json.dumps(settings))

    def quota(self, data):
        (self.root / "quota").write_text(json.dumps(data))

    def actions(self, action):
        path = self.root / "actions"
        lines = path.read_text().splitlines() if path.exists() else []
        return [json.loads(s) for s in lines if json.loads(s)[0] == action]

    def calls(self):
        return [json.loads(line) for line in (self.state / "calls.jsonl").read_text().splitlines()]

    def run_cli(self, script, *args, code=0, question="synthetic private question", **env):
        p = subprocess.run([sys.executable, "-B", str(script), *args], input=question,
                           env={**self.env, **env}, cwd=self.root, text=True,
                           capture_output=True, timeout=30)
        self.assertNotIn("Traceback", p.stderr)
        if code is not None:
            self.assertEqual(p.returncode, code, p.stderr)
        return p

    def ask(self, *args, level="L1", **kw):
        return self.run_cli(ASK, "--level", level, *args, **kw)

    def job(self, event="e", job="watch", *args, **kw):
        return self.run_cli(SCHED, "--job", job, "--event-id", event, *args, **kw)

    def qm(self, *args, **kw):
        return self.run_cli(QM, *args, **kw)

    def queue(self):
        return json.loads(self.qm("queue").stdout)

    def check(self, data, caller, code, *flags):
        sample = self.root / "sample"
        sample.write_text(json.dumps({"account/rateLimits/read": data}))
        p = self.qm("check", "--caller", caller, *flags, code=code,
                    BRIDGE_TEST_MODE="1", QUOTA_MOCK_FILE=str(sample))
        self.assertEqual(json.loads(p.stderr)["allowed"], code == 0)

    def test_quota_boundaries_all_callers(self):
        for caller, floor in (("foreground", 5), ("background-priority", 5),
                              ("background-b1", 30), ("background-b2", 15), ("memory-sync", 15)):
            for left in (50, 30, 29, 15, 14, 5, 4, 0):
                with self.subTest(caller=caller, left=left):
                    self.check(limits(0, 100-left), caller, 0 if left >= floor else 5)
            self.check(limits(100, 10), caller, 0 if caller == "foreground" else 5, "--allow-credits")
            self.check(limits(ordinary=False), caller, 5)
        self.check(limits(97), "foreground", 0, "--allow-credits")
        data = limits()
        del data["rateLimitsByLimitId"]["codex"]["credits"]
        self.check(data, "foreground", 0)
        self.assertFalse(self.actions("app-server"))

    def test_quota_codex_map_identity(self):
        for pool_id in ({}, {"limitId": "codex"}):
            with self.subTest(pool_id=pool_id):
                data = limits()
                data["rateLimitsByLimitId"]["codex"].update(pool_id)
                self.quota(data)
                self.ask()
        self.assertEqual(len(self.actions("exec")), 2)

    def test_quota_identified_fallback(self):
        data = limits()
        data["rateLimits"] = dict(data.pop("rateLimitsByLimitId")["codex"], limitId="codex")
        self.quota(data)
        self.ask()
        self.assertEqual(len(self.actions("exec")), 1)

    def test_quota_consistent_codex_summary_ignores_metadata(self):
        data = limits()
        pool = data["rateLimitsByLimitId"]["codex"]
        pool["limitId"] = "codex"
        data["rateLimits"] = dict(pool, planType="different-display-name", credits=None,
                                  primary=dict(pool["primary"], resetsAt=pool["primary"]["resetsAt"] + 1))
        self.quota(data)
        self.ask()
        self.assertEqual(self.calls()[0]["credits_before"], "100")

    def test_quota_other_product_summary_can_coexist(self):
        data = limits()
        data["rateLimits"] = dict(limits(100)["rateLimitsByLimitId"]["codex"], limitId="other")
        self.quota(data)
        self.job()
        self.assertEqual(len(self.actions("exec")), 1)
        self.assertEqual(self.calls()[0]["min_remaining_pct"], 80)

    def assert_invalid_quota(self, data):
        self.quota(data)
        p = self.ask("--initiator", "user", "--allow-credits", code=5)
        self.assertEqual(json.loads(p.stderr)["quota_check"], "invalid_or_unavailable_quota")
        self.assertFalse(self.actions("exec"))

    def test_quota_invalid_pool_identity_even_with_credits(self):
        for label in ({}, {"limitId": "other"}, {"limitId": None}):
            with self.subTest(fallback=label):
                data = limits()
                data["rateLimits"] = dict(data.pop("rateLimitsByLimitId")["codex"], **label)
                self.assert_invalid_quota(data)
        for key, label in (("codex", "other"), ("codex", None), ("other", "codex")):
            with self.subTest(key=key, label=label):
                data = limits()
                pool = data["rateLimitsByLimitId"]["codex"]
                data["rateLimitsByLimitId"][key] = dict(pool, limitId=label)
                data["rateLimits"] = dict(pool, limitId="codex")
                self.assert_invalid_quota(data)

    def test_quota_spend_control_cannot_be_overridden(self):
        data = limits()
        data["rateLimitsByLimitId"]["codex"]["spendControlReached"] = True
        self.quota(data)
        self.ask("--initiator", "user", "--allow-credits", code=5)
        self.assertFalse(self.actions("exec"))

    def test_quota_codex_conflicts_even_with_credits(self):
        for field in ("primary", "secondary", "rateLimitReachedType", "spendControlReached"):
            with self.subTest(field=field):
                data = limits()
                pool = data["rateLimitsByLimitId"]["codex"]
                pool.update(limitId="codex", spendControlReached=False)
                summary = data["rateLimits"] = pool.copy()
                if field in ("primary", "secondary"):
                    summary[field] = dict(pool[field], usedPercent=100)
                elif field == "rateLimitReachedType":
                    summary[field] = "rate_limit_reached"
                else:
                    summary[field] = True
                self.assert_invalid_quota(data)

    def test_malformed_snapshot_rejected(self):
        for data in ({}, limits(ordinary="false"), limits(ordinary=0), limits(-1),
                     limits(101), limits(None), limits(secondary=None), limits(True),
                     limits(secondary=float("nan")), limits(secondary="100"), limits(delay=-10)):
            with self.subTest(data=data):
                self.check(data, "foreground", 5, "--allow-credits")
        self.quota({})
        self.qm("status", code=1)
        self.ask(code=5)
        self.assertFalse(self.actions("exec"))

    def test_single_preflight_and_credits_alert(self):
        (self.root / "next").write_text(json.dumps(limits(100, 0, False, "97")))
        p = self.job()
        self.assertEqual(len(self.actions("app-server")), 2)
        self.assertEqual(self.calls()[0]["credits_delta"], -3)
        self.assertEqual(json.loads(p.stderr)["credits_delta"], -3)
        self.quota(limits())
        self.job("two", code=5)
        self.assertEqual(len(self.actions("exec")), 1)
        self.qm("acknowledge-credits")
        self.job("two")

    def test_test_mode_cannot_start_cli(self):
        sample = self.root / "mock"
        sample.write_text(json.dumps({"account/rateLimits/read": limits()}))
        for env in ({"BRIDGE_TEST_MODE": "1"}, {"QUOTA_MOCK_FILE": str(sample)},
                    {"BRIDGE_TEST_MODE": "1", "QUOTA_MOCK_FILE": str(sample)}):
            self.ask(code=2, **env)
            self.job(code=2, **env)
        self.qm("status", BRIDGE_TEST_MODE="1", code=2)
        self.qm("status", QUOTA_MOCK_FILE=str(sample), code=2)
        self.ask("--mock", code=2)
        self.ask("--mock", BRIDGE_TEST_MODE="1")
        for _ in range(2):
            self.job("e", "watch", "--mock", BRIDGE_TEST_MODE="1")
        self.assertFalse((self.root / "actions").exists())
        self.job()

    def test_foreground_gates(self):
        self.ask(level="L3", code=4)
        self.ask("--initiator", "user", level="L3", code=4)
        self.ask("--user-requested-xhigh", level="L3", code=4)
        self.ask("--initiator", "auto", "--user-requested-xhigh", level="L3", code=4)
        self.assertFalse((self.root / "actions").exists())
        self.ask("--initiator", "user", "--user-requested-xhigh", level="L3")
        self.ask("--caller", "background-priority", level="L3", code=2)
        self.ask("--initiator", "background", "--allow-credits", code=2)
        self.ask("--skip-quota-check", code=2, BRIDGE_ALLOW_SKIP_QUOTA="1")
        self.ask(question="", code=2)
        self.ask(BRIDGE_ADVISOR_ACTIVE="1", code=3)
        self.ask("--mode", "review", level="L2")
        self.assertEqual(len(self.actions("exec")), 2)

    def test_foreground_xhigh_does_not_authorize_credits(self):
        self.quota(limits(100))
        self.ask("--initiator", "user", "--user-requested-xhigh", level="L3", code=5)
        self.assertFalse(self.calls()[0]["credits_authorized"])
        self.assertFalse(self.actions("exec"))

    def test_job_and_effort_gates(self):
        self.configure(scheduled={"jobs": {"check": {"class": "B0"},
                                          "report": {"class": "B2", "pool": "standard",
                                                     "levels": {"major": "L3"}}}})
        self.job(job="check", code=4)
        self.job("x", "watch", "--level", "L3", code=4)
        self.job("y", "report", "--event-type", "major", code=4)
        self.job(question="", code=2)
        self.configure(models={"L1": {"effort": "xhigh"}})
        self.job(code=2)
        self.assertFalse(self.actions("exec"))

    def test_answer_integrity_and_audit_privacy(self):
        answer = "hello\nmodel: private\nreasoning effort: private\ncodex\ntokens used\nprivate tail"
        (self.root / "answer").write_text(answer)
        p = self.ask("--mode", "direct")
        self.assertEqual(p.stdout, answer + "\n")
        row = self.calls()[0]
        self.assertEqual(row["tokens"], 1200)
        self.assertNotIn("private", json.dumps(row) + p.stderr + str(self.actions("exec")))
        self.assertIn("--json", self.actions("exec")[0])
        self.assertIn("read-only", self.actions("exec")[0])
        self.assertNotIn("failure", self.ask(question="failure", code=1).stderr)
        self.ask(question="invalid", code=1)

    def test_timeout_has_postcheck(self):
        self.ask("--timeout", "1", question="timeout", code=1)
        self.assertEqual(self.calls()[-1]["credits_after"], "100")
        self.assertEqual(len(self.actions("app-server")), 2)

    def test_unknown_b1_monthly_cap(self):
        self.configure(scheduled={"pools": {"b1": {"monthly_cap": 1}}})
        self.job("a")
        self.job("b", code=4)
        self.job("c", "other", code=4)
        self.assertEqual(len(self.actions("exec")), 1)

    def test_recorded_pool_and_daily_exemption(self):
        def jobs(pool):
            return {"jobs": {"a": {"class": "B2", "pool": pool},
                             "b": {"class": "B2", "pool": "priority"},
                             "c": {"class": "B2", "pool": "standard"}},
                    "pools": {"priority": {"monthly_cap": 1}, "standard": {"monthly_cap": 1}},
                    "daily_cap_excluding_priority": 1}
        self.configure(scheduled=jobs("priority"))
        self.job("1", "a")
        self.configure(scheduled=jobs("standard"))
        self.job("2", "b", code=4)
        self.job("3", "c")
        self.job("4", "other", code=4)
        self.configure(scheduled={**jobs("standard"), "daily_cap_excluding_priority": 5})
        self.job("5", "a", code=4)
        self.assertEqual([r["pool"] for r in self.calls()], ["priority", "standard"])

    def test_monthly_total_and_token_crossing(self):
        self.configure(scheduled={"monthly_total_cap": 1, "monthly_token_soft_warn": 1000,
                                  "jobs": {"p": {"class": "B2", "pool": "priority"}}})
        self.assertTrue(json.loads(self.job().stderr)["token_soft_warn"])
        self.job("new", "p", code=4)

    def test_concurrent_success_dedupe(self):
        with ThreadPoolExecutor(4) as ex:
            rc = list(ex.map(lambda _: self.job(code=None).returncode, range(4)))
        self.assertEqual(sorted(rc), [0, 4, 4, 4])
        self.assertEqual(len(self.actions("exec")), 1)

    def test_concurrent_daily_budget_and_append_only_audit(self):
        def call(i):
            return self.ask().returncode if i % 2 else self.job(str(i), code=None).returncode
        with ThreadPoolExecutor(8) as ex:
            rc = list(ex.map(call, range(12)))
        self.assertEqual(sorted(rc), [0]*8 + [4]*4)
        self.assertEqual(len({r["task_id"] for r in self.calls()}), 8)
        self.assertEqual(sum(r["initiator"] == "background" for r in self.calls()), 2)
        self.assertEqual(len(self.actions("exec")), 8)

    def test_timezone_month_and_dst(self):
        from bridge_common import period_start
        z = ZoneInfo("Pacific/Kiritimati")
        t = datetime.fromisoformat("2026-02-01T00:10:00+00:00")
        day, month = period_start(t, z)
        self.assertEqual(day, month)
        self.assertLess(day, datetime.fromisoformat("2026-01-31T23:50:00+00:00").timestamp())
        for when, midnight in (("2026-03-08T18:00:00+00:00", "2026-03-08T05:00:00+00:00"),
                               ("2026-11-01T18:00:00+00:00", "2026-11-01T04:00:00+00:00")):
            day, _ = period_start(datetime.fromisoformat(when), ZoneInfo("America/New_York"))
            self.assertEqual(day, datetime.fromisoformat(midnight).timestamp())

    def reports(self):
        self.configure(scheduled={"xhigh_allowlist": ["report"],
                                  "jobs": {"report": {"class": "B2", "pool": "priority",
                                                      "deferrable": True, "task_type": "research-report",
                                                      "levels": {"major": "L3"}}}})

    def due(self):
        with sqlite3.connect(self.state / "bridge.sqlite3") as db:
            db.execute("UPDATE deferred SET expected_resume_ts = 1")

    def test_defer_resume_lifecycle(self):
        self.reports()
        self.job("wrong", "report", "--level", "L3", code=4)
        self.quota(limits(100, 90))
        for _ in range(2):
            p = self.job("evt", "report", "--event-type", "major", code=6,
                         question="---\nprivate recovery prompt")
            self.assertNotIn("private", p.stderr)
        rows = self.queue()
        self.assertEqual(len(rows), 1)
        self.assertLess(rows[0]["expected_resume_ts"] - time.time(), 4000)
        self.assertFalse(self.actions("exec"))
        self.due()
        self.quota(limits())
        for _ in range(2):
            self.assertEqual(json.loads(self.qm("resume-check").stdout)[0]["action"], "ready_to_resume")
        self.quota(limits(100))
        self.job("evt", "report", code=6)
        self.assertEqual(len(self.queue()), 1)
        self.due()
        self.quota(limits())
        self.qm("resume-check")
        self.job("evt", "report", question="fresh facts")
        self.assertEqual(self.queue()[0]["status"], "completed")
        self.assertEqual(self.calls()[-1]["level"], "L3")
        self.job("evt", "report", code=4)
        self.assertEqual(len(self.actions("exec")), 1)
        for f in self.state.iterdir():
            if f.is_file():
                self.assertNotIn(b"private recovery prompt", f.read_bytes())
                self.assertEqual(f.stat().st_mode & 0o077, 0)
        self.assertEqual(self.state.stat().st_mode & 0o077, 0)

    def test_credits_pause_preserves_ready_event_until_acknowledged(self):
        self.reports()
        self.quota(limits(100))
        self.job("evt", "report", "--event-type", "major", code=6)
        self.due()
        self.quota(limits())
        self.assertEqual(json.loads(self.qm("resume-check").stdout)[0]["action"], "ready_to_resume")
        before = self.queue()
        (self.root / "next").write_text(json.dumps(limits(balance="99")))
        self.job("other")
        self.assertTrue(self.calls()[-1]["automatic_calls_paused"])
        queries = len(self.actions("app-server"))
        paused = json.loads(self.qm("resume-check").stdout)
        self.assertEqual([r["action"] for r in paused], ["credits_review_required"])
        # A worker may have seen ready_to_resume just before the pause was set.
        self.job("evt", "report", code=5)
        self.assertEqual(self.queue(), before)
        self.assertEqual(len(self.actions("app-server")), queries)

        self.qm("acknowledge-credits")
        ready = json.loads(self.qm("resume-check").stdout)[0]
        self.assertEqual((ready["action"], ready["level"], ready["event_type"]),
                         ("ready_to_resume", "L3", "major"))
        self.job("evt", "report", question="refreshed evidence")
        self.assertEqual(len(self.actions("app-server")), queries + 2)
        self.assertEqual(self.calls()[-1]["level"], "L3")
        self.assertEqual(self.calls()[-1]["event_type"], "major")
        self.assertEqual(self.queue()[0]["status"], "completed")
        self.assertEqual(json.loads(self.qm("resume-check").stdout), [])
        self.job("evt", "report", code=4)
        self.assertEqual(len(self.actions("exec")), 2)  # Other job plus one recovery.

    def test_concurrent_queue_and_notifications(self):
        self.quota(limits(100, 100))
        def defer(i):
            return json.loads(self.qm("defer", "--job", "report", "--event-id", str(i % 4),
                                      "--task-type", "research-report").stdout)
        with ThreadPoolExecutor(8) as ex:
            items = list(ex.map(defer, range(12)))
        self.assertEqual(sum(bool(r["entry"]["notify_user"]) for r in items), 4)
        self.assertEqual(len(self.queue()), 4)
        self.assertFalse(any(r["notify_user"] for r in json.loads(self.qm("resume-check").stdout)))
        self.qm("queue-set", "--job", "report", "--event-id", "0", "--status", "cancelled")
        self.assertEqual(sum(r["status"] == "cancelled" for r in self.queue()), 1)
        denied = self.qm("defer", "--job", "a", "--event-id", "b", "--task-type", "ad")
        self.assertFalse(json.loads(denied.stdout)["deferred"])

    def test_outage_is_safe_and_recoverable(self):
        self.reports()
        self.quota("offline")
        self.job(job="report", code=6)
        self.assertEqual(len(self.queue()), 1)
        self.job(job="ordinary", code=5)
        self.assertFalse(self.actions("exec"))

    def test_unknown_outcome_requires_resolution(self):
        self.job(question="invalid", code=1)
        self.job(code=4)
        self.assertEqual(len(self.actions("exec")), 1)
        self.qm("resolve-event", "--job", "watch", "--event-id", "e", "--outcome", "retry")
        self.job()

    def test_configuration_errors_fail_closed(self):
        self.configure(background_monthly_cap=0)
        self.job(code=2)
        self.configure(quota={"thresholds": {"minimal": -1}})
        self.ask(code=2)
        self.config.unlink()
        self.job(code=2)
        self.assertFalse(self.actions("exec"))

    def test_enabled_memory_requires_nonblank_string_ids(self):
        for key in ("space_id", "root", "topic"):
            for invalid in ("", " \t\n", True, 42, None, [], {}):
                with self.subTest(key=key, invalid=invalid):
                    mem = {"enabled": True, "space_id": "sample-space",
                           "pages": {"root": "sample-root", "topic": "sample-topic"}}
                    target = mem if key == "space_id" else mem["pages"]
                    target[key] = invalid
                    self.configure(shared_memory=mem)
                    self.qm("doctor", code=2)
        self.configure(shared_memory={"enabled": True, "space_id": "sample", "pages": {"topic": "x"}})
        self.qm("doctor", code=2)
        self.assertFalse((self.root / "actions").exists())

    def test_enabled_memory_accepts_opaque_strings_locally(self):
        self.configure(shared_memory={"enabled": True, "space_id": "synthetic space",
                                      "pages": {"root": "test/root", "topic": "test topic #1"}})
        result = self.qm("doctor")
        self.assertNotIn("test/root", result.stdout + result.stderr)
        self.assertFalse(self.actions("app-server"))
        self.assertFalse(self.actions("exec"))

    def test_example_and_doctor(self):
        example = json.loads((ROOT / "templates/config.example.json").read_text())
        self.assertEqual(example["scheduled"]["xhigh_allowlist"], [])
        self.assertFalse(example["shared_memory"]["enabled"])
        self.configure(**example)
        self.qm("doctor")
        self.assertFalse(self.actions("app-server"))
        self.assertFalse(self.actions("exec"))


    def test_cost_consent_and_unknown_data(self):
        self.quota(limits(100))
        self.ask("--allow-credits", code=2)
        self.ask("--initiator", "user", code=5)
        self.ask("--initiator", "user", "--allow-credits")
        self.assertEqual(len(self.actions("exec")), 1)
        self.assertTrue(self.calls()[-1]["credits_authorized"])
        self.quota(limits(ordinary="false"))
        self.ask("--initiator", "user", "--allow-credits", code=5)
        self.assertEqual(len(self.actions("exec")), 1)

    def test_untrusted_metadata_and_partial_response(self):
        self.ask("--category", "private-label", "--trigger", "private-hint")
        self.assertNotIn("private", json.dumps(self.calls()))
        for field, value in (("rateLimitReachedType", "unknown_limit"), ("credits", False),
                             ("credits", {"balance": "nan"}), ("credits", {"balance": "-7"})):
            data = limits()
            data["rateLimitsByLimitId"]["codex"][field] = value
            self.quota(data)
            self.ask(code=5)
        self.assertEqual(len(self.actions("exec")), 1)

    def test_missing_preflight_and_rpc_error(self):
        self.quota(limits(ordinary=False))
        self.ask(code=5)
        self.assertEqual(len(self.actions("app-server")), 1)
        self.assertFalse(self.actions("exec"))
        sample = self.root / "fixture"
        sample.write_text('{"_timeout": true}')
        self.qm("check", "--caller", "foreground", BRIDGE_TEST_MODE="1",
                QUOTA_MOCK_FILE=str(sample), code=5)
        self.assertEqual(len(self.actions("app-server")), 1)

    def test_fixed_clock_spending_in_configured_month(self):
        from unittest.mock import patch
        import bridge_state
        from bridge_common import DEFAULTS
        import copy
        cfg = copy.deepcopy(DEFAULTS)
        cfg["zone"] = ZoneInfo("Pacific/Kiritimati")
        cfg["state_dir"] = self.state
        cfg["scheduled"]["monthly_total_cap"] = 1
        store = bridge_state.Store(cfg)
        self.addCleanup(store.db.close)
        with patch.object(bridge_state, "datetime") as clock:
            clock.now.return_value = datetime.fromisoformat("2026-01-31T23:50:00+00:00")
            store.reserve(dict(job="watch", pool="b1", event_id="a", task_id="a"), None)
            clock.now.return_value = datetime.fromisoformat("2026-02-01T00:10:00+00:00")
            with self.assertRaisesRegex(bridge_state.BridgeError, "monthly budget"):
                store.reserve(dict(job="watch", pool="b1", event_id="b", task_id="b"), None)
            clock.now.return_value = datetime.fromisoformat("2026-03-01T00:10:00+00:00")
            store.reserve(dict(job="watch", pool="b1", event_id="b", task_id="b"), None)

    def test_restart_with_unfinished_and_completed_attempts(self):
        self.job("one")
        audit = self.state / "calls.jsonl"
        audit.write_bytes(b"interrupted diagnostic line\n")
        self.job("one", code=4)
        with sqlite3.connect(self.state / "bridge.sqlite3") as db:
            db.execute("INSERT INTO attempts VALUES(?,?,?,?,?,'pending',NULL)",
                       ("interrupted-task", "watch", "two", "b1", time.time()))
        self.job("two", code=4)
        self.assertEqual(json.loads(self.qm("unresolved").stdout)[0]["event_id"], "two")
        self.qm("resolve-event", "--job", "watch", "--event-id", "two", "--outcome", "completed")
        self.job("two", code=4)
        self.assertEqual(len(self.actions("exec")), 1)

    def test_parallel_resumers_and_repeated_notify(self):
        self.reports()
        self.quota(limits(100, 100))
        self.job("evt", "report", code=6)
        self.due()
        p = self.qm("resume-check")
        self.assertFalse(json.loads(p.stdout)[0]["notify_user"])
        self.due()
        self.quota(limits())
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda _: self.qm("resume-check"), range(4)))
            results = list(ex.map(lambda _: self.job("evt", "report", code=None).returncode, range(4)))
        self.assertEqual(sorted(results), [0, 4, 4, 4])
        self.assertEqual(len(self.queue()), 1)
        self.assertEqual(self.queue()[0]["status"], "completed")

    def test_existing_state_and_unsafe_permissions(self):
        self.state.mkdir(mode=0o700)
        self.state.chmod(0o755)
        self.ask(code=1)
        self.state.chmod(0o700)
        (self.state / "deferred-queue.jsonl").write_text("{}")
        self.job(code=1)
        self.assertFalse(self.actions("exec"))

    def test_deleted_ledger_does_not_reset_budgets(self):
        self.job()
        (self.state / "bridge.sqlite3").write_bytes(b"")
        self.job(code=1)
        self.assertEqual(len(self.actions("exec")), 1)

    def test_flat_preset_install_and_cli_checks(self):
        import shutil
        skills = self.root / "skills"
        skills.mkdir()
        for path in (MOD / "bridge_common.py", MOD / "bridge_state.py"):
            shutil.copy(path, skills)
        for script in (QM, ASK, SCHED):
            dest = skills / script.parent.name
            dest.mkdir()
            shutil.copy(script, dest)
            installed = dest / script.name
            if script == QM:
                self.run_cli(installed, "status")
            elif script == ASK:
                self.run_cli(installed, "--level", "L1")
            else:
                self.run_cli(installed, "--job", "watch", "--event-id", "e")
        self.assertEqual(len(self.actions("exec")), 2)
        self.configure(codex={"cli_version": "0.0.0"})
        self.qm("doctor", code=1)
        self.ask(code=1)
        self.ask(BRIDGE_CODEX_CLI="./offline", code=2)
        self.ask(BRIDGE_CODEX_CLI=str(self.root / "absent"), code=1)
        self.assertEqual(len(self.actions("exec")), 2)

    def test_tier_policy_changes_on_resume(self):
        self.reports()
        self.quota(limits(100))
        self.job("evt", "report", "--event-type", "major", code=6)
        self.due()
        self.quota(limits())
        self.qm("resume-check")
        self.configure(scheduled={"jobs": {"report": {"class": "B2", "pool": "priority"}}})
        self.job("evt", "report", code=4)
        self.assertFalse(self.actions("exec"))

    def test_consistent_private_cli_context_and_usage(self):
        result = self.qm("status", "--usage", OPENAI_API_KEY="unused-test-value")
        data = json.loads(result.stdout)
        self.assertEqual(data["usage"]["lifetimeTokens"], 1234)
        self.assertEqual(data["daily"][0]["tokens"], 42)
        self.ask(CODEX_API_KEY="unused-test-value")
        self.assertEqual(len(self.actions("exec")), 1)

    def test_reconciliation_outage_requires_review(self):
        (self.root / "next").write_text(json.dumps("offline"))
        self.job()
        self.assertTrue(self.calls()[0]["automatic_calls_paused"])
        self.quota(limits())
        self.ask(code=5)
        self.assertEqual(len(self.actions("exec")), 1)

    def test_no_default_xhigh_and_nondeferrable_jobs(self):
        self.configure(**json.loads((ROOT / "templates/config.example.json").read_text()))
        self.job("e", "example-research-report", "--level", "L3", "--event-type", "major_event", code=4)
        self.job("e", "example-version-check", code=4)
        self.quota(limits(100))
        self.job("e", "example-price-watch", code=5)
        self.assertEqual(self.queue(), [])
        self.assertFalse(self.actions("exec"))

    def test_utc_without_timezone_database(self):
        self.job(PYTHONTZPATH="")
        self.job("other", BRIDGE_TIMEZONE="No/Such_Zone", code=2)
        self.assertEqual(len(self.actions("exec")), 1)

    def test_unknown_missing_and_malformed_config(self):
        for text in ('{"timezone":"UTC","timezone":"UTC"}', '{"scheduled":{"jobs":{"x":{}}}}',
                     '{"scheduled":{"pools":{"b1":{"jobs":["x"]}}}}', '{"bad"', 'null'):
            self.config.write_text(text)
            self.job(code=2)
        self.assertFalse((self.root / "actions").exists())

    def test_ambiguous_quota_json_cannot_authorize(self):
        sample = self.root / "fixture"
        sample.write_text('{"account/rateLimits/read":{"ordinaryUsageAllowed":false,' +
                          json.dumps(limits())[1:] + '}')
        self.qm("check", "--caller", "foreground", code=5,
                BRIDGE_TEST_MODE="1", QUOTA_MOCK_FILE=str(sample))
        self.assertFalse((self.root / "actions").exists())

    def test_defaults_in_clean_quota_only_install(self):
        import shutil
        skills = self.root / "skills"
        (skills / "quota-manager").mkdir(parents=True)
        for path in (MOD / "bridge_common.py", MOD / "bridge_state.py"):
            shutil.copy(path, skills)
        quota = skills / "quota-manager" / QM.name
        shutil.copy(QM, quota)
        self.config.unlink()
        self.env.pop("BRIDGE_CONFIG")
        report = json.loads(self.run_cli(quota, "doctor").stdout)
        self.assertTrue(report["quota"])
        self.assertFalse(report["advisor"] or report["scheduler"])
        self.run_cli(quota, "check", "--caller", "foreground")
        self.assertFalse(self.actions("exec"))

    def test_legacy_context_flag_never_echoes_its_value(self):
        p = self.qm("defer", "--job", "report", "--event-id", "evt",
                    "--task-type", "research-report", "--context", "synthetic-private", code=2)
        self.assertNotIn("synthetic-private", p.stdout + p.stderr)
        self.assertFalse(self.actions("app-server"))

if __name__ == "__main__":
    unittest.main()
