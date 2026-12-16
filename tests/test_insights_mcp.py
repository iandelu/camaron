import importlib
import json

import pytest


@pytest.fixture
def mcp(kit):
    (kit.root / "docs").mkdir(exist_ok=True)
    return importlib.import_module("lib.mcp")


def call(mcp, name, **args):
    r = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return r["result"]["content"][0]["text"], r["result"]["isError"]


def test_code_risk_answers_a_file(measured, mcp):
    text, err = call(mcp, "code_risk", files=["api:src/main/java/a/A.java"])
    assert not err and json.loads(text)["files"][0]["hotspot"] is True


def test_a_single_string_is_one_file(measured, mcp):
    text, err = call(mcp, "code_risk", files="api:src/main/java/a/A.java")
    out = json.loads(text)
    assert not err and len(out["files"]) == 1 and out["missing"] == []


def test_a_repo_lists_its_hotspots(measured, mcp):
    text, err = call(mcp, "code_risk", repo="api")
    out = json.loads(text)
    assert not err and out["files"] and all(f["hotspot"] for f in out["files"])


def test_an_unknown_repo_is_missing_not_an_error(measured, mcp):
    text, err = call(mcp, "code_risk", repo="nope")
    assert not err and json.loads(text)["missing"] == ["nope"]


def test_the_insights_schemas_stay_lean(mcp):
    from lib import budget
    from lib.interfaces.mcp import insights
    assert all(budget.tokens(json.dumps(t, ensure_ascii=False)) < 120 for t in insights.TOOLS)
    assert sum(budget.tokens(json.dumps(t, ensure_ascii=False)) for t in mcp.TOOLS) < 2000


def test_asking_for_risk_is_not_reading_the_docs():
    from lib.app import retrieval_hooks
    assert not retrieval_hooks.consulted_docs("mcp__camarones__code_risk")
    assert retrieval_hooks.consulted_docs("mcp__camarones__search_docs")
