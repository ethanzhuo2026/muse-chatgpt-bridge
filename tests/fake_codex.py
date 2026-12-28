"""Offline executable fixture. The test harness copies it to a private HOME."""
import json
import os
from pathlib import Path
import sys
import time

root = Path(os.environ["HOME"])
assert root == Path(__file__).resolve().parent
action = sys.argv[1]
with (root / "actions").open("a") as log:
    print(json.dumps(sys.argv[1:]), file=log)
if action == "--version":
    print("codex-cli 0.180.0")
elif action == "app-server":
    assert not any(k in os.environ for k in ("OPENAI_API_KEY", "CODEX_API_KEY"))
    assert Path.cwd() == root / "state" / "advisor-workdir"
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        result = {}
        if msg["method"] == "account/rateLimits/read":
            snapshot = root / "quota"
            result = json.loads(snapshot.read_text())
            if (root / "next").exists():
                (root / "next").replace(snapshot)
            if result == "offline":
                sys.exit(1)
        if msg["method"] == "account/usage/read":
            result = {"summary": {"lifetimeTokens": 1234}, "dailyUsageBuckets": [
                {"startDate": "2026-01-01", "tokens": 42}]}
        print(json.dumps({"id": msg["id"], "result": result}), flush=True)
elif action == "exec":
    assert not any(k in os.environ for k in ("OPENAI_API_KEY", "CODEX_API_KEY"))
    question = sys.stdin.read()
    assert question.strip()
    print("model: " + question, file=sys.stderr)
    if question == "timeout":
        time.sleep(5)
    if question == "failure":
        sys.exit(1)
    if question == "invalid":
        print("not JSON")
        sys.exit(0)
    answer = (root / "answer").read_text() if (root / "answer").exists() else "offline answer"
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": answer}}))
    print(json.dumps({"type": "turn.completed", "usage": {
        "input_tokens": 900, "cached_input_tokens": 50, "output_tokens": 300}}))
else:
    raise SystemExit(2)
