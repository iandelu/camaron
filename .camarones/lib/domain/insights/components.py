"""Which component a code file belongs to: a module of a multi-module repo, else the first package under the root."""
from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import PurePosixPath

CODE_EXT = {".java", ".kt", ".kts", ".scala", ".groovy", ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".cs",
            ".rb", ".php", ".rs", ".swift", ".dart", ".vue", ".svelte"}
SOURCE_ROOTS = {"main", "java", "kotlin", "scala", "groovy", "python", "typescript", "javascript", "app", "lib"}
TEST_PART = {"test", "tests", "__tests__", "spec", "specs", "testfixtures", "it", "cypress", "e2e"}
TEST_NAME = re.compile(r"(Tests?|IT|Spec)\.\w+$|(^|[._-])(?i:tests?|spec)\.\w+$|\.(cy|e2e)\.\w+$|^(?i:test)_")
ROOT, OTHER = "(root)", "(other)"


def is_test(path: PurePosixPath) -> bool:
    return any(p.lower() in TEST_PART for p in path.parts[:-1]) or bool(TEST_NAME.search(path.name))


def split(path: PurePosixPath) -> tuple[str, list[str]]:
    """(module, package parts): `svc-core/src/main/java/a/b/X.java` → ("svc-core", ["a", "b"])."""
    parts = list(path.parts[:-1])
    if "src" in parts:
        i = parts.index("src")
        module, rest = "/".join(parts[:i]), parts[i + 1:]
        while rest and rest[0] in SOURCE_ROOTS:
            rest = rest[1:]
        return module, rest
    return "", parts


def is_code(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() in CODE_EXT


def _package(path: PurePosixPath) -> list[str]:
    parts = split(path)[1]
    while parts and (parts[0].lower() in TEST_PART or parts[0] in SOURCE_ROOTS):
        parts = parts[1:]
    return parts


def _common(lists: list[list[str]]) -> list[str]:
    prefix = lists[0]
    for other in lists[1:]:
        n = 0
        while n < min(len(prefix), len(other)) and prefix[n] == other[n]:
            n += 1
        prefix = prefix[:n]
    return prefix


def components(paths: Iterable[str]) -> dict[str, str]:
    files = {p: PurePosixPath(p) for p in paths if is_code(p)}
    if not files:
        return {}
    modules = {p: split(pp)[0] for p, pp in files.items()}
    if len({m for m in modules.values() if m}) >= 2:
        return {p: m or ROOT for p, m in modules.items()}
    under_src = {p for p, pp in files.items() if "src" in pp.parts[:-1]}
    counted = under_src or set(files)
    sources = [p for p in counted if not is_test(files[p])] or list(counted)
    root = _common([_package(files[p]) for p in sources])
    out: dict[str, str] = {}
    for p, pp in files.items():
        parts = _package(pp)
        if p not in counted or parts[:len(root)] != root:
            out[p] = OTHER
        else:
            out[p] = parts[len(root)] if len(parts) > len(root) else ROOT
    return out
