"""Git risk of each repo, from its log alone: churn, hotspots, bug magnets, file owners, bus factor and declared
owners. One JSON result per repo, cached under CACHE and reused while the repo's HEAD and the settings stay the same."""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path, PurePosixPath

import yaml

from lib.app import insights_pages, services
from lib.common import CACHE, repo_dir
from lib.core import yamlio
from lib.core.fsutil import retry_busy
from lib.domain.insights import churn, codeowners, components as comp, owners
from lib.domain.insights.model import MONTH, TOO_LITTLE, Settings
from lib.ports import Log
from lib.ports.git_history import GitHistory

FORMAT = 3
DIR = CACHE / "insights"
_CATALOG = ("catalog-info.yaml", "catalog-info.yml")


def settings() -> Settings:
    return Settings.from_raw(services.current().workspace.workspace().get("insights"))


def _settings_sha(cfg: Settings) -> str:
    return hashlib.sha1(json.dumps(asdict(cfg), sort_keys=True).encode("utf-8"), usedforsecurity=False).hexdigest()


def _empty(name: str, sha: str | None, newest: int, cfg: Settings, too_little: bool = True,
           shallow: bool = False) -> dict:
    return {"format": FORMAT, "repo": name, "head": sha, "newest": newest, "shallow": shallow, "months": cfg.months,
            "ownership_months": cfg.ownership_months, "settings_sha": _settings_sha(cfg), "commits": 0,
            "too_little": too_little, "code_files": 0, "files": {}, "hotspots": [], "magnets": [], "components": {},
            "uncovered_components": [], "uncovered_hotspots": [], "catalog_owner": None}


def _shown(git: GitHistory, path: Path, name: str) -> str:
    text = git.show(path, name)
    if text is None:
        raise RuntimeError(f"git could not read {name} at HEAD")
    return text


def _catalog_owner(path: Path, git: GitHistory, tracked: set[str]) -> str | None:
    for name in _CATALOG:
        if name not in tracked:
            continue
        text = _shown(git, path, name)
        try:
            docs = [d for d in yamlio.safe_load_all(text or "") if isinstance(d, dict)]
        except yaml.YAMLError:
            return None
        for data in docs:
            spec = data.get("spec")
            owner = spec.get("owner") if isinstance(spec, dict) else None
            if isinstance(owner, str) and owner.strip():
                return owner.strip()
        return None
    return None


def _rules(path: Path, git: GitHistory, tracked: set[str]) -> list[codeowners.Rule]:
    for location in codeowners.LOCATIONS:
        if location in tracked:
            return codeowners.parse(_shown(git, path, location))
    return []


def measure(name: str, path: Path, cfg: Settings, git: GitHistory) -> dict:
    head = git.head(path)
    if head is None:
        return _empty(name, None, 0, cfg)
    sha, newest = head
    window = max(cfg.months, cfg.ownership_months)
    commits = git.log(path, newest - window * MONTH)
    tracked = set(git.tracked(path))
    code = sorted(p for p in tracked if comp.is_code(p) and not any(fnmatch.fnmatchcase(p, g) for g in cfg.exclude))
    keep = set(code).__contains__
    stats = churn.file_stats(commits, newest, cfg.months, keep, cfg.fix_words, tracked)
    count = churn.in_window(commits, newest, cfg.months)
    too_little = count < TOO_LITTLE
    hot = [] if too_little else churn.hotspots(stats, len(code))
    magnets = [] if too_little else churn.bug_magnets(stats)

    ident = owners.identities(((c.email, c.name) for c in commits), cfg.aliases)
    held = owners.file_owners(commits, newest, cfg.ownership_months, ident, cfg.bots,
                              churn.follow_renames(commits, tracked))
    held = {p: v for p, v in held.items() if keep(p)}
    names: dict[str, str] = {}
    for c in sorted(commits, key=lambda c: c.time):
        names[ident.get(c.email.lower(), c.email.lower())] = c.name

    rules = _rules(path, git, tracked)
    catalog = _catalog_owner(path, git, tracked)

    where = comp.components(code)
    files = {}
    covered = {p: list(codeowners.owners_of(p, rules)) or ([catalog] if catalog else []) for p in code}
    for p in code:
        s = stats.get(p)
        owner, share = held.get(p, (None, 0.0))
        files[p] = {
            "commits": s.commits if s else 0, "recent": s.recent if s else 0,
            "churn": round(s.churn, 4) if s else 0.0, "added": s.added if s else 0,
            "deleted": s.deleted if s else 0, "fixes": s.fixes if s else 0,
            "test": comp.is_test(PurePosixPath(p)), "hotspot": p in hot, "magnet": p in magnets,
            "component": where[p], "owner": owner, "owner_name": names.get(owner) if owner else None,
            "share": round(share, 4), "declared": covered[p],
        }

    grouped: dict[str, list[str]] = {}
    for p in code:
        grouped.setdefault(where[p], []).append(p)
    parts = {}
    for cname in sorted(grouped):
        members = grouped[cname]
        owned = {p: held[p][0] for p in members if p in held and held[p][0]}
        parts[cname] = {"files": len(members), "owned": len(owned), "bus_factor": owners.bus_factor(owned),
                        "declared": sorted({o for p in members for o in covered[p]})}

    result = _empty(name, sha, newest, cfg, too_little, git.shallow(path))
    result.update(commits=count, code_files=len(code), files=files, hotspots=hot, magnets=magnets, components=parts,
                  uncovered_components=[c for c, v in parts.items() if not v["declared"]],
                  uncovered_hotspots=[p for p in hot if not files[p]["declared"]], catalog_owner=catalog)
    return result


