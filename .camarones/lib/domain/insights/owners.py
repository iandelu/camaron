"""Who owns a file: one person per identity, bots left out, and how many people hold a component."""
from __future__ import annotations

import unicodedata
from collections import Counter
from typing import Callable, Iterable, Sequence

from lib.domain.insights.churn import window_start
from lib.domain.insights.model import OWNED_SHARE, Commit


def normal_name(name: str) -> str:
    stripped = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    return " ".join(stripped.casefold().split())


def is_bot(name: str, email: str, bots: Sequence[str]) -> bool:
    known = {b.casefold() for b in bots}
    return name.casefold().endswith("[bot]") or name.casefold() in known or email.casefold() in known


def identities(people: Iterable[tuple[str, str]], aliases: Sequence[Sequence[str]]) -> dict[str, str]:
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(a: str, b: str) -> None:
        parent[find(a)] = find(b)

    by_name: dict[str, str] = {}
    for email, name in people:
        email = email.lower()
        find(email)
        key = normal_name(name)
        if len(key.split()) >= 2:
            join(email, by_name.setdefault(key, email))
    for group in aliases:
        emails = [e.lower() for e in group]
        for other in emails[1:]:
            join(emails[0], other)
    groups: dict[str, list[str]] = {}
    for email in list(parent):
        groups.setdefault(find(email), []).append(email)
    return {email: min(members) for members in groups.values() for email in members}


def file_owners(commits: Sequence[Commit], newest: int, months: int, ident: dict[str, str],
                bots: Sequence[str], rename: Callable[[str], str]) -> dict[str, tuple[str | None, float]]:
    start = window_start(newest, months)
    lines: dict[str, Counter] = {}
    for commit in commits:
        if commit.time < start:
            continue
        bot = is_bot(commit.name, commit.email, bots)
        person = ident.get(commit.email.lower(), commit.email.lower())
        for f in commit.files:
            held = lines.setdefault(rename(f.path), Counter())
            if not bot:
                held[person] += f.added + f.deleted
    out: dict[str, tuple[str | None, float]] = {}
    for path, held in lines.items():
        total = sum(held.values())
        if not total:
            out[path] = (None, 0.0)
            continue
        top = min(held, key=lambda p: (-held[p], p))
        share = held[top] / total
        out[path] = (top if share >= OWNED_SHARE else None, share)
    return out


def bus_factor(owned: dict[str, str]) -> int | None:
    if not owned:
        return None
    counts = sorted(Counter(owned.values()).items(), key=lambda kv: (-kv[1], kv[0]))
    held = 0
    for n, (_, count) in enumerate(counts, 1):
        held += count
        if held * 2 > len(owned):
            return n
    return len(counts)
