"""`camaron insights`: the git risk of each repo, and `insights risk` for the files asked about."""
from __future__ import annotations

import argparse
import json
import sys

from lib.interfaces.cli.registry import CliContext, Command, command


def _line(f: dict) -> str:
    bits = ["hotspot" if f["hotspot"] else "bug magnet" if f["magnet"] else "ok",
            _count(f["commits"], "commit", "commits"), _count(f["fixes"], "fix", "fixes")]
    if f["bus_factor"] is not None:
        bits.append(f"bus factor {f['bus_factor']}")
    return f"{f['repo']}:{f['path']}  " + " · ".join(bits)


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _join(parts: list[dict]) -> dict:
    out: dict = {"files": [], "missing": [], "unmeasured": []}
    for part in parts:
        for key, items in part.items():
            out[key] += [i for i in items if i not in out[key]]
    return out


def _action(value: str) -> str:
    if value not in ("run", "risk"):
        raise argparse.ArgumentTypeError(f"unexpected argument {value}: to pick a repo, give --repo {value}")
    return value


@command("insights", "app", "analyze", es="Riesgo del código: hotspots, imanes de bugs y dueños",
         en="Code risk: hotspots, bug magnets and owners")
class Insights(Command):
    def configure(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("action", nargs="?", default="run", choices=("run", "risk"), type=_action)
        parser.add_argument("args", nargs="*")
        parser.add_argument("--repo", action="append")
        parser.add_argument("--json", action="store_true")

    def run(self, args: argparse.Namespace, cli: CliContext) -> int:
        known = cli.services.workspace.repo_names()
        action, rest = args.action, args.args
        if action == "run" and rest:
            print(f"unexpected argument {rest[0]}: to pick a repo, give --repo {rest[0]}", file=sys.stderr)
            return 2
        bad = [r for r in args.repo or [] if r not in known]
        if bad:
            print(f"unknown repo {', '.join(bad)} (repos: {', '.join(known) or 'none'})", file=sys.stderr)
            return 2
        if action == "risk":
            if args.args and args.repo:
                print("give files or --repo, not both", file=sys.stderr)
                return 2
            return self._risk(args, cli)
        if not known:
            print("no repos in this project: run `camaron detect` to add the ones in this folder", file=sys.stderr)
            if args.json:
                print(json.dumps({"repos": {}, "pages": []}))
            return 0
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
            if ":" not in t:
                print(f"not found: {t} (give it as repo:path)")
            else:
                print(f"not a code file at the last measure: {t}" if repo in known else f"not found: {t} (no such repo)")
        for r in out["unmeasured"]:
            print(f"{r}: not measured, run `camaron insights`")
        return 0
