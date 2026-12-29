"""Drive the installed helper as Muse would. The only CLI is a private offline fixture."""
import copy
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import textwrap
import unittest

import test_install
from test_bridge import limits


def fact(value="Order seeds", key="projects.garden.next_step", source="user"):
    return dict(key=key, value=value, source=source, status="active" if value else "tombstone",
                updated="2026-01-15T12:00:00+00:00")


def line(item):
    return "| {key} | {value} | {status} | {source} | {updated} |".format(**item)


class Memory(unittest.TestCase):
    def setUp(self):
        self.host = test_install.Installer()
        self.host.setUp()
        self.addCleanup(self.host.doCleanups)
        self.host.cli = self.host.home / "offline"
        script = Path(__file__).with_name("fake_codex.py").read_text()
        # Installer probes intentionally use a throwaway HOME, distinct from runtime.
        script = ("import sys, os\nfrom pathlib import Path\n"
                  "if Path(os.environ['HOME']) != Path(__file__).resolve().parent:\n"
                  + textwrap.indent(test_install.FAKE, "    ") + "\n    sys.exit(0)\n" + script)
        self.host.executable(self.host.cli, script)
        self.host.command("--apply", "--cli", self.host.cli)
        self.tool = self.host.skills / "shared-memory/memory.py"
        self.path = self.host.state / "shared-memory-cache/memory.local.json"
        self.quota = self.host.home / "quota"
        self.quota.write_text(json.dumps(limits()))
        self.blank = self.call("prepare")["blank_pages"]
        self.ids = {k: "fictional-" + k for k in self.blank}
        self.scope = dict(space_id="sample", pages=self.ids, confirmed=True, private_verified=True)
        self.docs = {}
        for key in ("profile", "preferences", "projects", "life", "travel"):
            table = "\n".join(s for s in self.blank[key].splitlines() if s.startswith("|"))
            self.docs[key] = dict(page_id=self.ids[key], space_id="sample", hash="rev1",
                                  block_id="table-" + key, complete=True, markdown=table)

    def call(self, command, code=0, env=None, **fields):
        p = subprocess.run([sys.executable, "-I", "-B", self.tool, command], cwd=self.host.home,
                           input=json.dumps(fields), capture_output=True, text=True,
                           env=dict(self.host.env, **(env or {})), timeout=20)
        self.assertEqual(p.returncode, code, (command, p.stderr))
        self.assertNotIn("Traceback", p.stderr)
        if code:
            self.assertFalse(p.stdout)
            self.assertNotIn("Order seeds", p.stderr)
        return json.loads(p.stderr if code else p.stdout)

    def start(self, write=False, **args):
        return self.call("begin", mode="manual", approved=True, write_approved=write, **args)["run"]

    def snapshot(self, run):
        return dict(run=run, root=self.ids["root"], space_id="sample",
                    links={k: v for k, v in self.ids.items() if k != "root"}, pages=copy.deepcopy(self.docs))

    def pull(self):
        snap = self.snapshot(self.start())
        self.assertEqual(self.call("compare", **snap)["edits"], [])
        return self.call("finish", **snap)

    def ready(self):
        self.call("connect", **self.scope)
        self.pull()

    def queue(self, *items, **args):
        receipt = self.call("review", items=items, **args)["receipt"]
        return self.call("queue", items=items, approved=True, receipt=receipt, **args)

    def put(self, edit):
        page = self.docs[edit["topic"]]
        self.assertEqual(edit["expected_hash"], page["hash"])
        if edit["old"] is None:
            page["markdown"] += "\n" + edit["new"]
        else:
            self.assertEqual(page["markdown"].count(edit["old"]), 1)
            page["markdown"] = page["markdown"].replace(edit["old"], edit["new"])
        page["hash"] += "x"

    def test_blank_setup_and_opt_in(self):
        self.assertEqual(len(self.blank), 9)
        self.assertNotIn("health", self.blank["root"])
        self.assertIn("travel", self.blank["root"])
        self.assertNotIn("INSERT_LINKS", self.blank["root"])
        self.assertFalse(self.path.exists())
        self.call("prepare", sensitive=["health"], code=2)
        out = self.call("prepare", topics=["life"], sensitive=["health", "finance"], topic_consent=True)
        self.assertEqual(len(out["blank_pages"]), 7)
        self.assertIn("| _topic | health |", out["blank_pages"]["health"])
        self.assertNotIn("travel", out["blank_pages"]["root"])

    def test_connect_consent_scope_and_private_storage(self):
        for override in (dict(confirmed=False), dict(private_verified=False), dict(pages={}),
                         dict(pages=dict(self.ids, test=self.ids["root"]))):
            self.call("connect", code=2, **{**self.scope, **override})
        self.assertFalse(self.path.exists())
        before = json.loads(self.host.config.read_text())
        self.call("connect", **self.scope)
        self.assertFalse(self.call("status")["last_sync"])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        after = json.loads(self.host.config.read_text())
        self.assertFalse(after["shared_memory"]["approve_for_me_consent"])
        self.assertEqual(before["scheduled"], after["scheduled"])
        self.assertEqual(self.host.command("--doctor")["status"], "local_checks_passed")
        self.call("connect", code=2, **dict(self.scope, space_id="second"))
        self.path.unlink()
        self.call("connect", code=2, **self.scope)

    def test_deny_links_and_competing_writer(self):
        self.call("connect", **self.scope)
        fd = os.open(self.path.parent, os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self.call("status", code=1)
        finally:
            os.close(fd)
        self.path.unlink()
        self.path.symlink_to(self.host.config)
        self.call("status", code=2)

    def test_two_source_review_and_stale_consent(self):
        self.call("connect", **self.scope)
        self.call("review", items=[fact()], code=2)
        self.pull()
        old = self.path.read_bytes()
        items = [fact(), fact("Other", source="chatgpt")]
        result = self.call("review", items=items)
        self.assertEqual(list(result["review"].values()), ["disagreement"])
        self.call("queue", items=items, approved=True, receipt=result["receipt"], code=2)
        preview = self.call("review", items=[fact()])
        self.call("queue", items=[fact()], receipt=preview["receipt"], code=2)
        self.assertEqual(old, self.path.read_bytes())
        self.queue(fact("Spring", "travel.trip.dates"))
        self.call("queue", items=[fact()], approved=True, receipt=preview["receipt"], code=2)
        self.assertEqual(self.queue(fact(), fact(source="chatgpt"))["pending_count"], 2)
        self.assertNotIn("Order seeds", json.dumps(self.call("status")))

    def test_sync_both_directions_and_idempotence(self):
        self.ready()
        self.queue(fact())
        key = fact()["key"]
        self.assertTrue(self.call("lookup", key=key)["pending"])
        self.assertEqual(self.pull()["pending_count"], 1)
        run = self.start(True)
        edit, = self.call("compare", **self.snapshot(run))["edits"]
        self.put(edit)
        self.assertEqual(self.call("finish", **self.snapshot(run))["verified"], 1)
        self.call("finish", code=2, **self.snapshot(run))
        self.assertFalse(self.call("lookup", key=key)["pending"])
        self.assertEqual(self.queue(fact())["pending_count"], 0)
        self.docs["projects"]["markdown"] = self.docs["projects"]["markdown"].replace(
            line(fact()), line(fact("Plant basil", source="chatgpt")))
        self.pull()
        self.assertEqual(self.call("lookup", key=key)["record"]["value"], "Plant basil")
        self.queue(fact(""), decided=[key])
        run = self.start(True)
        edit, = self.call("compare", **self.snapshot(run))["edits"]
        self.assertNotIn("Plant basil", edit["new"])
        self.put(edit)
        self.call("finish", **self.snapshot(run))
        self.assertNotIn("Plant basil", self.path.read_text())
        self.assertEqual(self.call("lookup", key=key)["record"]["status"], "tombstone")

    def test_wrong_scope_missing_duplicate_and_partial(self):
        self.ready()
        run = self.start()
        for case in ("space", "root", "block", "duplicate", "incomplete", "topic", "links"):
            snap = self.snapshot(run)
            page = snap["pages"]["projects"]
            if case == "space":
                page["space_id"] = "another"
            if case == "root":
                snap["root"] = "other"
            if case == "block":
                page["hash"] = ""
            if case == "duplicate":
                page["markdown"] += ("\n" + line(fact())) * 2
            if case == "incomplete":
                page["complete"] = False
            if case == "topic":
                del snap["pages"]["profile"]
            if case == "links":
                snap["links"]["travel"] = "other"
            self.call("compare", code=2, **snap)
        self.call("abort", run=run)
        self.queue(fact(), fact("Train", "travel.trip.mode"))
        run = self.start(True)
        edits = self.call("compare", **self.snapshot(run))["edits"]
        self.put(edits[0])
        finished = self.call("finish", **self.snapshot(run))
        self.assertEqual((finished["verified"], finished["unverified"]), (1, 1))
        self.assertFalse(finished["complete"])

    def test_two_editors_conflict_survives_multiple_rounds(self):
        self.ready()
        self.queue(fact())
        self.docs["projects"]["markdown"] += "\n" + line(fact("Pick herbs", source="chatgpt"))
        key = fact()["key"]
        for _ in range(2):
            run = self.start(True)
            response = self.call("compare", **self.snapshot(run))
            self.assertEqual(response["edits"], [])
            self.assertEqual(self.call("finish", **self.snapshot(run))["conflicts"], [key])
        self.assertTrue(self.call("lookup", key=key)["conflict"])
        self.queue(fact(), decided=[key])
        run = self.start(True)
        edit, = self.call("compare", **self.snapshot(run))["edits"]
        self.assertIn("Pick herbs", edit["old"])
        self.put(edit)
        self.assertTrue(self.call("finish", **self.snapshot(run))["complete"])

    def test_bad_readback_keeps_work_reconciles_unknown_commit(self):
        self.ready()
        self.queue(fact())
        run = self.start(True)
        self.call("begin", mode="manual", approved=True, code=2)
        edit, = self.call("compare", **self.snapshot(run))["edits"]
        self.put(edit)
        wrong = self.snapshot(run)
        wrong["pages"]["travel"]["markdown"] += "\n" + line(fact("Bus", "travel.trip.mode"))
        self.call("finish", code=2, **wrong)
        self.assertEqual(self.call("status")["pending_count"], 1)
        self.call("abort", run=run)
        self.assertEqual(self.pull()["pending_count"], 0)

    def test_no_mock_credits_or_denied_sync(self):
        self.ready()
        self.queue(fact())
        old = self.path.read_bytes()
        self.call("begin", mode="manual", approved=True, env={"BRIDGE_TEST_MODE": "1"}, code=2)
        self.quota.write_text(json.dumps(limits(primary=96)))
        self.call("begin", mode="manual", approved=True, code=5)
        self.quota.write_text(json.dumps(limits()))
        with sqlite3.connect(self.host.state / "bridge.sqlite3") as db:
            db.execute("INSERT INTO flags VALUES ('credits')")
        self.call("begin", mode="manual", approved=True, code=5)
        self.assertEqual(self.path.read_bytes(), old)

    def test_scheduling_requires_evidence_and_separate_consent(self):
        self.ready()
        yes = dict(schedule_consent=True, unattended_consent=True)
        self.call("schedule", code=2, **yes)
        self.call("attest", check="fresh_chat", passed=True, code=2)
        for k in ("blind_read", "test_write_readback", "repeat_no_write", "fresh_chat", "stale_rejected"):
            self.call("attest", check=k, passed=True)
        self.call("attest", check="real_correction", passed=True, code=2)
        self.docs["profile"]["markdown"] += "\n" + line(fact("UTC", "profile.zone"))
        self.pull()
        self.call("attest", check="real_correction", passed=True)
        self.call("schedule", code=2, schedule_consent=True)
        plan = self.call("schedule", **yes)
        self.assertFalse(plan["applied_by_helper"])
        self.assertEqual(plan["requested"]["times"], ["00:00", "06:00", "12:00", "18:00"])
        self.assertEqual(plan["requested"]["timezone"], "Europe/Paris")
        self.call("begin", mode="scheduled", private_topic="health", code=2)
        run = self.call("begin", mode="scheduled")["run"]
        self.call("pause")
        self.call("compare", code=2, **self.snapshot(run))
        self.call("abort", run=run)
        self.call("begin", mode="scheduled", code=2)
        self.call("attest", check="stale_rejected", passed=False)
        self.call("schedule", code=2, **yes)

    def test_private_opt_in_is_separate(self):
        self.call("connect", **self.scope)
        self.call("lookup", key="health.item", code=2)
        self.call("begin", mode="manual", approved=True, private_topic="health", code=2)
        self.call("review", items=[fact("A" * 600)], code=2)
        self.call("review", items=[fact("1234 1234 1234 1234")], code=2)

    def test_uninstall_retains_queue(self):
        self.ready()
        self.queue(fact())
        saved = self.path.read_bytes()
        self.host.command("--uninstall")
        self.assertEqual(self.path.read_bytes(), saved)
        self.assertFalse(self.tool.exists())
        self.host.command("--apply")
        self.assertEqual(self.call("status")["pending_count"], 1)

    def test_manual_only_private_round(self):
        opts = dict(sensitive=["health"], topic_consent=True)
        page = self.call("prepare", **opts)["blank_pages"]["health"]
        self.ids["health"] = "private-topic"
        self.call("connect", **self.scope, **opts)
        self.pull()
        self.assertNotIn("health", self.call("status")["last_sync"])
        run = self.start(private_topic="health")
        snap = self.snapshot(run)
        snap["private_topic"] = "health"
        snap["pages"] = {"health": dict(page_id="private-topic", space_id="sample", complete=True,
                                        block_id="row", hash="rev",
                                        markdown="\n".join(s for s in page.splitlines() if s.startswith("|")))}
        self.call("compare", **snap)
        self.call("finish", **snap)
        self.call("lookup", key="health.item", code=2)
        self.assertIsNone(self.call("lookup", key="health.item", private_topic="health")["record"])
        self.assertNotIn("health", self.call("begin", mode="manual", approved=True)["topics"])

    def test_block_unsafe_candidates_without_persisting(self):
        self.ready()
        before = self.path.read_bytes()
        for item in (fact(key="profile.password"), fact("Access token: fictional_example"),
                     fact("Line one\nNew line"), fact("One | two"), fact("![test](image)"),
                     fact("x", key="test.sync.marker")):
            self.call("review", items=[item], code=2)
        self.assertEqual(self.path.read_bytes(), before)
