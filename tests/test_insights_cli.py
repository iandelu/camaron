import json
import os
import shutil
import subprocess
import sys

from conftest import KIT_DIR

from lib.app import insights_query

KNOWN = {"api": {"src/A.java": {}, "src/a.java": {}, "src/B.java": {}}, "API": {"x": {}}, "web": {"w/Main.js": {}}}


def cli(kit, *args):
    env = {**os.environ, "CAMARONES_ROOT": str(kit.root)}
    return subprocess.run([sys.executable, str(KIT_DIR / "camarones.py"), "insights", *args], env=env,
                          capture_output=True, text=True, encoding="utf-8")


def test_insights_runs_and_prints_one_line_per_repo(measured):
    r = cli(measured)
    assert r.returncode == 0, r.stderr
    assert "api: 1 hotspot" in r.stdout and "web: too little history" in r.stdout


def test_a_run_prints_its_line_on_a_cache_hit_too(measured):
    r = cli(measured, "--repo", "api")
    assert r.returncode == 0 and "api: 1 hotspot" in r.stdout and "web:" not in r.stdout


def test_risk_matches_exactly_then_ignoring_case(measured):
    f = json.loads(cli(measured, "risk", "API:src/main/java/a/a.java", "--json").stdout)["files"][0]
    assert (f["repo"], f["path"], f["owner_name"], f["hotspot"]) == ("api", "src/main/java/a/A.java", "Ana Ruiz", True)


def test_a_missing_file_is_listed_apart(measured):
    out = json.loads(cli(measured, "risk", "api:nope.java", "--json").stdout)
    assert out["missing"] == ["api:nope.java"] and out["files"] == []


def test_risk_before_any_run_says_unmeasured(kit):
    assert json.loads(cli(kit, "risk", "--repo", "web", "--json").stdout)["unmeasured"] == ["web"]


def test_a_target_in_an_unmeasured_repo_is_unmeasured_once_and_not_missing(kit):
    out = json.loads(cli(kit, "risk", "web:a.js", "web:b.js", "--json").stdout)
    assert out["unmeasured"] == ["web"] and out["missing"] == []


def test_risk_without_json_says_what_it_could_not_answer(measured):
    r = cli(measured, "risk", "api:nope.java", "api:src/main/java/a/A.java")
    assert "api:src/main/java/a/A.java  hotspot" in r.stdout and "bus factor 1" in r.stdout
    assert "not a code file at the last measure: api:nope.java" in r.stdout
    assert "not found: api:nope.java" not in r.stdout


def test_a_target_of_a_repo_that_does_not_exist_says_so(measured):
    r = cli(measured, "risk", "nope:x.java")
    assert "not found: nope:x.java (no such repo)" in r.stdout


def test_risk_without_json_points_to_the_run_for_an_unmeasured_repo(kit):
    r = cli(kit, "risk", "--repo", "web")
    assert "web: not measured, run `camaron insights`" in r.stdout


def test_risk_over_several_repos_joins_the_lists(measured):
    out = json.loads(cli(measured, "risk", "--repo", "api", "--repo", "web", "--json").stdout)
    assert [f["repo"] for f in out["files"]] == ["api"] and out["unmeasured"] == []


def test_an_unknown_repo_is_refused_for_both_actions(measured):
    for args in (("--repo", "../api"), ("risk", "--repo", "../api"), ("risk", "--repo", "nope", "--json")):
        r = cli(measured, *args)
        assert r.returncode == 2 and "unknown repo" in r.stderr and "repos: api" in r.stderr, args


def test_a_target_of_an_unknown_repo_is_missing_and_reaches_no_path(measured):
    out = measured.services.insights_query.risk(["../api:x.java", "nope:x.java"])
    assert out["missing"] == ["../api:x.java", "nope:x.java"] and out["unmeasured"] == []


def test_resolve_reads_a_backslash_as_a_slash():
    assert insights_query.resolve("web:w\\Main.js", KNOWN) == ("web", "w/Main.js")


def test_resolve_prefers_the_exact_match():
    assert insights_query.resolve("api:src/a.java", KNOWN) == ("api", "src/a.java")
    assert insights_query.resolve("API:x", KNOWN) == ("API", "x")


def test_resolve_ignores_case_only_when_one_file_fits():
    assert insights_query.resolve("WEB:W/main.JS", KNOWN) == ("web", "w/Main.js")
    assert insights_query.resolve("api:SRC/b.java", KNOWN) == ("api", "src/B.java")
    assert insights_query.resolve("api:SRC/A.JAVA", KNOWN) is None


def test_resolve_gives_none_for_two_repos_that_differ_by_case_only():
    assert insights_query.resolve("Api:x", KNOWN) is None


def test_resolve_gives_none_without_a_repo_or_a_file():
    assert insights_query.resolve("nocolon", KNOWN) is None
    assert insights_query.resolve("web:nope", KNOWN) is None


