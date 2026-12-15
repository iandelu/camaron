"""Answers about the risk of files, read from the per-repo results `insights` cached. Reads only; it measures nothing."""
from __future__ import annotations

from collections.abc import Sequence

from lib.app import insights, services

LIMIT = 20
_KEYS = ("hotspot", "commits", "churn", "fixes", "magnet", "test", "component")
_OWNER = ("owner", "owner_name", "share", "declared")


def _pick(name: str, options) -> str | None:
    options = list(options)
    if name in options:
        return name
    folded = [o for o in options if o.casefold() == name.casefold()]
    return folded[0] if len(folded) == 1 else None


def _split(target: str) -> tuple[str, str] | None:
    repo, sep, path = target.replace("\\", "/").partition(":")
    return (repo, path) if sep and repo and path else None


def resolve(target: str, known: dict[str, dict]) -> tuple[str, str] | None:
    parts = _split(target)
    if parts is None:
        return None
    repo = _pick(parts[0], known)
    path = _pick(parts[1], known[repo]) if repo is not None else None
    return (repo, path) if path is not None else None


def _entry(repo: str, path: str, result: dict) -> dict:
    f = result["files"][path]
    parts = result["components"].get(f["component"]) or {}
    return {"repo": repo, "path": path, **{k: f[k] for k in _KEYS}, "bus_factor": parts.get("bus_factor"),
            **{k: f[k] for k in _OWNER}}


def _listing(repo: str, result: dict, cap: int) -> list[dict]:
    files = result["files"]
    hot = sorted(result["hotspots"], key=lambda p: (-files[p]["churn"], p))
    rest = sorted((p for p in result["magnets"] if p not in hot), key=lambda p: (-files[p]["churn"], p))
    return [_entry(repo, p, result) for p in (hot + rest)[:cap]]


def risk(targets: Sequence[str] = (), repo: str | None = None) -> dict:
    names = services.current().workspace.repo_names()
    scope = _pick(repo, names) if repo is not None else None
    out: dict = {"files": [], "missing": [], "unmeasured": []}
    if repo is not None and scope is None:
        out["missing"] = list(targets) or [repo]
        return out
    cache = {n: insights.load(n) for n in names}

    def unmeasured(n: str) -> None:
        if n not in out["unmeasured"]:
            out["unmeasured"].append(n)

    if targets:
        known = {n: r["files"] for n, r in cache.items() if r}
        for t in targets:
            parts = _split(t)
            name = _pick(parts[0], names) if parts else None
            if name is None:
                out["missing"].append(t)
            elif scope is not None and name != scope:
                continue
            elif cache[name] is None:
                unmeasured(name)
            elif (hit := resolve(t, {name: known[name]})) is None:
                out["missing"].append(t)
            else:
                out["files"].append(_entry(*hit, cache[name]))
        return out

    for n in [scope] if scope else names:
        if cache[n] is None:
            unmeasured(n)
        elif scope:
            out["files"] += _listing(n, cache[n], LIMIT)
        else:
            out["files"] += [_entry(n, p, cache[n]) for p in cache[n]["hotspots"]]
    if not scope:
        out["files"].sort(key=lambda e: (-e["churn"], e["repo"], e["path"]))
        del out["files"][LIMIT:]
    return out
