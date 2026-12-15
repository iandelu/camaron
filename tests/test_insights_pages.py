import shutil

from fixtures.builder import git
from fixtures.insights import add_repo, commit


def pages(kit):
    return sorted((kit.root / "docs").rglob("quality/insights/*.md"))


def test_the_same_commits_write_the_same_bytes(measured):
    cache = measured.root / ".camarones/.cache/insights"
    before = {p: p.read_bytes() for p in pages(measured)}
    assert len(before) == 8                                  # index, api, web, worker; en and es
    before[cache / "api.json"] = (cache / "api.json").read_bytes()
    shutil.rmtree(cache)                                     # measure again from git
    assert measured.services.insights.run(log=lambda _: None)["pages"] == []
    assert {p: p.read_bytes() for p in before} == before
    assert all(b"\r\n" not in b for b in before.values())


def test_no_page_names_a_person(measured):
    text = "".join(p.read_text(encoding="utf-8") for p in pages(measured))
    assert not any(s in text for s in ("Ana Ruiz", "ana@acme.io", "test@example.com"))
    assert "rest on one person" in text


def test_a_human_page_or_a_confirmed_one_is_never_rewritten(measured):
    from lib.domain.docs import frontmatter
    docs = measured.root / "docs/quality/insights"
    for page, field in ((docs / "api.md", {"x-owner": "human"}),
                        (docs / "index.md", {"x-confirmed": {"by": "ana", "at": "2031-03-20"}})):
        fm, body = frontmatter.split_fm(page.read_text(encoding="utf-8"))
        page.write_text(frontmatter.join_fm({**fm, **field}, body + "\nKept.\n"), encoding="utf-8", newline="\n")
    twins = measured.root / "docs/i18n/es/quality/insights"
    held = (docs / "api.md", docs / "index.md", twins / "api.md", twins / "index.md")
    before = {p: p.read_bytes() for p in held}
    commit(measured.ws / "api", when="2031-04-01T10:00:00Z", files={"src/main/java/a/A.java": "new\n"}, msg="feat: more")
    lines = []
    measured.services.insights.run(log=lines.append)
    assert {p: p.read_bytes() for p in before} == before
    assert any("remove x-owner: human" in l for l in lines) and any("remove x-confirmed" in l for l in lines)


def test_a_twin_a_person_rewrote_is_kept_on_its_own_account(measured):
    from lib.domain.docs import frontmatter
    twin = measured.root / "docs/i18n/es/quality/insights/web.md"
    fm, body = frontmatter.split_fm(twin.read_text(encoding="utf-8"))
    twin.write_text(frontmatter.join_fm({**fm, "x-owner": "human"}, body + "\nMía.\n"), encoding="utf-8", newline="\n")
    before = twin.read_bytes()
    commit(measured.ws / "web", when="2031-04-01T10:00:00Z", files={"src/main/java/w/W.java": "new\n"}, msg="feat: more")
    measured.services.insights.run(log=lambda _: None)
    assert twin.read_bytes() == before
    assert "2031-04-01" in (measured.root / "docs/quality/insights/web.md").read_text(encoding="utf-8")


def test_the_es_twin_is_current(measured):
    rows = {r["path"]: r for r in measured.services.doc_status.collect()}
    assert rows["quality/insights/api.md"]["i18n"] == {"es": "current"}


def test_the_es_page_is_written_in_spanish(measured):
    text = (measured.root / "docs/i18n/es/quality/insights/api.md").read_text(encoding="utf-8")
    assert "imán" in text or "Imanes" in text or "Ninguno" in text
    assert "Puntos calientes" in text and "Hotspot" not in text and "How this is measured" not in text


def test_the_hotspots_table_has_no_test_column(measured):
    for rel, head in (("docs/quality/insights/api.md", "| File | Commits | Lines changed |"),
                      ("docs/i18n/es/quality/insights/api.md", "| Fichero | Commits | Líneas cambiadas |")):
        lines = (measured.root / rel).read_text(encoding="utf-8").splitlines()
        assert head in lines, rel


def test_the_hotspot_sentence_writes_5_percent_with_a_space(measured):
    en = (measured.root / "docs/quality/insights/api.md").read_text(encoding="utf-8")
    es = (measured.root / "docs/i18n/es/quality/insights/api.md").read_text(encoding="utf-8")
    assert ("Hotspot: a production file in the top 5 % by churn, with at least 3 commits and 1 in the last 90 days. "
            "Tests are never hotspots.") in en
    assert ("Punto caliente: un fichero de producción en el 5 % superior por churn, con al menos 3 commits y 1 en los "
            "últimos 90 días. Los tests nunca son puntos calientes.") in es


def test_the_pages_pass_the_structure_check(measured):
    from lib import quality
    rows = [r for r in measured.services.doc_status.collect() if r["path"].startswith("quality/insights/")]
    assert len(rows) == 4 and quality.check_structure(rows, strict=True) == ([], [])


def test_a_repo_with_no_code_files_still_gets_a_page(kit):
    (kit.ws / "charts").mkdir(); git(kit.ws / "charts", "init", "-q", "-b", "main"); add_repo(kit, "charts")
    commit(kit.ws / "charts", when="2031-03-01T10:00:00Z", files={"values.yaml": "v: 1\n"}, msg="chore: bump")
    kit.services.insights.run(log=lambda _: None)
    assert "No code files" in (kit.root / "docs/quality/insights/charts.md").read_text(encoding="utf-8")


