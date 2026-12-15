"""GitHistory: what insights asks of a repo's git log: the head commit, the non-merge commits since a time with
their per-file line counts and renames, and the files tracked at HEAD."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from lib.domain.insights.model import Commit


class GitHistory(Protocol):
    def head(self, repo: Path) -> tuple[str, int] | None: ...

    def log(self, repo: Path, since: int) -> list[Commit]: ...

    def tracked(self, repo: Path) -> list[str]: ...
