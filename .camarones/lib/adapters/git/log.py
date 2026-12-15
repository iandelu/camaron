"""A repo's git history for insights: head, commits with numstat and renames, tracked files. Behind
lib/ports/git_history.py."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from lib.core.process import out, run
from lib.domain.insights.model import Commit, FileChange

_QUIET = ("-c", "core.quotepath=off")


def head(repo: Path) -> tuple[str, int] | None:
    text = out(["git", "-C", str(repo), "log", "-1", "--format=%H%x1f%at", "HEAD"])
    if not text:
        return None
    sha, at = text.split("\x1f")
    return sha, int(at)


def tracked(repo: Path) -> list[str]:
    r = run(["git", "-C", str(repo), *_QUIET, "ls-tree", "-r", "-z", "--name-only", "HEAD"], capture=True, check=False)
    if r.returncode != 0:
        return []
    return [p for p in (r.stdout or "").split("\0") if p]


def log(repo: Path, since: int) -> list[Commit]:
    iso = datetime.fromtimestamp(since, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    base = ["git", "-C", str(repo), *_QUIET, "log", "-z", "--no-merges", "--numstat", "-M",
            "--format=%x1e%H%x1f%at%x1f%aE%x1f%aN%x1f%s"]
    # --since alone stops at the first commit whose committer time is older, so a rebased or merged history loses
    # commits; --since-as-filter (git 2.37) keeps walking. Older gits take the plain flag.
    r = run([*base, f"--since-as-filter={iso}"], capture=True, check=False)
    if r.returncode != 0:
        r = run([*base, f"--since={iso}"], capture=True, check=False)
    if r.returncode != 0:
        return []
    commits = [_commit(record) for record in (r.stdout or "").split("\x1e")[1:]]
    return [c for c in commits if c.time >= since]


def _commit(record: str) -> Commit:
    header, _, rest = record.partition("\0")
    sha, at, email, name, subject = header.split("\x1f", 4)
    files: list[FileChange] = []
    tokens = rest.split("\0")
    i = 0
    while i < len(tokens):
        token = tokens[i].lstrip("\n")
        i += 1
        if not token:
            continue
        added, deleted, path = token.split("\t", 2)
        old = None
        if not path:
            old, path = tokens[i], tokens[i + 1]
            i += 2
        files.append(FileChange(path, old, _count(added), _count(deleted)))
    return Commit(sha, int(at), email, name, subject, tuple(files))


def _count(text: str) -> int:
    return 0 if text == "-" else int(text)
