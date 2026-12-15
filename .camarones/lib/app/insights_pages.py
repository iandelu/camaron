"""The insights pages: one for the estate and one per repo, in English and in the project's other languages.
They name no person and carry no timestamp, so the same commits write the same bytes."""
from __future__ import annotations

import posixpath
from datetime import datetime, timezone
from pathlib import Path

from lib.app import services
from lib.common import DOCS
from lib.domain.docs import frontmatter
from lib.domain.insights.model import (HALF_LIFE_DAYS, HOTSPOT_MIN_COMMITS, HOTSPOT_MIN_RECENT, HOTSPOT_TOP,
                                       MAGNET_MIN_FIXES, MAGNETS_LISTED, RECENT_DAYS, TOO_LITTLE)
from lib.ports import Log

ESTATE = "quality/insights/index.md"
HOTSPOTS_LISTED = 20
UNCOVERED_LISTED = 10

TEXT = {
    "en": {
        "estate_title": "Insights",
        "estate_desc": "Where the code changes most, where it breaks most and where knowledge rests on one person, "
                       "repo by repo, measured from git.",
        "repo_title": "Insights: {repo}",
        "repo_desc": "Hotspots, bug magnets and ownership of {repo}, measured from its git history.",
        "estate_tldr": "Repos measured: {repos}. Hotspots: {hotspots}. Bug magnets: {magnets}. Components that rest on "
                       "one person: {single} of {total}.",
        "estate_none": "No repo is measured yet.",
        "repos": "Repos",
        "estate_cols": ("Repo", "Indexed commit", "Commits in the window", "Hotspots", "Bug magnets",
                        "Components on one person"),
        "of": "{a} of {b}",
        "skipped": {"not cloned": "not cloned", "not measured": "not measured"},
        "tldr": "Hotspots: {hotspots}. Bug magnets: {magnets}. Components that rest on one person: {single} of {total}.",
        "tldr_nocomp": "Hotspots: {hotspots}. Bug magnets: {magnets}.",
        "tldr_little": "Too little history to rank files: {commits} in the last {months}. The ranking needs "
                       f"{TOO_LITTLE} commits.",
        "tldr_nocode": "No code files in this repo, so there is nothing to rank.",
        "head_line": "Commit {sha} · {commits} in {the} {months} to {date}",
        "the": ("the", "the"),
        "head_none": "No commits yet.",
        "hotspots": "Hotspots",
        "hotspots_lede": "Production files that change a lot and keep changing. Sorted by churn.",
        "hot_cols": ("File", "Commits", "Lines changed"),
        "magnets": "Bug magnets",
        "magnets_lede": "Code files with the most fix commits.",
        "magnet_cols": ("File", "Fix commits", "Commits"),
        "none": "None.",
        "more": "and {n} more.",
        "ownership": "Ownership",
        "own_cols": ("Measure", "Count", "Share"),
        "own_files": "Code files with an owner",
        "own_single": "Components resting on one person",
        "uncovered_components": "Components no rule covers",
        "uncovered_hotspots": "Hotspots no rule covers",
        "measured": "How this is measured",
        "m_window": "Window: the {months} to the newest commit. Ownership looks back {own}.",
        "m_churn": f"Churn: each commit that changes a file adds 0.5 to the power of its age in days divided by "
                   f"{HALF_LIFE_DAYS}. A change today counts 1. A change {HALF_LIFE_DAYS} days old counts 0.5.",
        "m_hotspot": f"Hotspot: a production file in the top {HOTSPOT_TOP * 100:.0f} % by churn, with at least "
                     f"{HOTSPOT_MIN_COMMITS} commits and {HOTSPOT_MIN_RECENT} in the last {RECENT_DAYS} days. "
                     f"Tests are never hotspots.",
        "m_magnet": f"Bug magnet: a code file with at least {MAGNET_MIN_FIXES} fix commits. The ranking uses the "
                    f"same decay.",
        "m_fix": "Fix commit: its type is fix or hotfix, or its subject holds fix, fixes, fixed, bug, bugfix or "
                 "hotfix. Words in insights.fix_words count too.",
        "m_owner": "Owner: the one person who changed at least half of a file's lines in the ownership window. "
                   "Bots never own. One person under two emails counts once.",
        "m_bus": "Bus factor: the fewest people who own more than half of a component's owned files.",
        "m_declared": "Covered: CODEOWNERS or catalog-info.yaml names an owner for the file.",
        "unit": {"commit": ("commit", "commits"), "month": ("month", "months"), "hotspot": ("hotspot", "hotspots"),
                 "magnet": ("bug magnet", "bug magnets"), "repo": ("repo", "repos")},
    },
    "es": {
        "estate_title": "Insights",
        "estate_desc": "Dónde cambia más el código, dónde se rompe más y dónde el conocimiento depende de una sola "
                       "persona, repo por repo, medido desde git.",
        "repo_title": "Insights: {repo}",
        "repo_desc": "Puntos calientes, imanes de bugs y propiedad del código de {repo}, medidos desde su historial "
                     "de git.",
        "estate_tldr": "Repos medidos: {repos}. Puntos calientes: {hotspots}. Imanes de bugs: {magnets}. "
                       "Componentes que dependen de una sola persona: {single} de {total}.",
        "estate_none": "Todavía no hay ningún repo medido.",
        "repos": "Repos",
        "estate_cols": ("Repo", "Commit indexado", "Commits en la ventana", "Puntos calientes", "Imanes de bugs",
                        "Componentes en una sola persona"),
        "of": "{a} de {b}",
        "skipped": {"not cloned": "sin clonar", "not measured": "sin medir"},
        "tldr": "Puntos calientes: {hotspots}. Imanes de bugs: {magnets}. Componentes que dependen de una sola "
                "persona: {single} de {total}.",
        "tldr_nocomp": "Puntos calientes: {hotspots}. Imanes de bugs: {magnets}.",
        "tldr_little": "Historial insuficiente para ordenar ficheros: {commits} en {months}. El ranking pide "
                       f"{TOO_LITTLE} commits.",
        "tldr_nocode": "Este repo no tiene ficheros de código, así que no hay nada que ordenar.",
        "head_line": "Commit {sha} · {commits} en {the} {months} hasta el {date}",
        "the": ("el", "los"),
        "head_none": "Todavía no hay commits.",
        "hotspots": "Puntos calientes",
        "hotspots_lede": "Ficheros de producción que cambian mucho y siguen cambiando. Ordenados por churn.",
        "hot_cols": ("Fichero", "Commits", "Líneas cambiadas"),
        "magnets": "Imanes de bugs",
        "magnets_lede": "Ficheros de código con más commits de arreglo.",
        "magnet_cols": ("Fichero", "Commits de arreglo", "Commits"),
        "none": "Ninguno.",
        "more": "y {n} más.",
        "ownership": "Propiedad",
        "own_cols": ("Medida", "Cantidad", "Proporción"),
        "own_files": "Ficheros de código con responsable",
        "own_single": "Componentes que dependen de una sola persona",
        "uncovered_components": "Componentes que ninguna regla cubre",
        "uncovered_hotspots": "Puntos calientes que ninguna regla cubre",
        "measured": "Cómo se mide",
        "m_window": "Ventana: {months} hasta el último commit. La propiedad mira {own} atrás.",
        "m_churn": f"Churn: cada commit que toca un fichero suma 0,5 elevado a su antigüedad en días dividida entre "
                   f"{HALF_LIFE_DAYS}. Un cambio de hoy vale 1. Uno de hace {HALF_LIFE_DAYS} días vale 0,5.",
        "m_hotspot": f"Punto caliente: un fichero de producción en el {HOTSPOT_TOP * 100:.0f} % superior por churn, "
                     f"con al menos {HOTSPOT_MIN_COMMITS} commits y {HOTSPOT_MIN_RECENT} en los últimos {RECENT_DAYS} "
                     f"días. Los tests nunca son puntos calientes.",
        "m_magnet": f"Imán de bugs: un fichero de código con al menos {MAGNET_MIN_FIXES} commits de arreglo. El "
                    f"orden usa el mismo decaimiento.",
        "m_fix": "Commit de arreglo: su tipo es fix o hotfix, o su asunto contiene fix, fixes, fixed, bug, bugfix "
                 "o hotfix. Las palabras de insights.fix_words también cuentan.",
        "m_owner": "Responsable: la única persona que cambió al menos la mitad de las líneas de un fichero en la "
                   "ventana de propiedad. Los bots nunca lo son. Una persona con dos emails cuenta una vez.",
        "m_bus": "Bus factor: el mínimo de personas que son responsables de más de la mitad de los ficheros con "
                 "responsable de un componente.",
        "m_declared": "Cubierto: CODEOWNERS o catalog-info.yaml nombra un responsable para el fichero.",
        "unit": {"commit": ("commit", "commits"), "month": ("mes", "meses"),
                 "hotspot": ("punto caliente", "puntos calientes"),
                 "magnet": ("imán de bugs", "imanes de bugs"), "repo": ("repo", "repos")},
    },
}


