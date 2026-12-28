#!/usr/bin/env python3
"""Read-only App Server client, validated quota policy, and deferred recovery CLI."""
from datetime import datetime
import json
import os
import re
from pathlib import Path
import queue
import sqlite3
import subprocess
import sys
import threading
import time

# Keep installed skill directories free of unmanaged import caches.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bridge_common import (BridgeError, CALLERS, LEVELS, Parser, VERSION, emit, identifier,
                           cli_context, load_config, require, run_main, stop_cli,
                           strict_json, test_env, verify_cli)
from bridge_state import Store

LIMITS = "account/rateLimits/read"
USAGE = "account/usage/read"


def fetch(cfg, usage=False):
    if test_env():
        path = os.environ.get("QUOTA_MOCK_FILE")
        require(path and os.environ.get("BRIDGE_TEST_MODE") == "1",
                "mock quota requires a fixture and BRIDGE_TEST_MODE=1")
        with open(path, encoding="utf-8") as f:
            data = strict_json(f.read())
        if data.get("_timeout"):
            raise TimeoutError
        return data
    verify_cli(cfg)
    proc = subprocess.Popen([cfg["codex"]["cli_path"], "app-server"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, **cli_context(cfg))
    messages = queue.Queue()

    def receive():
        try:
            for line in proc.stdout:
                messages.put(line)
        finally:
            messages.put(None)

    reader = threading.Thread(target=receive, daemon=True)
    reader.start()
    deadline = time.monotonic() + 30

    def send(**request):
        proc.stdin.write(json.dumps(request).encode() + b"\n")
        proc.stdin.flush()

    def rpc(index, method, **extra):
        send(id=index, method=method, **extra)
        while time.monotonic() < deadline:
            line = messages.get(timeout=max(0, deadline - time.monotonic()))
            if line is None:
                raise ValueError("app-server closed")
            response = strict_json(line)
            if type(response.get("id")) is int and response["id"] == index:
                if "error" in response or "result" not in response:
                    raise ValueError("RPC failed")
                return response["result"]
        raise TimeoutError

    try:
        rpc(1, "initialize", params={"clientInfo": {"name": "quota-manager", "version": VERSION}})
        send(method="initialized", params={})
        data = {LIMITS: rpc(2, LIMITS)}
        if usage:
            data[USAGE] = rpc(3, USAGE)
        return data
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            stop_cli(proc)
        reader.join(timeout=1)
        if reader.is_alive():
            stop_cli(proc)
            reader.join(timeout=1)
        proc.stdout.close()
        proc.stdin.close()


WINDOWS = (("primary", 300), ("secondary", 10080))


def _authorization(pool):
    """Fields that determine admission, independent of plan and display metadata."""
    reached = pool.get("rateLimitReachedType")
    spend_blocked = pool.get("spendControlReached", False)
    if reached not in (None, "rate_limit_reached") or type(spend_blocked) is not bool:
        raise ValueError
    usage = []
    for key, minutes in WINDOWS:
        window = pool[key]
        used, duration = window["usedPercent"], window["windowDurationMins"]
        if (type(used) not in (int, float) or not 0 <= used <= 100
                or type(duration) is not int or duration != minutes):
            raise ValueError
        usage.append(used)
    return usage, reached, spend_blocked


def validate(rl):
    """Require a trusted Codex pool before applying any quota or Credits policy."""
    ordinary = rl["ordinaryUsageAllowed"]
    if type(ordinary) is not bool:
        raise ValueError
    pools = rl.get("rateLimitsByLimitId")
    summary = rl.get("rateLimits")
    if pools is None:
        if not isinstance(summary, dict) or summary.get("limitId") != "codex":
            raise ValueError
        pool = summary
    else:
        # A map key supplies identity when the entry omits its redundant label.
        for key, entry in pools.items():
            if isinstance(entry, dict) and entry.get("limitId", key) != key:
                raise ValueError
        pool = pools["codex"]

    authorization = _authorization(pool)
    if pools is not None and summary is not None and summary.get("limitId") == "codex":
        if _authorization(summary) != authorization:
            raise ValueError
    usage, reached, spend_blocked = authorization
    windows = []
    for (key, minutes), used in zip(WINDOWS, usage):
        reset = pool[key]["resetsAt"]
        if type(reset) is not int or not time.time() < reset < 253402214400:
            raise ValueError
        windows.append({"remaining": 100 - used, "reset": reset, "minutes": minutes})
    credits = pool.get("credits")
    if credits is not None and not isinstance(credits, dict):
        raise ValueError
    balance = (credits or {}).get("balance")
    if balance is not None and not re.fullmatch(r"[0-9]{1,20}(?:\.[0-9]{1,12})?", str(balance)):
        raise ValueError
    return {"windows": windows, "ordinaryUsageAllowed": ordinary, "spendControlReached": spend_blocked,
            "balance": str(balance) if balance is not None else "unknown",
            "plan": pool.get("planType"), "reached": reached,
            "extra_resets": (rl.get("rateLimitResetCredits") or {}).get("availableCount")}


def snapshot(cfg, usage=False):
    try:
        data = fetch(cfg, usage)
        result = validate(data[LIMITS])
        if usage:
            summary = data[USAGE]["summary"]
            result["usage"] = {k: summary.get(k) for k in
                               ("lifetimeTokens", "peakDailyTokens", "currentStreakDays")}
            result["daily"] = [{"startDate": b["startDate"], "tokens": b["tokens"]}
                               for b in data[USAGE].get("dailyUsageBuckets", [])[-7:]]
        return result
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError,
            queue.Empty, subprocess.SubprocessError, RecursionError):
        return None


