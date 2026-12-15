"""CLI for dev-import-graph."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import build_graph, check_layers, find_cycles


def build_parser():
    p = argparse.ArgumentParser(
        prog="dev-import-graph", description="Build import graphs, find cycles, enforce layers."
    )
    p.add_argument("root", type=Path)
    p.add_argument("--rules", type=Path, default=None, help="JSON layer rules [{from, forbidden}]")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--fail-on-violations", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        graph = build_graph(args.root)
        cycles = find_cycles(graph)
        rules = json.loads(args.rules.read_text(encoding="utf-8")) if args.rules else []
        violations = check_layers(graph, rules)
        report = {"graph": graph, "cycles": cycles, "violations": violations}
        if args.format == "json":
            print(json.dumps(report, indent=2))
        else:
            print(
                f"modules={len(graph['modules'])} cycles={len(cycles)} violations={len(violations)}"
            )
            for cycle in cycles:
                print("cycle: " + " -> ".join(cycle))
            for violation in violations:
                print(f"violation: {violation['from']} -> {violation['to']}")
        bad = bool(cycles or violations)
        return 1 if args.fail_on_violations and bad else 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
