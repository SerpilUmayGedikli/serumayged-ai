#!/usr/bin/env python3
"""Phase 21.27 validator: applies shapes/sgai-shapes.ttl (pySHACL) to sgai-core.ttl + generated/sgai-abox.nt.

Each violation is reported as (focus node, shape name). Without --baseline the list is printed and the exit code is 0.
With --baseline known-findings.json the violation set must equal the baseline set exactly: exit 0 if equal, 1 otherwise,
and the added and lost pairs are printed. Data and rules are never changed here.

Usage: python validate.py [--baseline known-findings.json] [--abox PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pyshacl import validate
from rdflib import BNode, Graph, URIRef
from rdflib.namespace import RDF, SH

ONT_DIR = Path(__file__).resolve().parents[1]
CORE = ONT_DIR / "sgai-core.ttl"
SHAPES = ONT_DIR / "shapes" / "sgai-shapes.ttl"
DEFAULT_ABOX = ONT_DIR / "generated" / "sgai-abox.nt"
NS = "https://ontology.serumayged.test/sgai#"

Pair = tuple[str, str]


def load_data(abox: Path) -> Graph:
    data = Graph()
    data.parse(CORE, format="turtle")
    data.parse(abox, format="nt")
    return data


def load_shapes() -> Graph:
    shapes = Graph()
    shapes.parse(SHAPES, format="turtle")
    return shapes


def _shape_name(node, shapes: Graph) -> str:
    """Walk from a (possibly blank) property/not shape up to its named node shape."""
    current = node
    for _ in range(10):
        if isinstance(current, URIRef):
            return str(current).split("#")[-1]
        parent = None
        for subject in shapes.subjects(SH.property, current):
            parent = subject
            break
        if parent is None:
            for subject in shapes.subjects(SH["not"], current):
                parent = subject
                break
        if parent is None:
            break
        current = parent
    return f"UNRESOLVED:{node}"


def _short(node) -> str:
    text = str(node)
    return "sgai:" + text[len(NS):] if text.startswith(NS) else text


def violations(data: Graph, shapes: Graph) -> set[Pair]:
    conforms, results, _text = validate(
        data, shacl_graph=shapes, ont_graph=None, inference=None,
        abort_on_first=False, meta_shacl=False, debug=False,
    )
    pairs: set[Pair] = set()
    for result in results.subjects(RDF.type, SH.ValidationResult):
        focus = results.value(result, SH.focusNode)
        source = results.value(result, SH.sourceShape)
        if focus is None or source is None:
            raise RuntimeError("validation result without focus or source shape")
        if isinstance(focus, BNode):
            raise RuntimeError("blank node focus is not expected in this ontology")
        pairs.add((_short(focus), _shape_name(source, shapes)))
    return pairs


def load_baseline(path: Path) -> set[Pair]:
    records = json.loads(path.read_text(encoding="utf-8"))
    return {(record["focus"], record["shape"]) for record in records}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baseline", type=Path, default=None)
    parser.add_argument("--abox", type=Path, default=DEFAULT_ABOX)
    args = parser.parse_args()

    found = violations(load_data(args.abox), load_shapes())
    print(f"violations: {len(found)}")
    for focus, shape in sorted(found):
        print(f"VIOLATION {focus} {shape}")

    if args.baseline is None:
        return 0

    expected = load_baseline(args.baseline)
    added = sorted(found - expected)
    lost = sorted(expected - found)
    if not added and not lost:
        print("BASELINE MATCH")
        return 0
    for focus, shape in added:
        print(f"ADDED {focus} {shape}")
    for focus, shape in lost:
        print(f"LOST {focus} {shape}")
    print("BASELINE MISMATCH")
    return 1


if __name__ == "__main__":
    sys.exit(main())
