"""Private transactional accounting, recovery and append-only audit."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
import sqlite3
import time

from bridge_common import BridgeError, period_start, private_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    task_id TEXT PRIMARY KEY, job TEXT NOT NULL, event_id TEXT NOT NULL,
    pool TEXT NOT NULL, started REAL NOT NULL, status TEXT NOT NULL, tokens INTEGER
);
CREATE UNIQUE INDEX IF NOT EXISTS live_event ON attempts(job,event_id) WHERE status != 'failed';
CREATE TABLE IF NOT EXISTS deferred (
    job_id TEXT, event_id TEXT, task_type TEXT, level TEXT, event_type TEXT, caller TEXT,
    deferred_at REAL, expected_resume_ts REAL, retry_count INTEGER, notified INTEGER,
    status TEXT, PRIMARY KEY(job_id,event_id)
);
CREATE TABLE IF NOT EXISTS flags (name TEXT PRIMARY KEY);
"""


class Store:
    def __init__(self, cfg):
        self.cfg = cfg
        state = private_dir(cfg["state_dir"])
        self.audit = state / "calls.jsonl"
        path = state / "bridge.sqlite3"
        for item in (path, self.audit):
            if item.is_symlink() or (item.exists() and (not item.is_file() or item.stat().st_mode & 0o077)):
                raise BridgeError("unsafe state file permissions", 1)
        if any((state / f).exists() for f in ("scheduled-events.jsonl", "deferred-queue.jsonl")):
            raise BridgeError("legacy state needs manual reconciliation before startup", 1)
        os.close(os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600))
        self.db = sqlite3.connect(path, timeout=15, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        with self.transaction() as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not tables and not self.audit.exists():
                for statement in SCHEMA.split(";"):
                    if statement.strip():
                        db.execute(statement)
            elif (not {"attempts", "deferred", "flags"}.issubset(tables)
                  or not db.execute("SELECT 1 FROM sqlite_master WHERE type='index' "
                                    "AND name='live_event'").fetchone()):
                raise BridgeError("incomplete accounting database, reconcile before continuing", 1)

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        with self.db:
            yield self.db

    def paused(self):
        return bool(self.db.execute("SELECT 1 FROM flags WHERE name='credits'").fetchone())

    def row(self, job, event):
        return self.db.execute("SELECT * FROM deferred WHERE job_id=? AND event_id=?",
                               (job, event)).fetchone()

    def reserve(self, entry, prior):
        """Serialize admission only. Never hold a transaction across inference."""
        s = self.cfg["scheduled"]
        job, event, pool = (entry[k] for k in ("job", "event_id", "pool"))
        with self.transaction() as db:
            if self.row(job, event) != prior:
                raise BridgeError("queue changed, recheck event", 4)
            if prior and prior["status"] != "ready":
                raise BridgeError("event is not ready", 4)
            if prior and self.paused():
                raise BridgeError("credits_review_required", 5)
            now = datetime.now(timezone.utc)
            day, month = period_start(now, self.cfg["zone"])
            total, used, daily = db.execute("""
                SELECT count(*), count(*) FILTER (WHERE pool=?),
                       count(*) FILTER (WHERE pool!='priority' AND started>=?)
                FROM attempts WHERE started>=? AND status!='failed'
                """, (pool, day, month)).fetchone()
            if total >= s["monthly_total_cap"]:
                raise BridgeError("monthly budget exhausted", 4)
            if used >= s["pools"][pool]["monthly_cap"]:
                raise BridgeError("monthly pool exhausted", 4)
            if pool != "priority" and daily >= s["daily_cap_excluding_priority"]:
                raise BridgeError("daily budget exhausted", 4)
            try:
                db.execute("INSERT INTO attempts VALUES(?,?,?,?,?,'pending',NULL)",
                           (entry["task_id"], job, event, pool, now.timestamp()))
            except sqlite3.IntegrityError as exc:
                raise BridgeError("duplicate or unresolved event", 4) from exc
            entry["time"] = now.isoformat()
            if prior:
                db.execute("UPDATE deferred SET status='running' WHERE job_id=? AND event_id=?",
                           (job, event))

    def finish(self, entry, status, deferred=None):
        """Finalize reservations and queue together. Unknown execution holds its slot."""
        with self.transaction() as db:
            unexpected_drop = entry.get("credits_delta", 0) < 0 and not entry["credits_authorized"]
            if unexpected_drop or entry.get("reconciliation_failed"):
                db.execute("INSERT OR IGNORE INTO flags VALUES('credits')")
                entry["automatic_calls_paused"] = True
            if entry["initiator"] == "background":
                tokens = entry["tokens"] if type(entry["tokens"]) is int else None
                changed = db.execute("UPDATE attempts SET status=?, tokens=? "
                                     "WHERE task_id=? AND status='pending'",
                                     (status, tokens, entry["task_id"]))
                if not changed.rowcount:
                    raise BridgeError("reservation no longer pending", 1)
                if deferred:
                    entry["quota_deferred"] = self.defer(**deferred)
                else:
                    state = {"success": "completed", "failed": "ready", "uncertain": "uncertain"}[status]
                    db.execute("UPDATE deferred SET status=? WHERE job_id=? AND event_id=?",
                               (state, entry["job"], entry["event_id"]))
                if status == "success":
                    zone = self.cfg["zone"]
                    _, month = period_start(datetime.fromisoformat(entry["time"]), zone)
                    # A call can finish after another worker has started in a new local month.
                    start = datetime.fromtimestamp(month, zone)
                    end = start.replace(year=start.year + (start.month == 12),
                                        month=start.month % 12 + 1).timestamp()
                    used = db.execute("SELECT coalesce(sum(tokens),0) FROM attempts "
                                      "WHERE started>=? AND started<? AND status='success'",
                                      (month, end)).fetchone()[0]
                    warn = self.cfg["scheduled"]["monthly_token_soft_warn"]
                    entry["token_soft_warn"] = used - (tokens or 0) < warn <= used
                    entry["month_tokens_known"] = used
        # Accounting is durable even if the diagnostic append fails. Never rewrite old lines.
        data = (json.dumps(entry, allow_nan=False) + "\n").encode()
        with self.transaction():
            fd = os.open(self.audit, os.O_CREAT | os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            try:
                if os.write(fd, data) != len(data):
                    raise BridgeError("short audit write", 1)
                os.fsync(fd)
            finally:
                os.close(fd)

    def describe(self, row, notify=False):
        item = dict(row)
        item.pop("notified")
        item["notify_user"] = notify
        item["expected_resume_at"] = datetime.fromtimestamp(
            row["expected_resume_ts"], self.cfg["zone"]).isoformat()
        return item

    def defer(self, job, event, task_type, level, event_type, caller, resume, *, internal=True):
        """Called inside a write transaction. Keep one row and one notification per event."""
        if task_type not in self.cfg["quota"]["deferrable_task_types"]:
            return {"deferred": False}
        prior = self.row(job, event)
        if prior and not internal:
            return {"deferred": prior["status"] in ("waiting", "ready"), "duplicate": True,
                    "entry": self.describe(prior)}
        if not internal and self.db.execute("SELECT 1 FROM attempts WHERE job=? AND event_id=? "
                                            "AND status!='failed'", (job, event)).fetchone():
            return {"deferred": False}
        since = prior["deferred_at"] if prior else time.time()
        already = prior and prior["notified"]
        notify = not already and resume - since > self.cfg["quota"]["notify_wait_hours"] * 3600
        self.db.execute("""
            INSERT INTO deferred VALUES(?,?,?,?,?,?,?,?,0,?,'waiting')
            ON CONFLICT(job_id,event_id) DO UPDATE SET status='waiting',
            expected_resume_ts=excluded.expected_resume_ts, notified=excluded.notified,
            retry_count=retry_count+1, caller=excluded.caller
            """, (job, event, task_type, level, event_type, caller, since, resume, int(already or notify)))
        return {"deferred": True, "duplicate": bool(prior),
                "entry": self.describe(self.row(job, event), notify)}

    def resolve(self, job, event, outcome):
        """Explicit operator reconciliation only, after verifying no worker is live."""
        with self.transaction() as db:
            done = outcome == "completed"
            cur = db.execute("UPDATE attempts SET status=? WHERE job=? AND event_id=? "
                             "AND status IN ('pending','uncertain')",
                             ("success" if done else "failed", job, event))
            if not cur.rowcount:
                raise BridgeError("no unresolved attempt", 4)
            db.execute("UPDATE deferred SET status=? WHERE job_id=? AND event_id=?",
                       ("completed" if done else "ready", job, event))
