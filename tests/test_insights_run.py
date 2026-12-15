import json

import pytest

from fixtures.builder import git
from fixtures.insights import add_repo, commit, history, rename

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


def _all_bytes(kit):
    cache = kit.root / ".camarones/.cache/insights"
    return {**{p: p.read_bytes() for p in sorted(cache.glob("*.json"))}, **_bytes(kit)}


def test_a_git_failure_is_reported_and_keeps_the_good_page_and_cache(measured, monkeypatch):
    before = _all_bytes(measured)
    commit(measured.ws / "api", when="2031-03-20T10:00:00Z", files={A: "new\n"}, msg="feat: more")
    lines = []

    def boom(*a):
        raise RuntimeError("fatal: broken pipe\nmore detail")

    monkeypatch.setattr(measured.services.git_history, "log", boom)
    out = measured.services.insights.run(["api"], log=lines.append)
    assert out["repos"]["api"] == {"skipped": "not measured", "reason": "fatal: broken pipe"}
    assert "⚠ api: not measured: fatal: broken pipe" in lines
    assert _all_bytes(measured) == before
    assert "broken pipe" not in "".join(p.read_text(encoding="utf-8") for p in _bytes(measured))


def test_the_estate_row_of_a_failed_repo_shows_its_last_result(measured, monkeypatch):
    commit(measured.ws / "api", when="2031-03-20T10:00:00Z", files={A: "new\n"}, msg="feat: more")
    monkeypatch.setattr(measured.services.git_history, "log", lambda *a: (_ for _ in ()).throw(ValueError()))
    out = measured.services.insights.run(["api"], log=lambda _: None)
    assert out["repos"]["api"]["reason"] == "ValueError"
    estate = next(p for p in _bytes(measured) if p.name == "index.md" and "i18n" not in p.parts)
    assert "[api](api.md)" in estate.read_text(encoding="utf-8")


def test_a_rebased_head_with_an_old_author_time_gives_no_weight_above_one(kit):
    import os
    repo = kit.ws / "api"
    history(repo)
    env = {**os.environ, "GIT_AUTHOR_DATE": "2030-03-01T10:00:00Z", "GIT_COMMITTER_DATE": "2031-03-20T10:00:00Z"}
    (repo / A).write_text("rebased\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: rebased", env=env)
    f = measure(kit, "api")["files"][A]
    assert f["churn"] <= f["commits"]


def test_a_repo_with_no_commits_still_reads_too_little_history_after_the_failure_rules(kit):
    (kit.ws / "fresh").mkdir(); git(kit.ws / "fresh", "init", "-q", "-b", "main"); add_repo(kit, "fresh")
    assert measure(kit, "fresh")["too_little"]


def _page(kit, name="api"):
    return (kit.root / "docs/quality/insights" / f"{name}.md").read_text(encoding="utf-8")


def _measure_now(kit, name="api"):
    ins = kit.services.insights
    return ins.measure(name, kit.ws / name, ins.settings(), kit.services.git_history)


def test_a_file_nobody_touched_in_the_window_answers_with_zeros(kit):
    repo = kit.ws / "api"
    commit(repo, when="2028-01-01T10:00:00Z", files={"src/Old.java": "x\n"}, msg="feat: old")
    history(repo)
    f = measure(kit, "api")["files"]["src/Old.java"]
    assert (f["commits"], f["churn"], f["owner"], f["hotspot"], f["declared"]) == (0, 0.0, None, False, [])
    out = kit.services.insights_query.risk(["api:src/Old.java"])
    assert [e["path"] for e in out["files"]] == ["src/Old.java"] and out["missing"] == []


def test_codeowners_is_read_at_head_not_from_the_working_tree(kit):
    repo = kit.ws / "api"
    history(repo)
    commit(repo, when="2031-03-13T10:00:00Z", files={"CODEOWNERS": "* @team-a\n"}, msg="chore: owners")
    (repo / "CODEOWNERS").write_text("* @team-b\n", encoding="utf-8")
    assert _measure_now(kit)["files"][A]["declared"] == ["@team-a"]
    commit(repo, when="2031-03-14T10:00:00Z", files={"CODEOWNERS": "* @team-b\n"}, msg="chore: owners again")
    assert _measure_now(kit)["files"][A]["declared"] == ["@team-b"]


def test_a_codeowners_that_is_not_tracked_declares_nothing(kit):
    repo = kit.ws / "api"
    history(repo)
    (repo / "CODEOWNERS").write_text("* @team-a\n", encoding="utf-8")
    assert _measure_now(kit)["files"][A]["declared"] == []


def test_a_backstage_file_with_two_documents_keeps_its_owner(kit):
    repo = kit.ws / "api"
    history(repo)
    text = ("kind: Component\nmetadata:\n  name: api\nspec:\n  owner: team-x\n---\nkind: API\nmetadata:\n  name: api-spec\n"
            "spec:\n  type: openapi\n")
    commit(repo, when="2031-03-13T10:00:00Z", files={"catalog-info.yaml": text}, msg="chore: catalog")
    res = _measure_now(kit)
    assert (res["catalog_owner"], res["files"][A]["declared"]) == ("team-x", ["team-x"])


def test_the_owner_is_the_first_document_that_has_one(kit):
    repo = kit.ws / "api"
    history(repo)
    text = "kind: API\nspec:\n  type: openapi\n---\nkind: Component\nspec:\n  owner: team-y\n"
    commit(repo, when="2031-03-13T10:00:00Z", files={"catalog-info.yaml": text}, msg="chore: catalog")
    assert _measure_now(kit)["catalog_owner"] == "team-y"


