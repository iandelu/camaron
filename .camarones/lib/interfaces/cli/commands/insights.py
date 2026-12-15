"""`camaron insights`: the git risk of each repo, and `insights risk` for the files asked about."""
from __future__ import annotations

import argparse
import json
import sys

from lib.interfaces.cli.registry import CliContext, Command, command


def _line(f: dict) -> str:
    bits = ["hotspot" if f["hotspot"] else "bug magnet" if f["magnet"] else "ok",
            f"{f['commits']} commits", f"{f['fixes']} fixes"]
    if f["bus_factor"] is not None:
        bits.append(f"bus factor {f['bus_factor']}")
    return f"{f['repo']}:{f['path']}  " + " · ".join(bits)


def _join(parts: list[dict]) -> dict:
    out: dict = {"files": [], "missing": [], "unmeasured": []}
    for part in parts:
        for key, items in part.items():
            out[key] += [i for i in items if i not in out[key]]
    return out


@command("insights", "app", "analyze", es="Riesgo del código: hotspots, imanes de bugs y dueños",
         en="Code risk: hotspots, bug magnets and owners")
class Insights(Command):
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("action", nargs="?", choices=("run", "risk"), default="run")
        parser.add_argument("args", nargs="*")
        parser.add_argument("--repo", action="append")
        parser.add_argument("--json", action="store_true")

    def run(self, args: argparse.Namespace, cli: CliContext) -> int:
        known = cli.services.workspace.repo_names()
        bad = [r for r in args.repo or [] if r not in known]
        if bad:
            print(f"unknown repo {', '.join(bad)} (repos: {', '.join(known) or 'none'})", file=sys.stderr)
            return 2
        if args.action == "risk":
            if args.args and args.repo:
                print("give files or --repo, not both", file=sys.stderr)
                return 2
            return self._risk(args, cli)
        out = cli.services.insights.run(args.repo, log=(lambda _: None) if args.json else print)
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
        return 1 if any("reason" in r for r in out["repos"].values()) else 0

    @staticmethod
    def _risk(args: argparse.Namespace, cli: CliContext) -> int:
        query = cli.services.insights_query.risk
        out = _join([query(args.args, r) for r in args.repo] if args.repo else [query(args.args)])
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
            return 0
        for f in out["files"]:
            print(_line(f))
        known = {r.casefold() for r in cli.services.workspace.repo_names()}
        for t in out["missing"]:
            repo = t.partition(":")[0].casefold()
            print(f"not a code file at the last measure: {t}" if repo in known else f"not found: {t} (no such repo)")
        for r in out["unmeasured"]:
            print(f"{r}: not measured, run `camaron insights`")
        return 0