def floor(cfg, caller):
    bands = cfg["quota"]["thresholds"]
    if caller == "background-b1":
        return bands["full"]
    if caller in ("foreground", "background-priority"):
        return bands["minimal"]
    return bands["reduced"]


def decide(cfg, snap, caller, consent=False):
    if not snap:
        return False, "invalid_or_unavailable_quota", None
    left = min(w["remaining"] for w in snap["windows"])
    if snap["spendControlReached"]:
        return False, "spend_control_reached", left
    if snap["ordinaryUsageAllowed"] and not snap["reached"] and left >= floor(cfg, caller):
        return True, "ordinary_quota", left
    if caller == "foreground" and consent:
        return True, "explicit_credits_permission", left
    return False, "quota_limited", left


def expected_resume(cfg, snap, caller):
    if snap:
        limited = [w["reset"] for w in snap["windows"] if w["remaining"] < floor(cfg, caller)]
        if limited:
            return max(limited) + cfg["quota"]["resume_buffer_minutes"] * 60
    return time.time() + 3600


def resume_check(store):
    cfg = store.cfg
    now = time.time()
    rows = store.db.execute("SELECT * FROM deferred WHERE status IN ('waiting','ready')").fetchall()
    due = any(r["status"] == "waiting" and r["expected_resume_ts"] <= now for r in rows)
    paused = store.paused()
    snap = snapshot(cfg) if due and not paused else None
    out = []
    with store.transaction() as db:
        # The pause can also be raised during the quota read. Keep queued work intact.
        paused = paused or store.paused()
        for row in rows:
            job, event = row["job_id"], row["event_id"]
            if store.row(job, event) != row:
                continue
            if paused:
                out.append({"job_id": job, "event_id": event, "action": "credits_review_required"})
            elif row["status"] == "ready":
                out.append(dict(store.describe(row), action="ready_to_resume"))
            elif row["expected_resume_ts"] > now:
                out.append(dict(store.describe(row), action="still_waiting"))
            elif decide(cfg, snap, row["caller"])[0]:
                db.execute("UPDATE deferred SET status='ready' WHERE job_id=? AND event_id=?", (job, event))
                out.append(dict(store.describe(store.row(job, event)), action="ready_to_resume"))
            else:
                result = store.defer(job, event, row["task_type"], row["level"], row["event_type"],
                                     row["caller"], expected_resume(cfg, snap, row["caller"]))
                if not result["deferred"]:
                    out.append(dict(store.describe(row), action="review_policy"))
                else:
                    out.append(dict(result["entry"], action="still_limited_rescheduled"))
    return out


