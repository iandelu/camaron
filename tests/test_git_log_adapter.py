import pytest

from fixtures.builder import git
from fixtures.insights import commit, epoch, rename
from lib.adapters.git import log as gl


def repo(tmp_path):
    r = tmp_path / "r"; r.mkdir(); git(r, "init", "-q", "-b", "main")
    return r


def test_the_log_reads_numstat_renames_and_odd_paths(tmp_path, isolated_env):
    r = repo(tmp_path)
    commit(r, when="2031-01-01T10:00:00Z", files={"src/Año café.java": "a\nb\n"}, msg="feat: start")
    commit(r, when="2031-01-02T10:00:00Z", files={"src/Año café.java": "a\nb\nc\n"}, msg="fix: c",
           name="Bea Gil", email="BEA@acme.io")
    rename(r, "src/Año café.java", "src/Nuevo.java", when="2031-01-03T10:00:00Z")
    got = gl.log(r, since=0)
    assert [c.subject for c in got] == ["refactor: move", "fix: c", "feat: start"]
    assert (got[0].files[0].old_path, got[0].files[0].path) == ("src/Año café.java", "src/Nuevo.java")
    assert got[1].email == "BEA@acme.io" and (got[1].files[0].added, got[1].files[0].deleted) == (1, 0)
    assert gl.head(r)[1] == got[0].time == epoch("2031-01-03T10:00:00Z")
    assert gl.tracked(r) == ["src/Nuevo.java"]


def test_merges_are_left_out_and_since_cuts_by_author_time(tmp_path, isolated_env):
    r = repo(tmp_path)
    commit(r, when="2031-01-01T10:00:00Z", files={"a.py": "1\n"}, msg="feat: one")
    git(r, "checkout", "-q", "-b", "side")
    commit(r, when="2031-01-02T10:00:00Z", files={"b.py": "1\n"}, msg="feat: side")
    git(r, "checkout", "-q", "main")
    commit(r, when="2031-01-03T10:00:00Z", files={"c.py": "1\n"}, msg="feat: three")
    git(r, "merge", "--no-ff", "-q", "-m", "merge side", "side")
    assert [c.subject for c in gl.log(r, since=0)] == ["feat: three", "feat: side", "feat: one"]
    assert [c.subject for c in gl.log(r, since=epoch("2031-01-02T00:00:00Z"))] == ["feat: three", "feat: side"]


def test_an_empty_repo_has_no_head_and_no_log(tmp_path, isolated_env):
    r = repo(tmp_path)
    assert gl.head(r) is None
    for read in (lambda: gl.log(r, since=0), lambda: gl.tracked(r)):
        with pytest.raises(RuntimeError):
            read()
