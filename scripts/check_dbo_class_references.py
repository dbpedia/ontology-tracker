#!/usr/bin/env python3
"""Check that dbo: domain/range/subClassOf targets are declared owl:Class.

See https://github.com/dbpedia/ontology-tracker/issues/50.
Exits non-zero when the snapshot contains unresolved dbo: class references.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

DBO = "http://dbpedia.org/ontology/"
OWL_CLASS = "http://www.w3.org/2002/07/owl#Class"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
CHECKED_PREDICATES = {
    RDFS + "domain",
    RDFS + "range",
    RDFS + "subClassOf",
}

DEFAULT_SNAPSHOT = (
    Path(__file__).resolve().parent.parent
    / "databus"
    / "dbpedia"
    / "ontology"
    / "dbo-snapshots"
    / "dbo-snapshots.nt"
)

TRIPLE_PATTERN = re.compile(r"^<([^>]+)> <([^>]+)> <([^>]+)> \.$")


def read_triples(snapshot: Path):
    with snapshot.open(encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            match = TRIPLE_PATTERN.match(line)
            if match:
                subject, predicate, obj = match.groups()
                yield line_number, subject, predicate, obj


def find_unresolved_references(snapshot: Path):
    declared_classes = set()
    references = []

    for line_number, subject, predicate, obj in read_triples(snapshot):
        if predicate == RDF_TYPE and obj == OWL_CLASS:
            declared_classes.add(subject)
        elif predicate in CHECKED_PREDICATES and obj.startswith(DBO):
            references.append((line_number, subject, predicate, obj))

    unresolved = [
        reference for reference in references if reference[3] not in declared_classes
    ]
    return unresolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "snapshot",
        nargs="?",
        type=Path,
        default=DEFAULT_SNAPSHOT,
        help="N-Triples snapshot to check (default: %(default)s)",
    )
    args = parser.parse_args()

    unresolved = find_unresolved_references(args.snapshot)
    if not unresolved:
        print(f"No unresolved dbo: class references in {args.snapshot}")
        return 0

    targets = defaultdict(list)
    for line_number, subject, predicate, obj in unresolved:
        targets[obj].append((line_number, subject, predicate))

    print(
        f"{len(unresolved)} unresolved dbo: class reference(s) "
        f"to {len(targets)} undeclared class(es) in {args.snapshot}:"
    )
    for target in sorted(targets):
        print(f"\n  <{target}>")
        for line_number, subject, predicate in targets[target]:
            short_predicate = predicate[len(RDFS):]
            print(f"    line {line_number}: <{subject}> rdfs:{short_predicate}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
