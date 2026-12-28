"""Local file transaction for install.py. Only fixed, known destinations are writable."""
import base64
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

from bridge_common import BridgeError, strict_json

META = ".muse-chatgpt-bridge"
MANIFEST = META + "/manifest.json"
MEMORY = "MEMORY.md"
CONFIG = "@config"


def check(condition, message, code=3):
    if not condition:
        raise BridgeError(message, code)


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def safe(path):
    """Reject links, including dangling links and links in destination parents."""
    for part in (path, *path.parents):
        check(not part.is_symlink(), f"Refusing symbolic link at {part}")
    return path


def read(path):
    safe(path)
    if not path.exists():
        return None
    check(path.is_file() and path.stat().st_nlink == 1, f"Expected a regular file without hard links at {path}")
    return path.read_bytes()


def writable(path):
    parent = path.parent
    while not parent.exists():
        parent = parent.parent
    check(parent.is_dir() and parent.stat().st_mode & 0o222 and os.access(parent, os.W_OK | os.X_OK),
          f"Cannot write in {parent}", 5)
    if path.is_file():
        check(path.stat().st_mode & 0o222 and os.access(path, os.W_OK), f"Read-only file at {path}", 5)


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, data, mode=0o600):
    safe(path)
    if data is None:
        path.unlink()
    else:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(dir=path.parent, prefix=".bridge-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                os.fchmod(f.fileno(), mode)
                f.flush()
                os.fsync(f.fileno())
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)
    sync_dir(path.parent)


@dataclass(frozen=True)
class Layout:
    target: Path
    skills: Path
    memory: Path

    def binding(self):
        return {"skills_dir": str(self.skills), "memory_file": str(self.memory)}

    def single_root(self):
        return self.skills == self.target / "skills" and self.memory == self.target / MEMORY

    def verify(self, record, legacy):
        # Older manifests and journals always referred to the original two destinations.
        check((not legacy or self.single_root()) and
              all(record.get(key, value if legacy else None) == value for key, value in self.binding().items()),
              "Layout mismatch. Repeat the original --skills-dir and --memory-file or reconcile manually.")

    def locate(self, name):
        # Names are fixed payload keys or validated parent keys, never paths from the user.
        if name == MEMORY:
            return self.memory
        if name == "skills" or name.startswith("skills/"):
            return self.skills / Path(name).relative_to("skills")
        return self.target / name


@contextmanager
def locked(layout):
    import fcntl
    safe(layout.target).mkdir(parents=True, mode=0o700, exist_ok=True)
    # Lock the stable parent of each destination as well as the metadata root.
    # In particular, replacing MEMORY.md changes its inode.
    with ExitStack() as stack:
        held = set()
        for path in (layout.target, layout.skills.parent, layout.memory.parent, layout.skills):
            safe(path)
            while not path.exists():
                path = path.parent
            if path in held:
                continue
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            stack.callback(os.close, fd)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise BridgeError("Another installer holds a destination lock. Retry later.", 6) from exc
            held.add(path)
        yield


