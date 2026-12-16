"""GitHistory: what insights asks of a repo's git log: the head commit, the non-merge commits since a time with
their per-file line counts and renames, the files tracked at HEAD and their text there, and whether the clone is
shallow. A git failure raises RuntimeError with git's first error line; only a repo with no commits has no head."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from lib.domain.insights.model import Commit


class GitHistory(Protocol):
    def head(self, repo: Path) -> tuple[str, int] | None:
        """HEAD's sha and its committer time, not its author time: a rebase keeps an old author time."""
        ...

    def log(self, repo: Path, since: int) -> list[Commit]: ...

    def tracked(self, repo: Path) -> list[str]: ...

    def show(self, repo: Path, path: str) -> str | None:
        """A file's text at HEAD, or None when HEAD has no such file."""
        ...

    def shallow(self, repo: Path) -> bool: ...
