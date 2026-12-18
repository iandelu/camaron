"""Answers worked out from a file, kept until the file changes (its modification time and size)."""
from __future__ import annotations

from collections.abc import Callable, Hashable
from pathlib import Path
from typing import Any


class FileMemo:
    def __init__(self) -> None:
        self._kept: dict[Hashable, tuple[tuple, Any]] = {}      # question -> (the file as it was then, the answer)

    def get(self, file: Path, question: Hashable, answer: Callable[[], Any]) -> Any:
        """`answer()`, or what it said last time while `file` stays as it was. A file that cannot be looked at is asked
        about every time."""
        try:
            st = file.stat()
        except (OSError, ValueError):
            return answer()
        seen = (str(file), st.st_mtime_ns, st.st_size)          # before reading it: a change meanwhile is seen next time
        kept = self._kept.get(question)
        if kept is None or kept[0] != seen:
            kept = self._kept[question] = seen, answer()
        return kept[1]
