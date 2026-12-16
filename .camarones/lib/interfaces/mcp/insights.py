"""MCP tools of the insights measure: git risk, answered from the cache the last run wrote."""
from __future__ import annotations

import json

from lib.app import services

TOOLS = [
    {"name": "code_risk",
     "description": "Git risk per file: hotspot, bug fixes, owner share, component bus factor. "
                    "Give files as repo:path, or a repo for its riskiest files.",
     "inputSchema": {"type": "object", "properties": {"files": {"type": "array", "items": {"type": "string"}},
                                                      "repo": {"type": "string"}}}},
]


def code_risk(files: list[str] | str | None = None, repo: str | None = None) -> str:
    targets = [files] if isinstance(files, str) else list(files or ())
    out = services.current().insights_query.risk(targets, repo)
    return json.dumps(out, ensure_ascii=False, default=str)


HANDLERS = {"code_risk": code_risk}
