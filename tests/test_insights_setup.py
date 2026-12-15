import shutil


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
