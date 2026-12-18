"""quickarch.scan() is asked for many times (a check, each data page, every visit to the portal's CI view): it reads the
repos once while nothing it reads changed, and finds the repos that call each other without trying a pattern at every
character."""
from __future__ import annotations

import re
import threading

import pytest


@pytest.fixture
def scans(kit, monkeypatch):
    """How many times each repo's files were read into a blob."""
    from lib import quickarch
    read, real = [], quickarch._blob
    monkeypatch.setattr(quickarch, "_blob", lambda repo: read.append(repo.name) or real(repo))
    return read


def test_a_second_scan_reads_no_file(kit, scans):
    from lib import quickarch
    first = quickarch.scan()
    assert scans and len(scans) == len(set(scans))
    assert quickarch.scan() == first
    assert len(scans) == len(set(scans))


@pytest.mark.parametrize("change", ["edit", "add", "delete", "manifest", "workspace"])
def test_what_the_scan_reads_is_looked_at_again_once_it_changes(kit, scans, change):
    from lib import quickarch
    api = kit.ws / "api"
    (api / "extra.properties").write_text("a=1\n", encoding="utf-8")
    quickarch.scan()
    before = len(scans)
    if change == "edit":
        (api / "extra.properties").write_text("client=jedis\n", encoding="utf-8")
        assert "api" in quickarch.scan()["caches"]
    elif change == "add":
        (api / "cache.properties").write_text("client=jedis\n", encoding="utf-8")
        assert "api" in quickarch.scan()["caches"]
    elif change == "delete":
        (api / "extra.properties").unlink()
        quickarch.scan()
    elif change == "manifest":                              # go.mod is evidence, but no scanned file: it has its own look
        (api / "go.mod").write_text("module api\n", encoding="utf-8")
        assert "api:go.mod" in quickarch.scan()["repo_evidence"]["api"]
    else:
        from lib.adapters.stores import workspace
        ws = workspace.workspace()
        next(r for r in ws["repos"] if r["name"] == "api")["stack"] = "COBOL"
        workspace.save_workspace(ws)
        assert quickarch.scan()["repos"]["api"]["tech"] == "COBOL"
    assert len(scans) > before


def test_each_caller_gets_its_own_model(kit):
    """`draft()` writes its folder and its verdict into the model it was given."""
    from lib import quickarch
    mine = quickarch.scan()
    mine["valid"] = True
    mine["repos"].clear()
    mine["caches"].add("nobody")
    again = quickarch.scan()
    assert "valid" not in again and "api" in again["repos"] and "nobody" not in again["caches"]


def test_two_requests_at_once_share_one_scan(kit, scans):
    from lib import quickarch
    got = []
    threads = [threading.Thread(target=lambda: got.append(quickarch.scan())) for _ in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(got) == 4 and all(g == got[0] for g in got)
    assert len(scans) == len(set(scans))


def test_a_scan_that_fails_is_tried_again(kit, monkeypatch):
    from lib import quickarch
    real = quickarch._blob

    def broken(repo):
        raise OSError("the disk went away")
    monkeypatch.setattr(quickarch, "_blob", broken)
    with pytest.raises(OSError):
        quickarch.scan()
    monkeypatch.setattr(quickarch, "_blob", real)
    assert "api" in quickarch.scan()["repos"]


CALLS = [
    "url: https://worker/api", "url: http://worker:8080", "x=//worker.svc", "host worker here", "worker", "'worker'", "\"worker\"",
    "coworker/api", "xhttps://worker/", "my_worker/", "my-worker/", "workers/", "worker-url", "worker.host=1", "WORKER.URL=1",
    "Worker_base-url", "workerendpoint", "worker-baseurl", "coworker.url=2", "worker\n", "a worker-x worker.y", "worker_uri",
    "", "//", "x//worker", "workerworker/", "worker x", "ñworker/", "line1\nline2\nhttps://worker/\nworker.url",
]


@pytest.mark.parametrize("name", ["worker", "my-worker", ".worker", "w.w"])
def test_a_sibling_is_found_where_the_pattern_alone_found_it(name):
    """The line it cites is the same one the whole pattern, tried at every character, found (kits up to 4.99.0)."""
    from lib import quickarch
    for text in CALLS:
        blob = text.replace("worker", name)
        low = blob.lower()
        old = re.search(rf"(https?://|//|\b){re.escape(name)}(?=[:/.\"'\s]|$)", blob) or \
            re.search(rf"{re.escape(name)}[.-]?(url|host|base-?url|endpoint|uri)", low)
        at = quickarch._names_host(blob, low, name)
        assert (at >= 0) == bool(old), repr(blob)
        if old:
            assert blob.count("\n", 0, at) == blob.count("\n", 0, old.start()), repr(blob)
