import importlib

import pytest

PAGE = ("---\ntype: quality\ntitle: 'Insights: api'\ndescription: Hotspots, bug magnets and owners of the api repo, "
        "measured from git.\ntags: [insights]\nx-generated: true\nx-owner: ai\n---\n# Insights: api\n\n"
        "> **TL;DR:** two hotspots in api.\n\nThe hotspots of api are listed here.\n")
HIDDEN = "quality/insights/api.md"
NORMAL = "quality/notes.md"
PROMPT = "where are the hotspots api"


def write(kit, rel, text):
    page = kit.root / "docs" / rel
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(text, encoding="utf-8", newline="\n")


@pytest.fixture
def mcp(kit):
    ws = kit.services.workspace.workspace()
    ws["freshness"] = {"ai_policy": "warn"}
    kit.services.workspace.save_workspace(ws)
    write(kit, HIDDEN, PAGE)
    return importlib.import_module("lib.mcp")


def call(mcp, name, **args):
    r = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return r["result"]["content"][0]["text"], r["result"]["isError"]


def many_pages(kit):
    for repo in ("api", "web", "worker"):
        write(kit, f"quality/insights/{repo}.md", PAGE.replace("api", repo) + "hotspots hotspots hotspots hotspots\n" * 5)
    write(kit, NORMAL, "---\ntype: quality\ntitle: Notes\n---\n# Notes\n\nOne word about hotspots.\n")


def test_an_insights_page_never_reaches_an_agent(kit, mcp):
    from lib.app import prompt_context
    assert HIDDEN not in prompt_context.build("hotspots of api")["text"]
    assert HIDDEN not in call(mcp, "search_docs", query="hotspots")[0]
    assert HIDDEN not in call(mcp, "ask", question="which files are hotspots in api?")[0]
    kit.services.llms.llms()
    assert "quality/insights/" not in (kit.root / "docs/llms.txt").read_text(encoding="utf-8")
    assert "quality/insights/" not in (kit.root / "docs/llms-full.txt").read_text(encoding="utf-8")
    assert all(not r["path"].startswith("quality/insights/") for r in kit.services.doc_review.review_queue())


def test_the_portal_search_still_finds_it(kit, mcp):
    assert any(h["path"] == HIDDEN for h in kit.services.search.search("hotspots", 20))


def test_insights_pages_do_not_use_up_the_limit(kit, mcp):
    many_pages(kit)
    assert NORMAL in call(mcp, "search_docs", query="hotspots", limit=2)[0]


def test_a_hidden_top_hit_does_not_set_the_floor(kit, mcp, monkeypatch):
    from lib.app import prompt_context
    monkeypatch.setattr(prompt_context, "SCORE_MIN", 0.1)
    write(kit, NORMAL, "---\ntype: quality\ntitle: Hotspots notes\n---\n# Notes\n\nOne word about hotspots.\n")
    write(kit, HIDDEN, PAGE + "hotspots api " * 12 + "\n")
    hits = {h["path"]: h["score"] for h in kit.services.search.search(PROMPT, 20)}
    assert 0.1 <= hits[NORMAL] < prompt_context.REL * hits[HIDDEN]
    assert any(p["path"] == NORMAL for p in prompt_context.build(PROMPT)["pages"])


def test_a_change_never_lists_an_insights_page_to_read(kit, mcp):
    from lib.app import change
    write(kit, NORMAL, "---\ntype: quality\ntitle: Hotspots notes\n---\n# Notes\n\nOne word about hotspots api.\n")
    paths = [d["path"] for d in change.docs_to_read("hotspots api")]
    assert NORMAL in paths and HIDDEN not in paths


def test_hidden_pages_count_in_no_trust_figure():
    from lib.domain.docs import trust_levels
    row = {"i18n": {}, "orphan_sources": []}
    rows = [{**row, "path": "overview.md", "trust": "confirmed"}, {**row, "path": "notes.md", "trust": "draft"},
            {**row, "path": HIDDEN, "trust": "draft", "orphan_sources": ["x"], "i18n": {"es": "missing"}}]
    s = trust_levels.summary(rows)
    assert (s["total"], s["draft"], s["confirmed"], s["orphans"], s["untranslated"]) == (2, 1, 1, 0, 0)
    assert s["total"] == s["confirmed"] + s["draft"] + s["needs-reconfirm"]
