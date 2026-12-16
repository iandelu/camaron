"""What git risk measures: the constants, a commit as the log gives it, and the settings a project may override."""
from __future__ import annotations

from dataclasses import dataclass

DAY = 86_400
MONTH = 2_629_800
HALF_LIFE_DAYS = 90
RECENT_DAYS = 90
HOTSPOT_TOP = 0.05
HOTSPOT_MIN_COMMITS = 3
HOTSPOT_MIN_RECENT = 1
TOO_LITTLE = 10
MAGNET_MIN_FIXES = 3
MAGNETS_LISTED = 5
OWNED_SHARE = 0.5


@dataclass(frozen=True)
class FileChange:
    path: str
    old_path: str | None
    added: int
    deleted: int


@dataclass(frozen=True)
class Commit:
    sha: str
    time: int
    email: str
    name: str
    subject: str
    files: tuple[FileChange, ...]


def _strings(value) -> tuple[str, ...]:
    items = [value] if isinstance(value, str) else value if isinstance(value, (list, tuple)) else ()
    return tuple(s for v in items if v is not None and (s := str(v).strip()))


@dataclass(frozen=True)
class Settings:
    months: int = 6
    ownership_months: int = 24
    exclude: tuple[str, ...] = ()
    fix_words: tuple[str, ...] = ()
    aliases: tuple[tuple[str, ...], ...] = ()
    bots: tuple[str, ...] = ()

    @classmethod
    def from_raw(cls, raw: dict | None) -> "Settings":
        raw = raw if isinstance(raw, dict) else {}
        defaults = cls()
        aliases = raw.get("aliases")
        groups = tuple(_strings(g) for g in aliases) if isinstance(aliases, (list, tuple)) else ()
        return cls(
            months=_months(raw.get("months"), defaults.months),
            ownership_months=_months(raw.get("ownership_months"), defaults.ownership_months),
            exclude=_strings(raw.get("exclude")),
            fix_words=_strings(raw.get("fix_words")),
            aliases=tuple(g for g in groups if g),
            bots=_strings(raw.get("bots")),
        )


def _months(value, default: int) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else default
