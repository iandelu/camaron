"""A repo's git history for insights: head, commits with numstat and renames, tracked files. Behind
lib/ports/git_history.py."""
from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

from lib.core.process import run
from lib.domain.insights.model import Commit, FileChange

_QUIET = ("-c", "core.quotepath=off", "-c", "log.showSignature=false", "-c", "i18n.logOutputEncoding=UTF-8")


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return run(["git", "-C", str(repo), *_QUIET, *args], capture=True, check=False)


def _failure(r: subprocess.CompletedProcess) -> RuntimeError:
    lines = [line.strip() for line in (r.stderr or "").splitlines() if line.strip()]
    return RuntimeError(lines[0] if lines else f"git exited {r.returncode}")


def _ok(r: subprocess.CompletedProcess) -> str:
    if r.returncode != 0:
        raise _failure(r)
    return r.stdout or ""


def head(repo: Path) -> tuple[str, int] | None:
    r = _git(repo, "log", "-1", "--format=%H%x1f%ct", "HEAD")
    if r.returncode != 0:
        _ok(_git(repo, "rev-parse", "--git-dir"))
        if _git(repo, "rev-parse", "--verify", "--quiet", "HEAD").returncode != 0:
            warned = _git(repo, "for-each-ref", "--count=1")
            if (warned.stderr or "").strip():
                raise _failure(warned)
            return None
        raise _failure(r)
    sha, at = r.stdout.strip().split("\x1f")
    return sha, int(at)


def tracked(repo: Path) -> list[str]:
    return [p for p in _ok(_git(repo, "ls-tree", "-r", "-z", "--name-only", "HEAD")).split("\0") if p]


def show(repo: Path, path: str) -> str | None:
    r = _git(repo, "show", f"HEAD:{path}")
    return r.stdout if r.returncode == 0 else None


def shallow(repo: Path) -> bool:
    return _git(repo, "rev-parse", "--is-shallow-repository").stdout.strip() == "true"


def log(repo: Path, since: int) -> list[Commit]:
    iso = datetime.fromtimestamp(since, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    base = ["log", "-z", "--no-merges", "--numstat", "-M", "--format=%x1e%H%x1f%at%x1f%aE%x1f%aN%x1f%s"]
    # --since alone stops at the first commit whose committer time is older, so a rebased or merged history loses
    # commits; --since-as-filter (git 2.37) keeps walking. Older gits take the plain flag.
    r = _git(repo, *base, f"--since-as-filter={iso}")
    if r.returncode != 0 and "since-as-filter" in (r.stderr or ""):
        r = _git(repo, *base, f"--since={iso}")
    commits = [_commit(record) for record in _ok(r).split("\x1e")[1:]]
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
