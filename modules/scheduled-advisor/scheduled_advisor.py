#!/usr/bin/env python3
"""Authorize scheduled delegation. Only a successful real call completes an event."""
import os
from pathlib import Path
import sys

# Keep installed skill directories free of unmanaged import caches.
sys.dont_write_bytecode = True
MODULES = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(MODULES), str(MODULES / "codex-advisor")]
from bridge_common import BridgeError, LEVELS, Parser, emit, identifier, load_config, run_main
from bridge_state import Store
import ask_codex


def main():
    os.umask(0o077)
    ap = Parser(description=__doc__)
    ap.add_argument("--job", required=True, type=identifier)
    ap.add_argument("--event-id", required=True, type=identifier)
    ap.add_argument("--event-type", type=identifier)
    ap.add_argument("--trigger", help="legacy hint, never retained")
    ap.add_argument("--level", choices=list(LEVELS))
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    s = cfg["scheduled"]
    prompt = ask_codex.prompt_for(args.mock)
    info = s["jobs"].get(args.job, {"class": s["default_class_for_new_jobs"]})
    cls = info["class"]
    if cls not in ("B1", "B2"):
        raise BridgeError("job class cannot delegate", 4)
    pool = "b1" if cls == "B1" else info["pool"]
    caller = ("background-priority" if pool == "priority" else
              "background-b2" if cls == "B2" else "background-b1")
    store = None if args.mock else Store(cfg)
    prior = store.row(args.job, args.event_id) if store else None
    event_type = args.event_type or ""
    level = args.level
    if prior:
        if prior["status"] == "waiting":
            emit({"quota_deferred": {"deferred": True, "duplicate": True,
                                     "entry": store.describe(prior)}}, sys.stderr)
            return 6
        if prior["status"] != "ready" or prior["caller"] != caller:
            raise BridgeError("event closed, active or reclassified", 4)
        if (level and level != prior["level"]) or (event_type and event_type != prior["event_type"]):
            raise BridgeError("recovery must preserve event type and tier", 4)
        level, event_type = prior["level"], prior["event_type"]
    configured = info.get("levels", {}).get(event_type)
    level = level or configured or info.get("default_level", "L1")
    if cfg["models"][level]["effort"] == "xhigh":
        if cls != "B2" or args.job not in s["xhigh_allowlist"] or configured != "L3":
            raise BridgeError("xhigh requires a named B2 job and L3 event type", 4)
    job = {"job": args.job, "event_id": args.event_id, "event_type": event_type,
           "class": cls, "caller": caller, "pool": pool,
           "deferrable": cls == "B2" and info.get("deferrable", pool == "priority"),
           "task_type": info.get("task_type", "research-report") if cls == "B2" else None}
    return ask_codex.advise(cfg, prompt, level, mock=args.mock, job=job, prior=prior, store=store,
                            stage="execution", category="scheduled", trigger="new-event")


if __name__ == "__main__":
    sys.exit(run_main(main))
