"""core.file_memo: an answer about a file is worked out again only once the file changes."""
from __future__ import annotations

import os


def test_an_answer_is_kept_until_its_file_changes(tmp_path):
    from lib.core.file_memo import FileMemo
    memo, asked, f = FileMemo(), [], tmp_path / "a.txt"
    f.write_text("one", encoding="utf-8")

    def ask(question="q"):
        return memo.get(f, question, lambda: asked.append(question) or f.read_text(encoding="utf-8"))
    assert (ask(), ask(), asked) == ("one", "one", ["q"])
    assert ask("other") == "one" and asked == ["q", "other"]
    f.write_text("three", encoding="utf-8")
    assert ask() == "three"
    f.write_text("seven", encoding="utf-8")                      # same size: the time tells
    os.utime(f, ns=(1, 1))
    assert ask() == "seven"


def test_a_missing_file_is_asked_about_every_time(tmp_path):
    from lib.core.file_memo import FileMemo
    memo, asked = FileMemo(), []
    for _ in range(2):
        assert memo.get(tmp_path / "gone", "q", lambda: asked.append(1) or "missing") == "missing"
    assert len(asked) == 2
