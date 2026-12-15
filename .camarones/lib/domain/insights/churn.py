"""How often each file changes: decayed churn, hotspots, bug-fix commits and bug magnets."""
from __future__ import annotations

import math
import re
from collections.abc import Callable, Container, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath

from lib.domain.insights.components import is_test
from lib.domain.insights.model import (DAY, HALF_LIFE_DAYS, HOTSPOT_MIN_COMMITS, HOTSPOT_MIN_RECENT, HOTSPOT_TOP,
                                       MAGNET_MIN_FIXES, MONTH, RECENT_DAYS, Commit)

_FIX_TYPE = re.compile(r"^(fix|hotfix)(\([^)]*\))?!?:", re.IGNORECASE)
_FIX_WORDS = ("fix", "fixes", "fixed", "bug", "bugfix", "hotfix")


@dataclass(frozen=True)
class FileStats:
    path: str
    commits: int
    recent: int
    churn: float
    added: int
    deleted: int
    fixes: int
    fix_churn: float


def window_start(newest: int, months: int) -> int:
    return newest - months * MONTH


def follow_renames(commits: Sequence[Commit], live: Container[str] = ()) -> Callable[[str], str]:
    """`live` holds the paths that exist at HEAD: such a path is never an alias, whatever was once renamed from it."""
    alias: dict[str, str] = {}
    for commit in commits:
        for f in commit.files:
            if f.old_path and f.old_path not in live:
                alias[f.old_path] = alias.get(f.path, f.path)
    return lambda p: alias.get(p, p)


def is_fix(subject: str, extra: Sequence[str] = ()) -> bool:
    if _FIX_TYPE.match(subject):
        return True
    words = "|".join(re.escape(w) for w in (*_FIX_WORDS, *extra))
    return re.search(rf"\b(?:{words})\b", subject, re.IGNORECASE) is not None


def in_window(commits: Sequence[Commit], newest: int, months: int) -> int:
    start = window_start(newest, months)
    return sum(1 for commit in commits if commit.time >= start)


def file_stats(commits: Sequence[Commit], newest: int, months: int, keep: Callable[[str], bool],
               extra_fix_words: Sequence[str] = (), live: Container[str] = ()) -> dict[str, FileStats]:
    start = window_start(newest, months)
    newest_name = follow_renames(commits, live)
    acc: dict[str, dict] = {}
    for commit in commits:
        if commit.time < start:
            continue
        age = max(0, newest - commit.time)
        weight = 2 ** (-age / DAY / HALF_LIFE_DAYS)
        fix = is_fix(commit.subject, extra_fix_words)
        seen: set[str] = set()
        for f in commit.files:
            if f.old_path and not (f.added or f.deleted):
                continue
            path = newest_name(f.path)
            if path in seen or not keep(path):
                continue
            seen.add(path)
            a = acc.setdefault(path, dict(commits=0, recent=0, churn=0.0, added=0, deleted=0, fixes=0, fix_churn=0.0))
            a["commits"] += 1
            a["recent"] += age <= RECENT_DAYS * DAY
            a["churn"] += weight
            a["added"] += f.added
            a["deleted"] += f.deleted
            if fix:
                a["fixes"] += 1
                a["fix_churn"] += weight
    return {p: FileStats(path=p, **a) for p, a in acc.items()}


def hotspots(stats: dict[str, FileStats], code_files: int) -> list[str]:
    slots = math.ceil(code_files * HOTSPOT_TOP)
    production = (s for s in stats.values() if not is_test(PurePosixPath(s.path)))
    ranked = sorted(production, key=lambda s: (-s.churn, s.path))[:slots]
    return [s.path for s in ranked if s.commits >= HOTSPOT_MIN_COMMITS and s.recent >= HOTSPOT_MIN_RECENT]


def bug_magnets(stats: dict[str, FileStats]) -> list[str]:
    magnets = [s for s in stats.values() if s.fixes >= MAGNET_MIN_FIXES]
    return [s.path for s in sorted(magnets, key=lambda s: (-s.fix_churn, s.path))]
