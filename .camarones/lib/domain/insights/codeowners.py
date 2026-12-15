"""CODEOWNERS rules as GitHub and GitLab read them: text in, rules out, the last match wins. A GitLab section line
(`[Name] @owners`, `[Name][2] @owners`, `^[Name] @owners`) gives its owners to the rules after it that list none, until
the next section line; a section line with no owners clears them."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Sequence

LOCATIONS = (".github/CODEOWNERS", ".gitlab/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")


@dataclass(frozen=True)
class Rule:
    pattern: str
    owners: tuple[str, ...]


_SECTION = re.compile(r"\^?\[[^\]]*\](?:\[\d*\])?(?=[\s@]|\Z)(.*)\Z")


def _owners(tokens: list[str]) -> tuple[str, ...]:
    owners = []
    for token in tokens:
        if token.startswith("#"):
            break
        owners.append(token)
    return tuple(owners)


def parse(text: str) -> list[Rule]:
    rules = []
    default: tuple[str, ...] = ()
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if section := _SECTION.match(line):
            default = tuple(o for o in _owners(section.group(1).split()) if "@" in o)
            continue
        pattern, rest = _split_pattern(line)
        rules.append(Rule(pattern, _owners(rest) or default))
    return rules


def _split_pattern(line: str) -> tuple[str, list[str]]:
    i = 0
    while i < len(line) and not line[i].isspace():
        i += 2 if line[i] == "\\" else 1
    return line[:i], line[i:].split()


@lru_cache(maxsize=None)
def _regex(pattern: str) -> re.Pattern[str]:
    folder = pattern.endswith("/")
    body = pattern.rstrip("/")
    anchored = body.startswith("/") or "/" in body
    body = body.lstrip("/")
    out = []
    wild = False
    i = 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body):
            out.append(re.escape(body[i + 1]))
            i += 2
        elif body.startswith("**/", i):
            out.append("(?:.*/)?")
            wild = False
            i += 3
        elif body.startswith("/**", i) and i + 3 == len(body):
            out.append("/.*")
            wild = True
            i += 3
        elif body.startswith("**", i):
            out.append(".*")
            wild = True
            i += 2
        elif body[i] == "*":
            out.append("[^/]*")
            wild = True
            i += 1
        elif body[i] == "?":
            out.append("[^/]")
            wild = True
            i += 1
        else:
            out.append(re.escape(body[i]))
            wild = wild and body[i] != "/"
            i += 1
    prefix = "" if anchored else "(?:.*/)?"
    # GitHub: a wildcard in the last segment stays in its folder, unlike gitignore.
    suffix = "/.*" if folder else "" if wild else "(?:/.*)?"
    return re.compile(prefix + "".join(out) + suffix + r"\Z", re.DOTALL)


def matches(pattern: str, path: str) -> bool:
    return _regex(pattern).match(path.lstrip("/")) is not None


def owners_of(path: str, rules: Sequence[Rule]) -> tuple[str, ...]:
    for rule in reversed(rules):
        if matches(rule.pattern, path):
            return rule.owners
    return ()