def _n(t: dict, unit: str, n: int) -> str:
    one, many = t["unit"][unit]
    return f"{n} {one if n == 1 else many}"


def _pct(a: int, b: int) -> str:
    return f"{round(100 * a / b)} %" if b else "—"


def _date(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%d")


def _single(r: dict) -> tuple[int, int]:
    parts = r.get("components") or {}
    return sum(1 for c in parts.values() if c["bus_factor"] == 1), len(parts)


def page_of(repo: str) -> str:
    stem = f"{repo}-repo" if repo.casefold() == "index" else repo
    return f"quality/insights/{stem}.md"


def _table(head: tuple[str, ...], rows: list[list[str]]) -> list[str]:
    return [f"| {' | '.join(head)} |", "|" + "---|" * len(head), *(f"| {' | '.join(r)} |" for r in rows)]


def _bullets(t: dict, items: list[str], cap: int) -> list[str]:
    if not items:
        return [t["none"]]
    out = [f"- `{i}`" for i in items[:cap]]
    return out + ["", t["more"].format(n=len(items) - cap)] if len(items) > cap else out


def _body_estate(results: dict[str, dict], t: dict) -> str:
    measured = {n: r for n, r in results.items() if "skipped" not in r}
    rows = []
    for name, r in results.items():
        if "skipped" in r:
            reason = t["skipped"].get(r["skipped"], r["skipped"])
            rows.append([name, reason, "—", "—", "—", "—"])
            continue
        single, total = _single(r)
        rows.append([f"[{name}]({posixpath.relpath(page_of(name), posixpath.dirname(ESTATE))})", f"`{r['head'][:8]}`" if r["head"] else "—", str(r["commits"]),
                     str(len(r["hotspots"])), str(len(r["magnets"])), t["of"].format(a=single, b=total)])
    if measured:
        singles = [_single(r) for r in measured.values()]
        tldr = t["estate_tldr"].format(
            repos=len(measured), hotspots=sum(len(r["hotspots"]) for r in measured.values()),
            magnets=sum(len(r["magnets"]) for r in measured.values()),
            single=sum(s for s, _ in singles), total=sum(n for _, n in singles))
    else:
        tldr = t["estate_none"]
    lines = [f"# {t['estate_title']}", "", f"> **TL;DR:** {tldr}", "", f"## {t['repos']}", ""]
    return "\n".join(lines + (_table(t["estate_cols"], rows) if rows else [t["none"]]) + [""])


def _tldr_repo(r: dict, t: dict) -> str:
    months = _n(t, "month", r["months"])
    if r["head"] and not r["code_files"]:
        return t["tldr_nocode"]
    if r["too_little"]:
        return t["tldr_little"].format(commits=_n(t, "commit", r["commits"]), months=months)
    single, total = _single(r)
    hot, mag = len(r["hotspots"]), len(r["magnets"])
    if not total:
        return t["tldr_nocomp"].format(hotspots=hot, magnets=mag)
    return t["tldr"].format(hotspots=hot, magnets=mag, single=single, total=total)


def _body_repo(r: dict, t: dict) -> str:
    files = r["files"]
    if r["head"]:
        head = t["head_line"].format(the=t["the"][r["months"] != 1], sha=r["head"][:8], commits=_n(t, "commit", r["commits"]),
                                     months=_n(t, "month", r["months"]), date=_date(r["newest"]))
    else:
        head = t["head_none"]
    lines = [f"# {t['repo_title'].format(repo=r['repo'])}", "", f"> **TL;DR:** {_tldr_repo(r, t)}", "", head, "",
             f"## {t['hotspots']}", "", t["hotspots_lede"], ""]
    hot = r["hotspots"]
    if hot:
        lines += _table(t["hot_cols"], [[f"`{p}`", str(files[p]["commits"]), str(files[p]["added"] + files[p]["deleted"])]
                                        for p in hot[:HOTSPOTS_LISTED]])
        if len(hot) > HOTSPOTS_LISTED:
            lines += ["", t["more"].format(n=len(hot) - HOTSPOTS_LISTED)]
    else:
        lines.append(t["none"])
    mags = r["magnets"]
    lines += ["", f"## {t['magnets']}", "", t["magnets_lede"], ""]
    if mags:
        lines += _table(t["magnet_cols"], [[f"`{p}`", str(files[p]["fixes"]), str(files[p]["commits"])]
                                           for p in mags[:MAGNETS_LISTED]])
        if len(mags) > MAGNETS_LISTED:
            lines += ["", t["more"].format(n=len(mags) - MAGNETS_LISTED)]
    else:
        lines.append(t["none"])
    lines += ["", f"## {t['ownership']}", ""]
    parts = r["components"]
    if parts:
        owned, total = sum(c["owned"] for c in parts.values()), sum(c["files"] for c in parts.values())
        single, count = _single(r)
        lines += _table(t["own_cols"], [[t["own_files"], t["of"].format(a=owned, b=total), _pct(owned, total)],
                                        [t["own_single"], t["of"].format(a=single, b=count), _pct(single, count)]])
    else:
        lines.append(t["none"])
    lines += ["", f"### {t['uncovered_components']}", "", *_bullets(t, r["uncovered_components"], UNCOVERED_LISTED),
              "", f"### {t['uncovered_hotspots']}", "", *_bullets(t, r["uncovered_hotspots"], UNCOVERED_LISTED),
              "", f"## {t['measured']}", ""]
    window = {"months": _n(t, "month", r["months"]), "own": _n(t, "month", r["ownership_months"])}
    lines += [f"- {t['m_window'].format(**window)}"] + [f"- {t[k]}" for k in
                                                       ("m_churn", "m_hotspot", "m_magnet", "m_fix", "m_owner", "m_bus", "m_declared")]
    return "\n".join(lines + [""])


def _fm(title: str, description: str) -> dict:
    return {"type": "quality", "title": title, "description": description, "tags": ["insights"],
            "x-generated": True, "x-owner": "ai"}


def _estate(results: dict[str, dict], lang: str) -> tuple[dict, str]:
    t = TEXT[lang]
    return _fm(t["estate_title"], t["estate_desc"]), _body_estate(results, t)


def _repo(result: dict, lang: str) -> tuple[dict, str]:
    t, name = TEXT[lang], result["repo"]
    return _fm(t["repo_title"].format(repo=name), t["repo_desc"].format(repo=name)), _body_repo(result, t)


def estate(results: dict[str, dict], lang: str) -> str:
    return frontmatter.join_fm(*_estate(results, lang))


def repo(result: dict, lang: str) -> str:
    return frontmatter.join_fm(*_repo(result, lang))


def _kept(f: Path, shown: str, log: Log) -> bool:
    """A page a person owns, confirmed or wrote is theirs: insights stops touching it (as removed._ours does)."""
    if not f.is_file():
        return False
    fm, _ = frontmatter.split_fm(f.read_text(encoding="utf-8"))
    if fm.get("x-owner") == "human":
        log(f"· {shown} is marked x-owner: human: not rewritten; remove x-owner: human to let insights refresh it")
    elif fm.get("x-confirmed"):
        log(f"· {shown} holds x-confirmed: not rewritten; remove x-confirmed to let insights refresh it")
    elif fm.get("x-generated") is not True:
        log(f"· {shown} was not written by the kit: not rewritten; delete it to let insights write it")
    else:
        return False
    return True


def _put(f: Path, text: str) -> bool:
    data = text.encode("utf-8")
    if f.is_file() and f.read_bytes() == data:
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    return True


def write(results: dict[str, dict], log: Log = print, hold: frozenset[str] | set[str] = frozenset()) -> list[Path]:
    ws = services.current().workspace.workspace()
    langs = [l for l in ws["project"].get("translations") or [] if l in TEXT and l != "en"]
    pages = [(ESTATE, lambda lang: _estate(results, lang))]
    pages += [(page_of(n), lambda lang, r=r: _repo(r, lang))
              for n, r in results.items() if "skipped" not in r and n not in hold]
    written: list[Path] = []
    for logical, render in pages:
        f = DOCS / logical
        if _kept(f, logical, log):
            continue
        fm, body = render("en")
        if _put(f, frontmatter.join_fm(fm, body)):
            written.append(f)
        sha = frontmatter.body_sha(body)
        for lang in langs:
            tf = services.current().docs.translation_file(logical, lang)
            if _kept(tf, f"i18n/{lang}/{logical}", log):
                continue
            tfm, tbody = render(lang)
            tfm["x-translation-of"] = {"path": logical, "lang": lang, "body_sha": sha}
            if _put(tf, frontmatter.join_fm(tfm, tbody)):
                written.append(tf)
    return written

