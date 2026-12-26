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

PN_CHARS_BASE = (
    r"A-Za-z"
    r"\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF"
    r"\u0370-\u037D\u037F-\u1FFF"
    r"\u200C-\u200D\u2070-\u218F"
    r"\u2C00-\u2FEF\u3001-\uD7FF"
    r"\uF900-\uFDCF\uFDF0-\uFFFD"
    r"\U00010000-\U000EFFFF"
)
BLANK_NODE_LABEL = (
    r"_:[" + PN_CHARS_BASE + r"_0-9:]"
    r"(?:[" + PN_CHARS_BASE + r"_:\-0-9\u00B7\u0300-\u036F\u203F-\u2040.]*"
    r"[" + PN_CHARS_BASE + r"_:\-0-9\u00B7\u0300-\u036F\u203F-\u2040])?"
)
TRIPLE_PATTERN = re.compile(
    r"^(?:<(?P<iri_subject>[^>]+)>|(?P<blank_subject>" + BLANK_NODE_LABEL + r"))"
    r"[ \t]*<(?P<predicate>[^>]+)>"
    r"[ \t]*<(?P<object>[^>]+)>"
    r"[ \t]*\.(?:[ \t]*#.*)?$"
)
IRI_ESCAPE = re.compile(r"\\(?:u([0-9A-Fa-f]{4})|U([0-9A-Fa-f]{8}))")


def decode_iri(value: str) -> str:
    return IRI_ESCAPE.sub(
        lambda match: chr(int(match.group(1) or match.group(2), 16)), value
    )


def read_triples(snapshot: Path):
    with snapshot.open(encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            match = TRIPLE_PATTERN.match(line)
            if match:
                subject = (
                    match.group("iri_subject")
                    if match.group("iri_subject") is not None
                    else match.group("blank_subject")
                )
                yield (
                    line_number,
                    subject,
                    match.group("predicate"),
                    match.group("object"),
                )


def find_unresolved_references(snapshot: Path):
    declared_classes = set()
    references = []

    for line_number, subject, predicate, obj in read_triples(snapshot):
        decoded_predicate = decode_iri(predicate)
        decoded_object = decode_iri(obj)
        decoded_subject = (
            subject if subject.startswith("_:") else decode_iri(subject)
        )
        if decoded_predicate == RDF_TYPE and decoded_object == OWL_CLASS:
            declared_classes.add(decoded_subject)
        elif decoded_predicate in CHECKED_PREDICATES and decoded_object.startswith(DBO):
            references.append((line_number, subject, predicate, obj))

    unresolved = [
        reference for reference in references
        if decode_iri(reference[3]) not in declared_classes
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
        targets[decode_iri(obj)].append((line_number, subject, predicate))

    print(
        f"{len(unresolved)} unresolved dbo: class reference(s) "
        f"to {len(targets)} undeclared class(es) in {args.snapshot}:"
    )
    for target in sorted(targets):
        print(f"\n  <{target}>")
        for line_number, subject, predicate in targets[target]:
            short_predicate = decode_iri(predicate)[len(RDFS):]
            subject_term = subject if subject.startswith("_:") else f"<{subject}>"
            print(
                f"    line {line_number}: {subject_term} rdfs:{short_predicate}"
            )
    return 1


if __name__ == "__main__":
    sys.exit(main())