def load(repo: str) -> dict | None:
    try:
        data = json.loads((DIR / f"{repo}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("format") == FORMAT else None


def _fresh(cached: dict | None, sha: str | None, shallow: bool, cfg: Settings) -> bool:
    return bool(cached) and (cached.get("head"), cached.get("shallow"), cached.get("months"),
                             cached.get("ownership_months"), cached.get("settings_sha")) == (
        sha, shallow, cfg.months, cfg.ownership_months, _settings_sha(cfg))


def _store(name: str, result: dict) -> None:
    data = (json.dumps(result, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    target = DIR / f"{name}.json"
    if target.is_file() and target.read_bytes() == data:
        return
    DIR.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        retry_busy(lambda: os.replace(tmp, target))
    finally:
        tmp.unlink(missing_ok=True)


def _one(name: str, cfg: Settings, git: GitHistory) -> dict:
    path = repo_dir(name)
    head = git.head(path)
    cached = load(name)
    if _fresh(cached, head[0] if head else None, git.shallow(path) if head else False, cfg):
        return cached
    result = measure(name, path, cfg, git)
    _store(name, result)
    return result


def _reason(e: Exception) -> str:
    lines = [line.strip() for line in str(e).splitlines() if line.strip()]
    return lines[0] if lines else type(e).__name__


def _measured(name: str, cfg: Settings, git: GitHistory) -> dict:
    try:
        return _one(name, cfg, git)
    except Exception as e:                                  # one repo's failure must not stop the others
        return {"skipped": "not measured", "reason": _reason(e)}


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _summary(name: str, r: dict) -> str:
    if r["too_little"]:
        return f"{name}: too little history ({_plural(r['commits'], 'commit')} in {_plural(r['months'], 'month')})"
    parts = r["components"]
    single = sum(1 for c in parts.values() if c["bus_factor"] == 1)
    tail = f"{single} of {len(parts)} components rest on one person" if parts else "no code components"
    return f"{name}: {_plural(len(r['hotspots']), 'hotspot')}, {_plural(len(r['magnets']), 'bug magnet')}, {tail}"


def _estate(asked: dict[str, dict], known: list[str]) -> dict[str, dict]:
    out = {}
    for n in known:
        if n in asked and "reason" not in asked[n]:
            out[n] = asked[n]
            continue
        cached = load(n)
        if cached:
            out[n] = cached
        else:
            out[n] = {"skipped": "not measured" if (repo_dir(n) / ".git").exists() else "not cloned"}
    return out


def run(repos: list[str] | None = None, log: Log = print, pages: bool = True) -> dict:
    svc = services.current()
    cfg = settings()
    known = svc.workspace.repo_names()
    names = [n for n in known if repos is None or n in repos]
    cloned = [n for n in names if (repo_dir(n) / ".git").exists()]
    results: dict[str, dict] = {n: {"skipped": "not cloned"} for n in names}
    if cloned:
        with ThreadPoolExecutor(max_workers=min(8, len(cloned))) as pool:
            for n, r in zip(cloned, pool.map(lambda n: _measured(n, cfg, svc.git_history), cloned)):
                results[n] = r
    for n in names:
        r = results[n]
        log(f"⚠ {n}: not measured: {r['reason']}" if "reason" in r
            else f"{n}: not cloned" if "skipped" in r else _summary(n, r))
    failed = {n for n, r in results.items() if "reason" in r}
    written = insights_pages.write(_estate(results, known), log, hold=failed) if pages else []
    return {"repos": results, "pages": written}