def test_risk_answers_every_target_whatever_repo_says(measured):
    out = measured.services.insights_query.risk(["api:src/main/java/a/A.java", "web:nope.js"], "web")
    assert [f["repo"] for f in out["files"]] == ["api"] and out["missing"] == ["web:nope.js"]


def test_the_cli_refuses_files_with_repo(measured):
    r = cli(measured, "risk", "api:src/main/java/a/A.java", "--repo", "api")
    assert r.returncode == 2 and "give files or --repo, not both" in r.stderr and r.stdout == ""


def test_an_old_format_cache_is_unmeasured(measured):
    cache = measured.root / ".camarones/.cache/insights/api.json"
    data = json.loads(cache.read_text(encoding="utf-8"))
    cache.write_text(json.dumps({"format": 0, "repo": data["repo"]}), encoding="utf-8")
    for out in (measured.services.insights_query.risk([], "api"),
                measured.services.insights_query.risk(["api:src/main/java/a/A.java"])):
        assert out["unmeasured"] == ["api"] and out["files"] == [] and out["missing"] == []


def test_targets_are_answered_whatever_the_repo_name(measured):
    q = measured.services.insights_query.risk
    out = q(["api:src/main/java/a/A.java"], "nope")
    assert [f["repo"] for f in out["files"]] == ["api"] and out["missing"] == []
    assert q([], "nope")["missing"] == ["nope"]


def test_run_json_is_one_json_document_on_a_hit_and_on_a_measure(measured):
    for _ in range(2):
        r = cli(measured, "--json")
        assert r.returncode == 0, r.stderr
        assert set(json.loads(r.stdout)) == {"repos", "pages"}
        shutil.rmtree(measured.root / ".camarones/.cache/insights")


def test_one_bad_repo_of_three_leaves_two_measured_and_exits_1(measured):
    (measured.ws / "web" / ".git" / "HEAD").write_text("garbage\n", encoding="utf-8")
    r = cli(measured, "--json")
    out = json.loads(r.stdout)
    assert r.returncode == 1
    assert "reason" in out["repos"]["web"] and "files" in out["repos"]["api"] and "files" in out["repos"]["worker"]


def test_a_repo_that_is_not_cloned_is_not_a_failure(kit):
    from fixtures.insights import add_repo
    add_repo(kit, "ghost")
    assert cli(kit).returncode == 0


def test_counts_read_as_plain_english(measured):
    from fixtures.insights import commit
    commit(measured.ws / "api", when="2028-01-01T10:00:00Z", files={"src/Old.java": "x\n"}, msg="feat: old")
    commit(measured.ws / "api", when="2031-03-13T10:00:00Z", files={"src/One.java": "x\n"}, msg="fix: one")
    commit(measured.ws / "api", when="2031-03-14T10:00:00Z", files={"src/Two.java": "x\n"}, msg="fix: two")
    commit(measured.ws / "api", when="2031-03-15T10:00:00Z", files={"src/Two.java": "y\n"}, msg="fix: two again")
    assert cli(measured).returncode == 0
    lines = cli(measured, "risk", "api:src/Old.java", "api:src/One.java", "api:src/Two.java").stdout.splitlines()
    assert [l.split("  ", 1)[1].split(" · bus")[0] for l in lines] == ["ok · 0 commits · 0 fixes", "ok · 1 commit · 1 fix",
                                                      "ok · 2 commits · 2 fixes"]


def test_a_project_with_no_repos_says_so_on_stderr(kit):
    ws = kit.services.workspace.workspace()
    ws["repos"] = []
    kit.services.workspace.save_workspace(ws)
    r = cli(kit)
    assert r.returncode == 0 and r.stdout == "" and "camaron detect" in r.stderr
    j = cli(kit, "--json")
    assert j.returncode == 0 and json.loads(j.stdout)["repos"] == {} and "camaron detect" in j.stderr


def test_a_stray_argument_is_refused_and_names_repo(measured):
    for args in (("run", "api"), ("api",), ("risk", "api:src/main/java/a/A.java", "--repo", "api")):
        r = cli(measured, *args)
        assert r.returncode == 2, args
    assert "--repo api" in cli(measured, "run", "api").stderr
    assert "--repo api" in cli(measured, "api").stderr


def test_the_help_and_the_usage_line_keep_run_and_risk(measured):
    assert "{run,risk}" in cli(measured, "--help").stdout
    r = cli(measured, "api")
    assert "{run,risk}" in r.stderr and "unexpected argument api: to pick a repo, give --repo api" in r.stderr


def test_a_path_with_no_repo_is_told_to_use_repo_colon_path(measured):
    r = cli(measured, "risk", "src/A.java")
    assert "give it as repo:path" in r.stdout and "no such repo" not in r.stdout
