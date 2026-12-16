from lib.domain.insights.churn import (bug_magnets, file_stats, follow_renames, hotspots, in_window, is_fix,
                                       window_start)
from lib.domain.insights.model import DAY, MONTH, Commit, FileChange

NOW = 1_950_000_000
ALL = lambda p: True


def c(days_ago, *paths, subject="feat: x", renames=()):
    files = tuple(FileChange(p, None, 1, 1) for p in paths) + tuple(FileChange(n, o, 0, 0) for o, n in renames)
    return Commit(f"s{days_ago}", NOW - days_ago * DAY, "a@x.io", "Ana Ruiz", subject, files)


def test_churn_halves_every_ninety_days_and_the_window_ends_at_the_newest_commit():
    st = file_stats([c(0, "A.java"), c(90, "A.java"), c(200, "A.java")], NOW, 6, ALL)
    assert st["A.java"].commits == 2 and round(st["A.java"].churn, 4) == 1.5     # 200 days is past 6 months
    assert window_start(NOW, 6) == NOW - 6 * MONTH


def test_history_follows_renames_to_the_newest_path():
    commits = [c(1, renames=[("old/A.java", "new/A.java")]), c(5, "old/A.java")]
    assert follow_renames(commits)("old/A.java") == "new/A.java"
    assert file_stats(commits, NOW, 6, ALL)["new/A.java"].commits == 1            # the pure move adds no touch


def test_bug_fix_subjects():
    assert is_fix("fix(api): x") and is_fix("hotfix!: x") and is_fix("Fixes the login") and is_fix("BUG in cart")
    assert not is_fix("feat: prefix handling") and not is_fix("debug logs")
    assert is_fix("LOB-12 nil check", extra=["lob"])


def _busy(path, days=1, n=3):
    return [c(days + i, path) for i in range(n)]


def test_only_the_top_five_percent_of_code_files_are_hotspots():
    commits = [x for i in range(40) for x in _busy(f"F{i:02}.java", n=3 + (i == 7) + 2 * (i == 3))]
    st = file_stats(commits, NOW, 6, ALL)
    assert hotspots(st, code_files=40) == ["F03.java", "F07.java"]          # 2 slots of 40


def test_the_slots_round_up_so_a_small_repo_still_has_one():
    st = file_stats(_busy("A.java", n=4) + _busy("B.java") + _busy("C.java"), NOW, 6, ALL)
    assert hotspots(st, code_files=3) == ["A.java"]
    assert hotspots({}, code_files=0) == []


def test_a_test_file_is_never_a_hotspot_and_uses_no_slot():
    st = file_stats(_busy("src/test/java/ATest.java", n=9) + _busy("src/main/java/A.java", n=4)
                    + _busy("src/main/java/B.java"), NOW, 6, ALL)
    assert hotspots(st, code_files=20) == ["src/main/java/A.java"]          # 1 slot, and the test does not take it


def test_a_hotspot_needs_three_commits_and_one_in_the_last_ninety_days():
    st = file_stats(_busy("A.java", n=2) + _busy("B.java", days=100) + _busy("D.java", n=4), NOW, 6, ALL)
    assert hotspots(st, code_files=100) == ["D.java"]                      # A: 2 commits; B: nothing recent


def test_bug_magnets_need_three_fixes_and_rank_by_fix_churn():
    st = file_stats([c(1, "A.java", subject="fix: a"), c(2, "A.java", subject="fix: b"),
                     c(3, "A.java", subject="fix: c"), c(4, "B.java", subject="fix: d")], NOW, 6, ALL)
    assert bug_magnets(st) == ["A.java"]
    assert in_window([c(1, "A.java"), c(400, "A.java")], NOW, 6) == 1


def test_a_path_that_exists_at_head_is_never_an_alias():
    commits = [c(1, "Foo.java"), c(10, renames=[("Foo.java", "FooImpl.java")]), c(20, "Foo.java")]
    live = {"Foo.java", "FooImpl.java"}
    assert follow_renames(commits, live)("Foo.java") == "Foo.java"
    assert file_stats(commits, NOW, 6, ALL, live=live)["Foo.java"].commits == 2
    assert follow_renames(commits)("Foo.java") == "FooImpl.java"


def test_a_rename_chain_follows_to_the_end_and_a_live_name_stays():
    commits = [c(1, "B.java"), c(5, renames=[("B.java", "C.java")]), c(9, renames=[("A.java", "B.java")])]
    follow = follow_renames(commits, {"B.java", "C.java"})
    assert (follow("A.java"), follow("B.java"), follow("C.java")) == ("C.java", "B.java", "C.java")
