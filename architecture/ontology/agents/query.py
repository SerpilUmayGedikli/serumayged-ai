#!/usr/bin/env python3
"""Phase 21.27 query agent: runs one SPARQL competency question over sgai-core.ttl + generated/sgai-abox.nt.

Usage: python query.py queries/<file>.rq [--abox PATH]
Rows are printed in the order the query's ORDER BY gives them; unbound values print as "-".
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rdflib import Graph

ONT_DIR = Path(__file__).resolve().parents[1]
CORE = ONT_DIR / "sgai-core.ttl"
DEFAULT_ABOX = ONT_DIR / "generated" / "sgai-abox.nt"


def load(abox: Path) -> Graph:
    graph = Graph()
    graph.parse(CORE, format="turtle")
    graph.parse(abox, format="nt")
    return graph


def run(query_path: Path, abox: Path = DEFAULT_ABOX) -> tuple[list[str], list[tuple[str, ...]]]:
    graph = load(abox)
    result = graph.query(query_path.read_text(encoding="utf-8"))
    names = [str(v) for v in result.vars]
    rows = [tuple("-" if row[i] is None else str(row[i]) for i in range(len(names))) for row in result]
    return names, rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("query", type=Path)
    parser.add_argument("--abox", type=Path, default=DEFAULT_ABOX)
    args = parser.parse_args()

    names, rows = run(args.query, args.abox)
    print(f"# {args.query.name}: {len(rows)} row(s)")
    print("\t".join(names))
    for row in rows:
        print("\t".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
