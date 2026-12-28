#!/usr/bin/env python3
"""Foreground-only advisor CLI. L0 and Native mode never invoke this command."""
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

# Keep installed skill directories free of unmanaged import caches.
sys.dont_write_bytecode = True
MODULES = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(MODULES), str(MODULES / "quota-manager")]
from bridge_common import (BridgeError, LEVELS, Parser, cli_context, emit, load_config,
                           require, run_main, stop_cli, strict_json, test_env, verify_cli)
from bridge_state import Store
import quota_manager as quota


def prompt_for(mock):
    if os.environ.get("BRIDGE_ADVISOR_ACTIVE") or os.environ.get("CODEX_ADVISOR_ACTIVE"):
        raise BridgeError("recursive advisor refused", 3)
    if mock:
        require(os.environ.get("BRIDGE_TEST_MODE") == "1", "mock requires BRIDGE_TEST_MODE=1")
    else:
        require(not test_env(), "test environment cannot run inference")
    prompt = sys.stdin.read()
    require(prompt.strip(), "empty question package")
    return prompt


def parse_answer(output):
    """Read only typed JSONL events. Diagnostics and model text are never metadata."""
    answer = None
    complete = False
    tokens = "unknown"
    for raw in output.split(b"\n"):
        if not raw.strip():
            continue
        event = strict_json(raw)
        kind = event["type"]
        if kind in ("turn.failed", "error") or complete:
            raise ValueError
        if kind == "item.completed":
            item = event["item"]
            if item["type"] == "agent_message":
                answer = item["text"]
        elif kind == "turn.completed":
            complete = True
            usage = event.get("usage")
            if isinstance(usage, dict):
                numbers = (usage.get("input_tokens"), usage.get("output_tokens"))
                if all(type(n) is int and 0 <= n <= 10**10 for n in numbers):
                    tokens = sum(numbers)
    if not complete or not isinstance(answer, str) or not answer.strip():
        raise ValueError
    return answer, tokens


def execute(cfg, prompt, entry, timeout):
    cli = cfg["codex"]
    cmd = [cli["cli_path"], "exec", "--json", "--ephemeral", "--skip-git-repo-check",
           "-m", entry["requested_model"], "-c",
           "model_reasoning_effort=" + json.dumps(entry["requested_effort"]),
           "-s", "read-only", "-"]
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, **cli_context(cfg))
    except OSError:
        entry["error"] = "launch_failed"
        return "failed", None
    with proc:
        try:
            output, _ = proc.communicate(prompt.encode(), timeout=timeout)
            if proc.returncode != 0:
                entry["error"] = "cli_exit"
            else:
                answer, entry["tokens"] = parse_answer(output)
                return "success", answer
        except subprocess.TimeoutExpired:
            stop_cli(proc)
            entry["error"] = "timeout"
        except (KeyError, ValueError, TypeError, RecursionError, OSError):
            entry["error"] = "invalid_event_stream"
    return "uncertain", None


def advise(cfg, prompt, level, *, mock=False, mode="auto", stage="planning", timeout=600,
           initiator="auto", consent=False, adopted="unknown", category="general",
           trigger="complexity", job=None, prior=None, store=None):
    """In-process API. Only scheduled_advisor supplies a validated background job."""
    spec = cfg["models"][level]
    if mock:
        require(os.environ.get("BRIDGE_TEST_MODE") == "1")
        emit({"mock": True, "level": level, "effort": spec["effort"]})
        return 0
    verify_cli(cfg)
    if store is None:
        store = Store(cfg)
    caller = job["caller"] if job else "foreground"
    consent = bool(consent and not job and initiator == "user")
    start = time.monotonic()
    entry = dict(time=datetime.now(timezone.utc).isoformat(), task_id=uuid.uuid4().hex,
                 initiator="background" if job else initiator, level=level, mode=mode, stage=stage,
                 category=category, trigger=trigger, adopted=adopted, mock=False, caller=caller,
                 requested_model=spec["model"], requested_effort=spec["effort"],
                 actual_model="unknown", actual_effort="unknown", tokens="unknown",
                 success=False, credits_authorized=consent, credits_before="unknown",
                 credits_after="unknown")
    if job:
        entry.update(job)
        store.reserve(entry, prior)
    # One preflight supplies both authorization and the before balance.
    snap = quota.snapshot(cfg)
    allowed, reason, remaining = quota.decide(cfg, snap, caller, consent)
    if store.paused():
        allowed, reason = False, "credits_review_required"
    entry["quota_check"] = reason
    entry["min_remaining_pct"] = remaining
    if snap:
        entry["credits_before"] = snap["balance"]
    deferred = None
    answer = None
    if not allowed:
        entry["error"] = "quota_rejected"
        status, rc = "failed", 5
        if job and job["deferrable"]:
            deferred = dict(job=job["job"], event=job["event_id"], task_type=job["task_type"],
                            level=level, event_type=job["event_type"], caller=caller,
                            resume=quota.expected_resume(cfg, snap, caller))
            rc = 6
    else:
        status, answer = execute(cfg, prompt, entry, timeout)
        after = quota.snapshot(cfg)
        if after:
            entry["credits_after"] = after["balance"]
        if not after or (entry["credits_before"] != "unknown" and entry["credits_after"] == "unknown"):
            entry["reconciliation_failed"] = True
        if "unknown" not in (entry["credits_before"], entry["credits_after"]):
            delta = Decimal(entry["credits_after"]) - Decimal(entry["credits_before"])
            if delta < 0:
                entry["credits_delta"] = float(delta)
        entry["success"] = status == "success"
        rc = 0 if entry["success"] else 1
    entry["outcome"] = status
    entry["duration_s"] = round(time.monotonic() - start, 3)
    store.finish(entry, status, deferred)
    emit(entry, sys.stderr)
    if answer is not None:
        sys.stdout.write(answer if answer.endswith("\n") else answer + "\n")
    return rc


def main():
    os.umask(0o077)
    ap = Parser(description=__doc__)
    ap.add_argument("--level", choices=list(LEVELS), required=True)
    ap.add_argument("--mode", choices=["auto", "direct", "review"], default="auto")
    ap.add_argument("--stage", choices=["planning", "execution", "review"], default="planning")
    ap.add_argument("--initiator", choices=["auto", "user"], default="auto")
    ap.add_argument("--adopted", choices=["yes", "no", "partial", "unknown"], default="unknown")
    ap.add_argument("--category", default="general")
    ap.add_argument("--trigger", default="complexity")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--caller", choices=["foreground"], default="foreground")
    ap.add_argument("--allow-credits", action="store_true")
    ap.add_argument("--user-requested-xhigh", action="store_true")
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    require(not args.allow_credits or args.initiator == "user", "Credits require --initiator user")
    require(0 < args.timeout <= 3600, "invalid timeout")
    if args.level == "L3" and (args.initiator != "user" or not args.user_requested_xhigh):
        raise BridgeError("foreground L3 requires --initiator user --user-requested-xhigh", 4)
    cfg = load_config()
    prompt = prompt_for(args.mock)
    # Retain only fixed labels. Legacy free-form flags are accepted but never logged verbatim.
    category = args.category if args.category in ("general", "planning", "coding", "research") else "other"
    trigger = args.trigger if args.trigger in ("complexity", "multi-constraint", "user", "risk") else "other"
    return advise(cfg, prompt, args.level, mock=args.mock, mode=args.mode, stage=args.stage,
                  timeout=args.timeout, initiator=args.initiator, consent=args.allow_credits,
                  adopted=args.adopted, category=category, trigger=trigger)


if __name__ == "__main__":
    sys.exit(run_main(main))
