import shutil

from fixtures.builder import git
from fixtures.insights import history


def offline(kit, monkeypatch):
    monkeypatch.setattr(kit.services.setup, "prerequisites", lambda: {})
    monkeypatch.setattr(kit.services.setup, "install_tools", lambda *a, **kw: None)


def stub_run(kit, monkeypatch, repos):
    monkeypatch.setattr(kit.services.insights, "run", lambda **_: {"repos": repos, "pages": []})


def test_setup_measures_the_repos(kit, monkeypatch):
    offline(kit, monkeypatch)
    lines = []
    assert kit.services.setup.setup(log=lines.append, comps=[])
    assert any(l.startswith("✔ insights: 3 repos measured") for l in lines)
    assert (kit.root / "docs/quality/insights/index.md").exists()


def test_a_failing_measure_never_stops_setup(kit, monkeypatch):
    offline(kit, monkeypatch)

    def boom(**_):
        raise RuntimeError("boom")

    monkeypatch.setattr(kit.services.insights, "run", boom)
    lines = []
    assert kit.services.setup.setup(log=lines.append, comps=[])
    assert "⚠ insights skipped: boom" in lines


def test_ctrl_c_still_stops_setup(kit, monkeypatch):
    offline(kit, monkeypatch)

    def stop(**_):
        raise KeyboardInterrupt

    monkeypatch.setattr(kit.services.insights, "run", stop)
    try:
        kit.services.setup.setup(log=lambda _: None, comps=[])
    except KeyboardInterrupt:
        return
    raise AssertionError("KeyboardInterrupt was swallowed")


def test_setup_counts_the_insights_line(kit):
    assert kit.services.setup.setup_steps([]) == 1 + 3 + 1 + 1     # repos synced, 3 wired, umbrella, insights


def test_the_line_counts_only_the_repos_that_were_measured(kit, monkeypatch):
    offline(kit, monkeypatch)
    stub_run(kit, monkeypatch, {"api": {"files": {}}, "web": {"skipped": "not cloned"}})
    lines = []
    kit.services.setup.setup(log=lines.append, comps=[])
    assert any(l.startswith("✔ insights: 1 repo measured,") for l in lines)


def test_no_repo_measured_reads_zero(kit, monkeypatch):
    offline(kit, monkeypatch)
    stub_run(kit, monkeypatch, {"web": {"skipped": "not cloned"}})
    lines = []
    kit.services.setup.setup(log=lines.append, comps=[])
    assert any(l.startswith("✔ insights: 0 repos measured,") for l in lines)


def test_a_ci_run_writes_no_insights_page(kit, monkeypatch):
    offline(kit, monkeypatch)
    shutil.rmtree(kit.root / "docs/quality/insights", ignore_errors=True)
    lines = []
    assert kit.services.setup.setup(ci=True, log=lines.append, comps=[])
    assert not (kit.root / "docs/quality/insights").exists()
    assert not any("insights" in l for l in lines)


def test_without_pages_the_run_measures_and_writes_none(kit):
    res = kit.services.insights.run(log=lambda _: None, pages=False)
    assert res["pages"] == []
    assert list((kit.root / ".camarones/.cache/insights").glob("*.json"))
    assert not (kit.root / "docs/quality/insights").exists()


def test_setup_without_pages_says_so_in_its_line(kit, monkeypatch):
    offline(kit, monkeypatch)
    lines = []
    assert kit.services.setup.setup(log=lines.append, comps=[], pages=False)
    assert "✔ insights: 3 repos measured" in lines
    assert not (kit.root / "docs/quality/insights").exists()


def joined_offline(kit, tmp_path, monkeypatch):
    from test_join_right import joined, offline as offline_mate
    mate = joined(kit, tmp_path)
    offline_mate(mate, monkeypatch)
    monkeypatch.setattr(mate.services.setup, "install_tools", lambda *a, **kw: None)
    mate.onboard.save_position(mate.root, "tools", "join")
    repo = mate.root.parent / "api"
    repo.mkdir(exist_ok=True)
    git(repo, "init", "-q")
    history(repo)
    return mate


def test_a_joins_setup_fills_the_cache_and_writes_no_page(kit, tmp_path, monkeypatch):
    mate = joined_offline(kit, tmp_path, monkeypatch)
    shutil.rmtree(mate.root / "docs/quality/insights", ignore_errors=True)
    assert mate.onboard.run_setup(lambda _: None)
    assert not (mate.root / "docs/quality/insights").exists()
    assert list((mate.root / ".camarones/.cache/insights").glob("*.json"))


def test_the_clis_setup_on_a_join_writes_no_page(kit, tmp_path, monkeypatch):
    from types import SimpleNamespace
    mate = joined_offline(kit, tmp_path, monkeypatch)
    from lib.interfaces.cli.commands.machine import Setup
    Setup().run(SimpleNamespace(profile=None, ci=False), SimpleNamespace(services=mate.services))
    assert not (mate.root / "docs/quality/insights").exists()
    assert list((mate.root / ".camarones/.cache/insights").glob("*.json"))


def run_cli_setup(mate):
    from types import SimpleNamespace
    from lib.interfaces.cli.commands.machine import Setup
    Setup().run(SimpleNamespace(profile=None, ci=False), SimpleNamespace(services=mate.services))


def test_a_new_projects_cli_setup_writes_its_pages(kit, tmp_path, monkeypatch):
    mate = joined_offline(kit, tmp_path, monkeypatch)
    (mate.onboard.firstrun_file(mate.root)).unlink()
    assert not mate.onboard.local_ready()
    run_cli_setup(mate)
    assert (mate.root / "docs/quality/insights/index.md").exists()


def test_a_finished_join_writes_pages_again(kit, tmp_path, monkeypatch):
    mate = joined_offline(kit, tmp_path, monkeypatch)
    mate.onboard.save_json(mate.onboard.firstrun_file(mate.root), {"done": True})
    run_cli_setup(mate)
    assert (mate.root / "docs/quality/insights/index.md").exists()


def test_a_failed_repo_shows_a_warning_and_setup_counts_the_measured_ones(kit, monkeypatch):
    offline(kit, monkeypatch)
    (kit.ws / "web" / ".git" / "HEAD").write_text("garbage\n", encoding="utf-8")
    lines = []
    assert kit.services.setup.setup(log=lines.append, comps=[])
    assert any(l.startswith("⚠ web: not measured: ") for l in lines)
    assert any(l.startswith("✔ insights: 2 repos measured") for l in lines)


def test_an_error_with_no_text_is_named_by_its_type(kit, monkeypatch):
    offline(kit, monkeypatch)
    monkeypatch.setattr(kit.services.insights, "run", lambda **_: (_ for _ in ()).throw(KeyError()))
    lines = []
    assert kit.services.setup.setup(log=lines.append, comps=[])
    assert "⚠ insights skipped: KeyError" in lines