def test_the_page_names_the_commit_and_no_branch(measured):
    cache = measured.root / ".camarones/.cache/insights"
    before = {p: p.read_bytes() for p in pages(measured)}
    head = git(measured.ws / "api", "rev-parse", "HEAD").strip()[:8]
    assert f"Commit {head} · " in (measured.root / "docs/quality/insights/api.md").read_text(encoding="utf-8")
    assert f"Commit {head} · " in (measured.root / "docs/i18n/es/quality/insights/api.md").read_text(encoding="utf-8")
    git(measured.ws / "api", "checkout", "-q", "-b", "feature/x")
    shutil.rmtree(cache)
    measured.services.insights.run(log=lambda _: None)
    assert {p: p.read_bytes() for p in before} == before
    assert " @ " not in (measured.root / "docs/quality/insights/api.md").read_text(encoding="utf-8")


def test_counts_of_one_read_right_in_spanish(kit):
    from lib.app import insights_pages as ip
    one = {"repo": "api", "head": "f498d313aa", "newest": 1_930_000_000, "months": 1, "ownership_months": 1,
           "commits": 1, "too_little": False, "code_files": 1, "files": {}, "hotspots": [], "magnets": [],
           "components": {"a": {"files": 1, "owned": 1, "bus_factor": 1}}, "uncovered_components": [],
           "uncovered_hotspots": []}
    page = ip.repo(one, "es")
    assert "Componentes que dependen de una sola persona: 1 de 1." in page
    assert "Commit f498d313 · 1 commit en el 1 mes hasta el " in page
    assert "Repos medidos: 1." in ip.estate({"api": one}, "es")
    assert "Repos measured: 1." in ip.estate({"api": one}, "en")
    assert "Commit f498d313 · 1 commit in the 1 month to " in ip.repo(one, "en")
    assert [ip._n(ip.TEXT[l], "month", n) for l in ("en", "es") for n in (1, 2)] == [
        "1 month", "2 months", "1 mes", "2 meses"]


def test_a_repo_without_code_and_one_with_little_history_pass_the_structure_check(kit):
    from lib import quality
    (kit.ws / "charts").mkdir(); git(kit.ws / "charts", "init", "-q", "-b", "main"); add_repo(kit, "charts")
    commit(kit.ws / "charts", when="2031-03-01T10:00:00Z", files={"values.yaml": "v: 1\n"}, msg="chore: bump")
    kit.services.insights.run(log=lambda _: None)
    rows = [r for r in kit.services.doc_status.collect() if r["path"].startswith("quality/insights/")]
    assert {r["path"] for r in rows} >= {"quality/insights/charts.md", "quality/insights/api.md"}
    assert quality.check_structure(rows, strict=True) == ([], [])


def _more(kit):
    commit(kit.ws / "api", when="2031-04-01T10:00:00Z", files={"src/main/java/a/A.java": "new\n"}, msg="feat: more")


def test_an_english_page_the_kit_did_not_write_is_kept(measured):
    page = measured.root / "docs/quality/insights/api.md"
    page.write_text("# My notes on api\n", encoding="utf-8", newline="\n")
    _more(measured)
    lines = []
    measured.services.insights.run(log=lines.append)
    assert page.read_text(encoding="utf-8") == "# My notes on api\n"
    assert "· quality/insights/api.md was not written by the kit: not rewritten; delete it to let insights write it" in lines


def test_a_translation_the_kit_did_not_write_is_kept(measured):
    twin = measured.root / "docs/i18n/es/quality/insights/api.md"
    twin.write_text("---\ntitle: Notas\n---\n# Notas\n", encoding="utf-8", newline="\n")
    _more(measured)
    lines = []
    measured.services.insights.run(log=lines.append)
    assert twin.read_text(encoding="utf-8") == "---\ntitle: Notas\n---\n# Notas\n"
    assert any("i18n/es/quality/insights/api.md was not written by the kit" in l for l in lines)
    assert "2031-04-01" in (measured.root / "docs/quality/insights/api.md").read_text(encoding="utf-8")


def test_a_repo_called_index_never_overwrites_the_estate_page(kit):
    from fixtures.builder import make_repo
    make_repo(kit.ws / "index", {"src/main/java/i/I.java": "x\n"})
    add_repo(kit, "index")
    kit.services.insights.run(log=lambda _: None)
    docs = kit.root / "docs/quality/insights"
    estate = (docs / "index.md").read_text(encoding="utf-8")
    assert estate.startswith("---") and "# Insights\n" in estate and "Insights: index" not in estate
    assert "# Insights: index" in (docs / "index-repo.md").read_text(encoding="utf-8")
    assert "[index](index-repo.md)" in estate
    assert (kit.root / "docs/i18n/es/quality/insights/index-repo.md").is_file()


def test_an_empty_translations_key_writes_the_english_pages(kit):
    ws = kit.services.workspace.workspace()
    ws["project"]["translations"] = None
    kit.services.workspace.save_workspace(ws)
    kit.services.insights.run(log=lambda _: None)
    assert (kit.root / "docs/quality/insights/index.md").is_file()
    assert not (kit.root / "docs/i18n/es/quality/insights/index.md").exists()