class Changes:
    """Stage complete changes in memory. Never expose file contents in a plan."""
    def __init__(self, layout, config, allowed):
        self.layout = layout
        self.target = target = layout.target
        self.config = config
        self.allowed = allowed | {MEMORY, CONFIG, MANIFEST}
        self.directories = {str(p) for key in allowed for p in Path(key).parents if str(p) not in (".", META)}
        self.meta = safe(target / META)
        self.pending = self.meta / "pending.json"
        self.last = self.meta / "last.json"
        self.files = {}
        self.prune = set()
        if self.meta.exists():
            st = self.meta.stat()
            check(self.meta.is_dir() and st.st_uid == os.getuid() and not st.st_mode & 0o077,
                  f"Installer metadata must be a private directory at {self.meta}")
        for path in (self.pending, self.last, target / MANIFEST):
            safe(path)
            if path.exists():
                check(path.is_file() and path.stat().st_nlink == 1 and not path.stat().st_mode & 0o077,
                      f"Unsafe installer metadata at {path}")
        if self.last.exists():
            previous = strict_json(read(self.last))
            check(isinstance(previous, dict) and previous.get("format") in (1, 2)
                  and previous.get("target") == str(target) and isinstance(previous.get("files"), list),
                  "Unrecognized installer backup")

    def path(self, name):
        check(name in self.allowed, "Unknown managed path. Inspect the manifest or backup.")
        return self.config if name == CONFIG else self.layout.locate(name)

    def add(self, name, before, after, mode=None):
        if before == after:
            return
        path = self.path(name)
        check(mode is None or (type(mode) is int and 0 <= mode <= 0o777), "Invalid file mode")
        writable(path)
        old_mode = stat.S_IMODE(path.stat().st_mode) & 0o777 if before is not None else 0o600
        self.files[name] = (before, after, old_mode, mode if mode is not None else old_mode & 0o777)

    def report(self):
        return [{"path": str(self.path(name)), "action": "create" if before is None else
                 "remove" if after is None else "update"}
                for name, (before, after, _, _) in self.files.items()]

    def prune_empty(self, names):
        # Only directories of managed payload files can be pruned. Never recurse.
        for name in sorted(names, key=len, reverse=True):
            check(name in self.directories, "Invalid directory in installation metadata")
            directory = safe(self.layout.locate(name))
            if directory.is_dir():
                try:
                    directory.rmdir()
                except OSError:
                    pass  # A user's extra files may remain here.

    def journal(self, operation):
        records = []
        created = set()
        for name, (before, after, mode, _) in self.files.items():
            check(read(self.path(name)) == before, f"Concurrent change to {name}")
            if name != CONFIG:
                created.update(str(p) for p in Path(name).parents
                               if str(p) not in (".", META) and not self.layout.locate(str(p)).exists())
            records.append({"name": name, "mode": mode, "after": digest(after),
                            "before": base64.b64encode(before).decode() if before is not None else None})
        # Keep single-root backups readable by beta.4 after a version rollback.
        return {"format": 1 if self.layout.single_root() else 2, **self.layout.binding(),
                "target": str(self.target), "config": str(self.config),
                "operation": operation, "created": sorted(created), "files": records}

    def reverse(self, backup, interrupted):
        check(backup["format"] in (1, 2) and backup["target"] == str(self.target),
              "Backup belongs to another workspace")
        self.layout.verify(backup, legacy=backup["format"] == 1)
        undo = Changes(self.layout, self.config, self.allowed)
        for r in reversed(backup["files"]):
            name = r["name"]
            if name == CONFIG:
                check(backup["config"] == str(self.config), "Repeat the original --config for rollback")
            current = read(self.path(name))
            before = base64.b64decode(r["before"], validate=True) if r["before"] is not None else None
            if interrupted and current == before:
                continue
            check(digest(current) == r["after"], f"Changed since install, refusing to overwrite {name}")
            # A committed new config belongs to the user, even on first-install rollback.
            if not interrupted and name == CONFIG and before is None:
                continue
            undo.add(name, current, before, r["mode"])
        undo.prune = set(backup["created"])
        check(undo.prune <= self.directories, "Invalid directory in backup")
        return undo

    def rollback_plan(self):
        interrupted = self.pending.exists()
        data = read(self.pending if interrupted else self.last)
        check(data is not None, "No installer backup to roll back")
        backup = strict_json(data)
        check(interrupted or backup["operation"] != "rollback", "Last change was already rolled back")
        return self.reverse(backup, interrupted), interrupted

    def write(self):
        for name, (before, after, _, mode) in self.files.items():
            path = self.path(name)
            check(read(path) == before, f"Concurrent change to {name}")
            replace(path, after, mode)
        self.prune_empty(self.prune)

    def recover(self):
        self.write()
        self.pending.unlink()
        sync_dir(self.meta)

    def commit(self, operation):
        if not self.files:
            return
        check(not self.pending.exists(), "Interrupted change. Run --rollback first.", 7)
        self.meta.mkdir(mode=0o700, exist_ok=True)
        sync_dir(self.target)
        writable(self.pending)
        backup = self.journal(operation)
        replace(self.pending, encoded(backup))
        try:
            self.write()
            os.replace(self.pending, self.last)
        except BaseException:
            try:
                self.reverse(backup, True).recover()
            except Exception as exc:
                raise BridgeError("Automatic recovery stopped. Inspect files and run --rollback.", 7) from exc
            raise
        sync_dir(self.meta)