def test_a_repo_that_is_unshallowed_is_measured_again(kit):
    history(kit.ws / "api")
    git(kit.ws, "clone", "-q", "--depth", "1", (kit.ws / "api").as_uri(), "deep"); add_repo(kit, "deep")
    first = measure(kit, "deep")
    assert first["too_little"] and first["shallow"] is True
    git(kit.ws / "deep", "fetch", "-q", "--unshallow")
    second = measure(kit, "deep")
    assert second["head"] == first["head"] and not second["too_little"] and second["shallow"] is False


def test_a_cache_file_with_broken_utf8_is_measured_again(measured):
    cache = measured.root / ".camarones/.cache/insights/api.json"
    cache.write_bytes(b"\xff\xfe{")
    assert measured.services.insights.load("api") is None
    assert "files" in measure(measured, "api")
    assert json.loads(cache.read_text(encoding="utf-8"))["repo"] == "api"


def test_the_cache_is_written_with_lf_and_leaves_no_temp_file(measured):
    folder = measured.root / ".camarones/.cache/insights"
    assert b"\r" not in (folder / "api.json").read_bytes()
    assert sorted(p.name for p in folder.iterdir()) == ["api.json", "web.json", "worker.json"]


def test_a_settings_change_measures_again(measured):
    ws = measured.services.workspace.workspace()
    ws["insights"] = {"months": 3}
    measured.services.workspace.save_workspace(ws)
    assert measure(measured, "api")["months"] == 3


def test_exclude_crosses_folders_and_ignores_case_on_no_os(kit):
    repo = kit.ws / "api"
    history(repo)
    commit(repo, when="2031-03-13T10:00:00Z", files={"src/test/java/t/T.java": "x\n"}, msg="feat: t")
    ws = kit.services.workspace.workspace()
    ws["insights"] = {"exclude": ["SRC/MAIN/*", "src/test/*"]}
    kit.services.workspace.save_workspace(ws)
    files = measure(kit, "api")["files"]
    assert A in files and "src/test/java/t/T.java" not in files


def test_declared_and_uncovered_reach_the_page(kit):
    repo = kit.ws / "api"
    history(repo)
    commit(repo, when="2031-03-13T10:00:00Z", files={"CODEOWNERS": "/src/main/java/a/ @team-a\n",
                                                     "src/main/java/b/B.java": "x\n"}, msg="chore: owners")
    res = measure(kit, "api")
    assert res["files"][A]["declared"] == ["@team-a"] and res["files"]["src/main/java/b/B.java"]["declared"] == []
    assert "b" in res["uncovered_components"] and "a" not in res["uncovered_components"]
    assert "- `b`" in _page(kit).split("### Components no rule covers")[1].split("###")[0]


def test_a_new_file_at_an_old_name_keeps_its_own_history(kit):
    repo = kit.ws / "api"
    foo, impl = "src/main/java/a/Foo.java", "src/main/java/a/FooImpl.java"
    for day in (1, 2, 3):
        commit(repo, when=f"2031-03-0{day}T10:00:00Z", files={foo: "old\n" * day}, msg="feat: foo")
    rename(repo, foo, impl, when="2031-03-04T10:00:00Z")
    for day in (5, 6):
        commit(repo, when=f"2031-03-0{day}T10:00:00Z", files={foo: "new\n" * day}, msg="feat: new foo")
    files = measure(kit, "api")["files"]
    assert files[foo]["commits"] == 5 and files[impl]["commits"] == 0     # a pure move adds no touch


def test_a_failed_git_show_is_a_failure_not_an_unowned_repo(kit, monkeypatch):
    repo = kit.ws / "api"
    history(repo)
    commit(repo, when="2031-03-13T10:00:00Z", files={"CODEOWNERS": "* @a\n", "catalog-info.yaml": "spec:\n  owner: t\n"},
           msg="chore: owners")
    monkeypatch.setattr(kit.services.git_history, "show", lambda *a: None)
    with pytest.raises(RuntimeError):
        _measure_now(kit)
    out = kit.services.insights.run(["api"], log=lambda _: None)["repos"]["api"]
    assert out["skipped"] == "not measured" and not (kit.root / ".camarones/.cache/insights/api.json").exists()


def test_a_failed_repo_does_not_rewrite_its_page_from_an_older_cache(measured, monkeypatch):
    cache = measured.root / ".camarones/.cache/insights/api.json"
    old = cache.read_bytes()
    commit(measured.ws / "api", when="2031-04-01T10:00:00Z", files={A: "new\n"}, msg="feat: more")
    measure(measured, "api")
    page = measured.root / "docs/quality/insights/api.md"
    newer = page.read_bytes()
    assert newer != old
    cache.write_bytes(old)
    commit(measured.ws / "api", when="2031-04-02T10:00:00Z", files={A: "newer\n"}, msg="feat: even more")
    monkeypatch.setattr(measured.services.git_history, "log", lambda *a: (_ for _ in ()).throw(RuntimeError("x")))
    measured.services.insights.run(["api"], log=lambda _: None)
    assert page.read_bytes() == newer
    estate = (measured.root / "docs/quality/insights/index.md").read_text(encoding="utf-8")
    assert "[api](api.md)" in estate


def test_an_empty_branch_ref_is_an_error_and_a_new_repo_is_not(kit):
    history(kit.ws / "api")
    (kit.ws / "api/.git/refs/heads/main").write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError):
        kit.services.git_history.head(kit.ws / "api")
    (kit.ws / "fresh").mkdir(); git(kit.ws / "fresh", "init", "-q", "-b", "main")
    assert kit.services.git_history.head(kit.ws / "fresh") is None
