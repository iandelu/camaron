import json

import pytest

from fixtures.builder import git
from fixtures.insights import add_repo, commit, history

QUIET = {"log": lambda _: None}
A = "src/main/java/a/A.java"


def measure(kit, name):
    return kit.services.insights.run([name], **QUIET)["repos"][name]


def test_a_repo_is_measured_and_cached(kit):
    history(kit.ws / "api")
    res = measure(kit, "api")
    assert res["files"][A]["hotspot"] and res["magnets"] == [A] and not res["too_little"]
    cached = json.loads((kit.root / ".camarones/.cache/insights/api.json").read_text(encoding="utf-8"))
    assert cached == res


def test_the_cache_is_reused_while_the_stamp_matches(kit, monkeypatch):
    history(kit.ws / "api")
    first = measure(kit, "api")
    monkeypatch.setattr(kit.services.git_history, "log", lambda *a: pytest.fail("the log was read again"))
    assert measure(kit, "api") == first


def test_a_fresh_repo_reads_too_little_history(kit):
    (kit.ws / "fresh").mkdir(); git(kit.ws / "fresh", "init", "-q", "-b", "main"); add_repo(kit, "fresh")
    res = measure(kit, "fresh")
    assert res["too_little"] and (res["commits"], res["hotspots"], res["magnets"]) == (0, [], [])


def test_a_shallow_clone_is_measured_without_error(kit):
    history(kit.ws / "api")
    git(kit.ws, "clone", "-q", "--depth", "1", (kit.ws / "api").as_uri(), "shallow"); add_repo(kit, "shallow")
    res = measure(kit, "shallow")
    assert res["too_little"] and res["commits"] == 1 and res["code_files"] >= 1


def test_a_repo_with_no_code_files_reads_none(kit):
    (kit.ws / "charts").mkdir(); git(kit.ws / "charts", "init", "-q", "-b", "main"); add_repo(kit, "charts")
    for day in range(1, 13):
        commit(kit.ws / "charts", when=f"2031-03-{day:02d}T10:00:00Z", files={"values.yaml": f"v: {day}\n"},
               msg="chore: bump")
    res = measure(kit, "charts")
    assert (res["code_files"], res["hotspots"], res["components"]) == (0, [], {})


def test_a_repo_that_is_not_cloned_is_skipped(kit):
    add_repo(kit, "ghost")
    out = kit.services.insights.run(**QUIET)["repos"]
    assert out["ghost"] == {"skipped": "not cloned"} and "files" in out["api"]


def test_a_bot_never_owns_a_file_end_to_end(kit):
    for day in (1, 2, 3):
        commit(kit.ws / "api", when=f"2031-03-0{day}T10:00:00Z", files={"src/B.java": f"v{day}\n" * 50},
               msg="chore: bump", name="renovate[bot]", email="bot@renovate.io")
    commit(kit.ws / "api", when="2031-03-04T10:00:00Z", files={"src/B.java": "mine\n"}, msg="feat: b")
    f = measure(kit, "api")["files"]["src/B.java"]
    assert (f["commits"], f["owner"], f["share"]) == (4, "ana@acme.io", 1.0)     # the bot's commits add churn


def test_names_reach_the_cache_only_as_owner_name(kit):
    history(kit.ws / "api")
    f = measure(kit, "api")["files"][A]
    assert (f["owner"], f["owner_name"]) == ("ana@acme.io", "Ana Ruiz")


def test_a_project_with_no_insights_key_and_no_graph_runs(kit):
    assert "insights" not in kit.services.workspace.workspace()
    assert "files" in kit.services.insights.run(**QUIET)["repos"]["web"]


def _bytes(kit):
    return {p: p.read_bytes() for p in sorted((kit.root / "docs").rglob("quality/insights/*.md"))}


def test_a_run_on_one_repo_leaves_every_page_as_it_was(measured):
    before = _bytes(measured)
    out = measured.services.insights.run(["api"], **QUIET)
    assert list(out["repos"]) == ["api"]
    assert _bytes(measured) == before


def test_a_repo_with_no_cache_keeps_its_estate_row_and_its_page(measured):
    (measured.root / ".camarones/.cache/insights/web.json").unlink()
    web = next(p for p in _bytes(measured) if p.name == "web.md" and "i18n" not in p.parts)
    before = web.read_bytes()
    measured.services.insights.run(["api"], **QUIET)
    estate = next(p for p in _bytes(measured) if p.name == "index.md" and "i18n" not in p.parts)
    assert "| web | not measured |" in estate.read_text(encoding="utf-8")
    assert web.read_bytes() == before


def test_a_stale_format_in_the_cache_is_not_shown_for_a_repo_not_asked_for(measured):
    cache = measured.root / ".camarones/.cache/insights/web.json"
    data = json.loads(cache.read_text(encoding="utf-8"))
    cache.write_text(json.dumps({**data, "format": 0}), encoding="utf-8")
    measured.services.insights.run(["api"], **QUIET)
    estate = next(p for p in _bytes(measured) if p.name == "index.md" and "i18n" not in p.parts)
    assert "| web | not measured |" in estate.read_text(encoding="utf-8")
