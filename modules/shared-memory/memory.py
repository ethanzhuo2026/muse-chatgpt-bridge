#!/usr/bin/env python3
"""Private shared-memory handoff. Muse owns Space access, user consent and scheduling."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from bridge_common import (BridgeError, MANAGED_META, emit, installed_paths, load_config,
                           private_dir, require, run_main, strict_json, test_env)

TOPICS = {"profile": "03-personal-profile", "preferences": "04-communication-preferences",
          "projects": "05-projects-and-decisions", "life": "09-life", "travel": "10-travel"}
PRIVATE = ("finance", "health", "immigration", "income")
CHECKS = ("blind_read", "test_write_readback", "repeat_no_write", "fresh_chat",
          "stale_rejected", "real_correction")
LIMIT = 2 * 1024 * 1024


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def text(value, limit=256):
    require(isinstance(value, str) and value.isprintable() and value.strip() == value
            and 0 < len(value) <= limit, "expected short single-line text")
    return value


def layout(data):
    topics, private = data.get("topics", list(TOPICS)), data.get("sensitive", [])
    for values, allowed in ((topics, TOPICS), (private, PRIVATE)):
        require(isinstance(values, list) and all(isinstance(v, str) and v in allowed for v in values)
                and len(values) == len(set(values)), "unknown or repeated topic")
    require(topics and (not private or data.get("topic_consent") is True),
            "choose ordinary pages and obtain separate consent per sensitive topic")
    pages = {"root": "01-memory-index", "protocol": "02-memory-protocol"}
    pages.update({k: TOPICS[k] for k in topics})
    pages.update({k: "06-optional-sensitive-topics" for k in private})
    pages.update(test="07-sync-test", checklist="08-integration-checklist")
    return {"pages": {k: f"space-templates/{v}.md" for k, v in pages.items()},
            "topics": topics, "sensitive": private, "order": list(pages),
            "next": "confirm_private_space"}


def prepare(data):
    plan = layout(data)
    titles = {}
    templates = {}
    for topic, filename in plan["pages"].items():
        body = (HERE / filename).read_text(encoding="utf-8")
        if topic in PRIVATE:
            body = body.replace("TOPIC", topic)
        templates[topic] = body
        titles[topic] = next(s[2:] for s in body.splitlines() if s.startswith("# "))
    links = [f"- [{titles[k]}](<link-to-{k}>)" for k in titles if k != "root"]
    templates["root"] = templates["root"].replace("INSERT_LINKS", "\n".join(links))
    return {"order": plan["order"], "blank_pages": templates, "next": "confirm_and_link_pages"}


def safe_path(path):
    require(path.is_absolute() and ".." not in path.parts
            and not any(p.is_symlink() for p in (path, *path.parents)), "unsafe private path")
    if path.exists():
        info = path.stat()
        require(path.is_file() and info.st_uid == os.getuid() and not info.st_mode & 0o077
                and info.st_nlink == 1, "expected owner-only private file")


def save(path, obj):
    safe_path(path)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".memory-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(obj, out, ensure_ascii=False, sort_keys=True, allow_nan=False)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temp).unlink(missing_ok=True)


@contextmanager
def lock(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def connect(data, cfg, config, path):
    chosen = layout(data)
    pages = data["pages"]
    require(isinstance(pages, dict) and set(pages) == set(chosen["pages"])
            and len(set(text(v) for v in pages.values())) == len(pages), "check page scope and unique IDs")
    mem = cfg["shared_memory"]
    proposed = dict(space_id=text(data["space_id"]), pages=pages,
                    sensitive_topics=chosen["sensitive"], enabled=True)
    for key in ("space_id", "pages", "sensitive_topics"):
        require(not mem[key] or mem[key] == proposed[key], "existing scope differs, review privately")
    binding = fingerprint(proposed)
    if path.exists():
        require(strict_json(path.read_bytes())["binding"] == binding, "cache belongs to a different setup")
    else:
        require(not mem["enabled"] and not mem["pages"] and not any(path.parent.iterdir()),
                "existing setup or missing cache, recover private data first")
        save(path, dict(binding=binding, cache={}, pending={}, last_sync={}, checks={},
                        active=None, schedule=None, conflicts=[]))
    raw = strict_json(config.read_bytes())
    raw.setdefault("shared_memory", {}).update(proposed)
    save(config, raw)
    return {"connected_locally": True, "remote": "unverified", "next": "supervised_pull"}


def topic_for(key, mem, data):
    require(re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+", text(key, 120)), "invalid key")
    topic = key.split(".")[0]
    require(topic in mem["pages"] and (topic in TOPICS or
            (topic in mem["sensitive_topics"] and data.get("private_topic") == topic)),
            "outside the selected topic scope")
    return topic


def value_of(row):
    return (row["status"], row["value"]) if row else None


def record(key, value, status, source, updated):
    require(not re.search(r"(?:^|[._])(?:password|passcode|token|cookie|api_key|secret|cvv|cvc)(?:[._]|$)",
                          key), "never store credentials")
    require(status in ("active", "tombstone") and source in ("user", "muse", "chatgpt"),
            "invalid record status or source")
    if status == "active":
        require(not re.search(r"(?:sk-|gh[pousr]_|github_pat_)[A-Za-z0-9_-]{18,}|"
                              r"(?:password|api[_ -]?key|bearer|cookie|token)\s*(?:[:=]\s*|\s+)\S{5,}",
                              text(value, 500), re.I), "remove credentials before review")
        require(not re.search(r"[|<>\\\x60]|!\[|\]\(|(?:\d[ -]?){13,19}", text(value, 500)),
                "use a short plain fact without markup or identifiers")
    else:
        require(value == "", "tombstones must be empty")
    require(datetime.fromisoformat(text(updated, 40).replace("Z", "+00:00")).tzinfo is not None,
            "timestamp requires a timezone")
    return dict(key=key, value=value, status=status, source=source, updated=updated)


def review(data, state, mem, commit=False):
    require(not state["active"], "finish or abort the active round first")
    items = data["items"]
    require(isinstance(items, list) and 0 < len(items) <= 50, "review 1 to 50 records")
    result, actions = {}, {}
    for item in items:
        key = item["key"]
        topic = topic_for(key, mem, data)
        require(topic in state["last_sync"], "pull this page before migration")
        row = record(**item)
        before = state["pending"].get(key, state["cache"].get(key))
        if key in actions and value_of(actions[key]) != value_of(row):
            result[key] = "disagreement"
        elif key not in actions:
            if key in state["conflicts"]:
                result[key] = "needs_decision"
            elif value_of(row) == value_of(before):
                result[key] = "same"
            elif before or row["status"] == "tombstone":
                result[key] = "needs_decision"
            else:
                result[key] = "new"
            actions[key] = row
    receipt = fingerprint([state["binding"], state["cache"], state["pending"], items, state["conflicts"]])
    if not commit:
        return {"review": result, "receipt": receipt}
    require(data.get("approved") is True and data.get("receipt") == receipt,
            "review changed or missing approval")
    require("disagreement" not in result.values(), "resolve duplicate candidates before queuing")
    for key, action in result.items():
        if action == "same":
            continue
        require(action != "needs_decision" or
                (isinstance(data.get("decided"), list) and key in data["decided"]),
                "require a current decision for each changed or deleted record")
        if key in state["conflicts"]:
            state["conflicts"].remove(key)
        if value_of(actions[key]) == value_of(state["cache"].get(key)):
            state["pending"].pop(key, None)
        else:
            state["pending"][key] = actions[key]
    return {"pending_count": len(state["pending"])}


def quota():
    check = subprocess.run([sys.executable, "-I", "-B", HERE.parent / "quota-manager/quota_manager.py",
                            "check", "--caller", "memory-sync"], stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=45)
    if not check.returncode:
        answer = strict_json(check.stderr)
        if (answer.get("allowed") is True and answer.get("mock") is False
                and answer.get("caller") == "memory-sync" and answer.get("reason") == "ordinary_quota"):
            return
    raise BridgeError("sync deferred, check ordinary quota and Credits pause", 5)


def schedule(cfg):
    mem = cfg["shared_memory"]
    times = mem["sync_times"]
    require(times and len(set(times)) == len(times), "check schedule")
    return {"timezone": cfg["timezone"], "times": times, "job": "bridge-memory-sync"}


def begin(data, state, cfg):
    mem = cfg["shared_memory"]
    require(not state["active"], "another sync requires finish or abort")
    auto = data.get("mode") == "scheduled"
    require(auto or (data.get("mode") == "manual" and data.get("approved") is True),
            "request an explicit sync")
    topics = [t for t in TOPICS if t in mem["pages"]]
    if "private_topic" in data:
        require(not auto and data["private_topic"] in mem["sensitive_topics"], "manual private scope only")
        topics = [data["private_topic"]]
    if auto:
        require(state["schedule"] == schedule(cfg) and mem["approve_for_me_consent"]
                and all(k in state["checks"] for k in CHECKS), "unverified schedule")
    quota()
    run = dict(id=secrets.token_hex(12), topics=topics, started=time.time(),
               write=auto or data.get("write_approved") is True, scheduled=auto)
    state["active"] = run
    return {"run": run["id"], "topics": topics, "write": run["write"]}


def parse_page(page, topic, mem, data):
    require(page["page_id"] == mem["pages"][topic] and page["space_id"] == mem["space_id"]
            and page["complete"] is True, "wrong or incomplete page")
    text(page["block_id"])
    text(page["hash"])
    markdown = page["markdown"]
    require(isinstance(markdown, str) and len(markdown.encode()) <= 180000, "table too large")
    lines = markdown.strip().splitlines()
    cells = []
    for line in lines:
        require(line.startswith("|") and line.endswith("|") and line.count("|") == 6, "invalid table")
        cells.append([s.strip() for s in line[1:-1].split("|")])
    require(len(cells) >= 3 and cells[0] == "Key Value Status Source Updated".split()
            and all(re.fullmatch(r":?-+:?", c) for c in cells[1])
            and cells[2] == ["_topic", topic, "schema", "bridge", "1"], "wrong topic or format")
    rows = {}
    for key, value, status, source, stamp in cells[3:]:
        require(topic_for(key, mem, data) == topic and key not in rows, "duplicate or misplaced key")
        rows[key] = record(key, value, status, source, stamp)
    return rows, dict(zip(rows, lines[3:]))


def render(row):
    return "| " + " | ".join(row[k] for k in ("key", "value", "status", "source", "updated")) + " |"


def process(data, state, mem, finish):
    run = state["active"]
    require(run and data["run"] == run["id"] and 0 <= time.time() - run["started"] <= 1800,
            "missing or expired sync, reconcile and abort before restarting")
    require(finish == ("before" in run), "wrong step in sync")
    require(data["root"] == mem["pages"]["root"] and data["space_id"] == mem["space_id"]
            and data["links"] == {k: v for k, v in mem["pages"].items() if k != "root"}
            and set(data["pages"]) == set(run["topics"]), "incomplete scope or index mismatch")
    edits, seen, conflicts = [], {}, []
    for topic in run["topics"]:
        page = data["pages"][topic]
        rows, literals = parse_page(page, topic, mem, data)
        old = {k: v for k, v in state["cache"].items() if k.startswith(topic + ".")}
        pending = {k: v for k, v in state["pending"].items() if k.startswith(topic + ".")}
        require(old.keys() <= rows.keys(), "missing record, require explicit tombstones or reconciliation")
        if finish:
            require(page["block_id"] == run["blocks"][topic], "table replaced, review manually")
            previous = run["before"][topic]
            require(previous.keys() <= rows.keys(), "unexpected row removal")
            for key in previous.keys() | rows.keys():
                if previous.get(key) != rows.get(key):
                    require(key in run["targets"] and rows.get(key) == pending.get(key),
                            "unexpected read-back, keep queue and reconcile")
            state["cache"].update(rows)
            state["last_sync"][topic] = now()
        for key, row in pending.items():
            other = rows.get(key)
            if value_of(row) == value_of(other):
                if finish:
                    del state["pending"][key]
                    if key in state["conflicts"]:
                        state["conflicts"].remove(key)
            elif key in state["conflicts"] or other != old.get(key):
                conflicts.append(key)
                if finish and key not in state["conflicts"]:
                    state["conflicts"].append(key)
            elif not finish and run["write"]:
                edits.append({"topic": topic, "key": key, "block_id": page["block_id"],
                              "expected_hash": page["hash"], "old": literals.get(key), "new": render(row)})
        seen[topic] = rows
    if finish:
        state["active"] = None
        remaining = set(run["targets"]).intersection(state["pending"])
        return {"verified": len(run["targets"]) - len(remaining), "unverified": len(remaining),
                "conflicts": conflicts, "pending_count": len(state["pending"]),
                "complete": not remaining and not conflicts}
    run.update(before=seen, targets=[e["key"] for e in edits],
               blocks={t: v["block_id"] for t, v in data["pages"].items()})
    return {"edits": edits, "conflicts": conflicts, "next": "verify_and_finish"}


def dispatch(cmd, data, cfg, config, path):
    mem = cfg["shared_memory"]
    if cmd == "connect":
        return connect(data, cfg, config, path)
    require(mem["enabled"] and path.is_file(), "setup pending or disabled")
    state = strict_json(path.read_bytes())
    binding = {k: mem[k] for k in ("space_id", "pages", "sensitive_topics", "enabled")}
    require(state["binding"] == fingerprint(binding), "configuration changed, reconcile before sync")
    if cmd == "status":
        return {"pending_count": len(state["pending"]), "conflict_count": len(state["conflicts"]),
                "last_sync": state["last_sync"], "checks_reported": state["checks"],
                "active_run": (state["active"] or {}).get("id"),
                "schedule_requested": state["schedule"], "job_execution": "verify_in_muse"}
    if cmd == "lookup":
        key = data["key"]
        topic = topic_for(key, mem, data)
        result = {"last_sync": state["last_sync"].get(topic), "pending": key in state["pending"],
                  "conflict": key in state["conflicts"]}
        if result["conflict"]:
            result.update(local=state["pending"][key], remote=state["cache"][key])
        else:
            result["record"] = state["pending"].get(key, state["cache"].get(key))
        return result
    if cmd == "review":
        return review(data, state, mem)
    if cmd == "queue":
        result = review(data, state, mem, True)
    elif cmd == "begin":
        result = begin(data, state, cfg)
    elif cmd in ("compare", "finish"):
        if cmd == "compare" and (state["active"] or {}).get("scheduled"):
            require(mem["approve_for_me_consent"] and state["schedule"] == schedule(cfg),
                    "schedule paused or changed")
        result = process(data, state, mem, cmd == "finish")
    elif cmd == "abort":
        require(state["active"] and data["run"] == state["active"]["id"], "wrong round")
        state["active"] = None
        result = {"pending_preserved": True, "next": "read_before_retry"}
    elif cmd == "attest":
        check = data["check"]
        require(not state["active"] and check in CHECKS and type(data["passed"]) is bool)
        if data["passed"]:
            require(all(k in state["checks"] for k in CHECKS[:CHECKS.index(check)]),
                    "complete prior checks first")
            if check == "real_correction":
                require(not state["conflicts"] and not state["pending"]
                        and all(k in state["last_sync"] for k in mem["pages"] if k in TOPICS)
                        and any(v["status"] == "active" and k.split(".")[0] in TOPICS
                                for k, v in state["cache"].items()), "verify an ordinary correction first")
            state["checks"][check] = now()
        else:
            for key in CHECKS[CHECKS.index(check):]:
                state["checks"].pop(key, None)
            state["schedule"] = None
        result = {"checks_reported": list(state["checks"])}
    elif cmd in ("schedule", "pause"):
        plan = None
        if cmd == "schedule":
            manifest = strict_json((Path(MANAGED_META) / "manifest.json").read_bytes())
            require("scheduled-advisor" in manifest["modules"] and not state["active"]
                    and all(k in state["checks"] for k in CHECKS) and not state["conflicts"]
                    and not state["pending"] and data.get("schedule_consent") is True
                    and data.get("unattended_consent") is True, "checks or separate approvals missing")
            plan = schedule(cfg)
        raw = strict_json(config.read_bytes())
        raw["shared_memory"]["approve_for_me_consent"] = bool(plan)
        save(config, raw)
        state["schedule"] = plan
        result = {"requested": plan, "applied_by_helper": False, "next": "verify_in_muse"}
    else:
        raise BridgeError("unknown operation")
    save(path, state)
    return result


def execute(cmd, data):
    require(isinstance(data, dict))
    if cmd == "layout":
        return layout(data)
    if cmd == "prepare":
        return prepare(data)
    require(MANAGED_META and not test_env(), "use the installed helper outside mock mode")
    with lock(HERE.parent):
        config, home = installed_paths()
        safe_path(config)
        cfg = load_config()
        mem = cfg["shared_memory"]
        folder = Path(mem["cache_dir"]).expanduser() if mem["cache_dir"] else home / "shared-memory-cache"
        path = folder / "memory.local.json"
        safe_path(path)
        require(home in folder.parents and folder != HERE.parent and HERE.parent not in folder.parents
                and Path(cfg["codex"]["workdir"]) not in (folder, *folder.parents),
                "use a private cache under state, separate from code and advisor")
        if cmd == "connect":
            require(data.get("confirmed") is True and data.get("private_verified") is True,
                    "confirm private setup before creating local state")
            private_dir(home)
            private_dir(folder)
        for directory in (home, folder):
            require(directory.is_dir() and directory.stat().st_uid == os.getuid()
                    and not directory.stat().st_mode & 0o077, "private cache unavailable")
        with lock(folder):
            return dispatch(cmd, data, cfg, config, path)


def main():
    os.umask(0o077)
    require(len(sys.argv) == 2, "pass one operation and private JSON on stdin")
    raw = sys.stdin.buffer.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "request too large, use smaller batches")
    try:
        emit(execute(sys.argv[1], strict_json(raw)))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise BridgeError("incomplete or invalid private input or state")
    return 0


if __name__ == "__main__":
    sys.exit(run_main(main))