def arguments():
    ap = Parser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").add_argument("--usage", action="store_true")
    check = sub.add_parser("check")
    check.add_argument("--caller", required=True, choices=CALLERS)
    check.add_argument("--allow-credits", action="store_true")
    for command in ("credits-balance", "doctor", "queue", "resume-check",
                    "acknowledge-credits", "unresolved"):
        sub.add_parser(command)
    defer = sub.add_parser("defer")
    close = sub.add_parser("queue-set")
    resolve = sub.add_parser("resolve-event")
    for cmd in (defer, close, resolve):
        cmd.add_argument("--job", required=True, type=identifier)
        cmd.add_argument("--event-id", required=True, type=identifier)
    defer.add_argument("--task-type", required=True, type=identifier)
    defer.add_argument("--effort", default="medium", choices=list(LEVELS.values()))
    defer.add_argument("--event-type", default="", type=lambda x: identifier(x) if x else "")
    defer.add_argument("--caller", default="background-b2", choices=CALLERS)
    close.add_argument("--status", required=True, choices=["completed", "cancelled"])
    resolve.add_argument("--outcome", required=True, choices=["completed", "retry"])
    return ap.parse_args()


def main():
    os.umask(0o077)
    args = arguments()
    cfg = load_config()
    cmd = args.cmd
    if cmd == "doctor":
        verify_cli(cfg)
        if sqlite3.sqlite_version_info < (3, 30):
            raise BridgeError("SQLite 3.30 or later required", 1)
        store = Store(cfg)
        base = Path(__file__).resolve().parents[1]
        emit({"quota": True, "advisor": (base / "codex-advisor/ask_codex.py").is_file(),
              "scheduler": (base / "scheduled-advisor/scheduled_advisor.py").is_file(),
              "version": VERSION, "credits_review_required": store.paused()})
        return 0
    if cmd in ("check", "status", "credits-balance"):
        snap = snapshot(cfg, getattr(args, "usage", False))
        if cmd == "check":
            ok, reason, left = decide(cfg, snap, args.caller, args.allow_credits)
            if ok and not test_env() and Store(cfg).paused():
                ok, reason = False, "credits_review_required"
            emit({"allowed": ok, "reason": reason, "min_remaining_pct": left,
                  "caller": args.caller, "mock": test_env()}, sys.stderr)
            return 0 if ok else 5
        if cmd == "credits-balance":
            print(snap["balance"] if snap else "unknown")
            return 0 if snap else 1
        if not snap:
            raise BridgeError("invalid or unavailable quota", 1)
        for w in snap["windows"]:
            w["reset_local"] = datetime.fromtimestamp(w["reset"], cfg["zone"]).isoformat()
        emit(dict(snap, mock=test_env()))
        return 0

    require(not test_env(), "operational state disabled in test mode")
    store = Store(cfg)
    if cmd == "defer":
        if args.task_type not in cfg["quota"]["deferrable_task_types"]:
            emit({"deferred": False})
            return 0
        level = next(k for k, v in LEVELS.items() if v == args.effort)
        resume = expected_resume(cfg, snapshot(cfg), args.caller)
        with store.transaction():
            result = store.defer(args.job, args.event_id, args.task_type, level,
                                 args.event_type, args.caller, resume, internal=False)
        emit(result)
    elif cmd == "resume-check":
        emit(resume_check(store))
    elif cmd == "queue":
        emit([store.describe(r) for r in store.db.execute("SELECT * FROM deferred")])
    elif cmd == "queue-set":
        with store.transaction() as db:
            changed = db.execute("UPDATE deferred SET status=? WHERE job_id=? AND event_id=? "
                                 "AND status IN ('waiting','ready')",
                                 (args.status, args.job, args.event_id)).rowcount
        print(changed)
    elif cmd == "unresolved":
        emit([dict(r) for r in store.db.execute("SELECT * FROM attempts "
                                               "WHERE status IN ('pending','uncertain')")])
    elif cmd == "resolve-event":
        store.resolve(args.job, args.event_id, args.outcome)
        emit({"resolved": True})
    elif cmd == "acknowledge-credits":
        store.db.execute("DELETE FROM flags WHERE name='credits'")
        emit({"acknowledged": True})
    return 0


if __name__ == "__main__":
    sys.exit(run_main(main))
