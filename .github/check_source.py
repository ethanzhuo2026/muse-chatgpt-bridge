"""Check the Git index or an extracted source tree. Report categories, never matches."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
BLOCKED = re.compile(
    r"(^|/)(?:\.env(?:\..*)?|\.npmrc|\.codex|\.muse-chatgpt-bridge|__pycache__|node_modules|"
    r"backup(?:s|[-.].*)?|state|muse-chatgpt-bridge-state|shared-memory-cache|MEMORY\.md|"
    r"auth\.json|credentials[^/]*|[^/]*\.(?:local\.json|bak|log|sqlite3?(?:-\w+)?|db|key|pem|pyc))(/|$)",
    re.I,
)
SENSITIVE = {
    "credential": rb"(?:sk-|gh[pousr]_|github_pat_)[A-Za-z0-9_-]{22,}|-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----",
    "email": rb"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b",
    "personal directory": rb"/(?:home|Users)/[^/\s]+/|[A-Za-z]:\\Users\\",
    "private page": rb"\b(?:page|space)_[0-9a-fA-F]{16,}\b",
}


def files():
    if (ROOT / ".git").exists():
        out = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        return {os.fsdecode(p) for p in out.split(b"\0") if p}
    return {f.relative_to(ROOT).as_posix() for f in ROOT.rglob("*") if not f.is_dir() or f.is_symlink()}


def main():
    paths = files()
    issues = set()
    for name in sorted(paths):
        p = ROOT / name
        if (p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(ROOT)
                or BLOCKED.search(name)
                or (name.endswith(".jsonl") and name != "examples/example-calls.jsonl")):
            issues.add("unexpected file or runtime data")
            continue
        data = p.read_bytes()
        for kind, pattern in SENSITIVE.items():
            if re.search(pattern, data):
                issues.add(kind)
        try:
            text = data.decode("utf-8")
            if p.suffix == ".py":
                ast.parse(text)
            if p.suffix == ".json":
                json.loads(text)
            if p.suffix == ".jsonl":
                for line in text.splitlines():
                    json.loads(line)
            if p.suffix == ".md":
                for target in re.findall(r"\]\(([^)]+)\)", text):
                    if target.startswith(("#", "https://", "http://", "<")):
                        continue
                    dest = (p.parent / unquote(target.split("#")[0])).resolve()
                    if not dest.is_relative_to(ROOT) or dest.relative_to(ROOT).as_posix() not in paths:
                        issues.add("missing local link")
        except (ValueError, SyntaxError, UnicodeError, OSError):
            issues.add("malformed source, link or data")
    if issues:
        raise SystemExit("Source check failed. Review locally for " + ", ".join(sorted(issues)))
    cfg = json.loads((ROOT / "templates/config.example.json").read_bytes())
    version = cfg["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", version):
        raise SystemExit("Invalid example version")
    for name in ("README.md", "README.zh-CN.md", "INSTALL_FOR_MUSE.md", "CHANGELOG.md",
                 "modules/bridge_common.py"):
        if version not in (ROOT / name).read_text(encoding="utf-8"):
            raise SystemExit("Version mismatch in release files")
    if os.environ.get("GITHUB_REF_TYPE") == "tag" and os.environ.get("GITHUB_REF_NAME") != "v" + version:
        raise SystemExit("The tag does not match the source version")
    if cfg["shared_memory"]["enabled"] or cfg["scheduled"]["xhigh_allowlist"]:
        raise SystemExit("Review release defaults")
    print(f"Checked {len(paths)} files for version {version}.")


if __name__ == "__main__":
    main()
