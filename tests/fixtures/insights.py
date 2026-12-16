"""Git history builders for the insights tests."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from fixtures.builder import git


def epoch(when: str) -> int:
    return int(datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp())


def _env(when: str, name: str, email: str) -> dict:
    return {**os.environ, "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": when,
            "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email, "GIT_COMMITTER_DATE": when}


def commit(repo: Path, *, when: str, files: dict[str, str], msg: str, name: str = "Ana Ruiz",
           email: str = "ana@acme.io") -> None:
    for rel, text in files.items():
        f = repo / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg, env=_env(when, name, email))


def rename(repo: Path, old: str, new: str, *, when: str, msg: str = "refactor: move") -> None:
    (repo / new).parent.mkdir(parents=True, exist_ok=True)
    git(repo, "mv", old, new)
    git(repo, "commit", "-q", "-m", msg, env=_env(when, "Ana Ruiz", "ana@acme.io"))


def history(repo: Path) -> None:
    path = "src/main/java/a/A.java"
    for day in range(1, 13):
        kind = "fix" if day % 3 == 0 else "feat"
        commit(repo, when=f"2031-03-{day:02d}T10:00:00Z", files={path: "x\n" * day}, msg=f"{kind}: a")


def add_repo(kit, name: str) -> None:
    ws = kit.services.workspace.workspace()
    ws.setdefault("repos", []).append({"name": name})
    kit.services.workspace.save_workspace(ws)
