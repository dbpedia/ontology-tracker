# DBpedia Ontology Issue tracker

[![Build Status](https://travis-ci.org/dbpedia/ontology-tracker.svg?branch=master)](https://travis-ci.org/dbpedia/ontology-tracker)

 This repository is used as an issue tracker (https://github.com/dbpedia/ontology-tracker/issues) for modification requests in the DBpedia Ontology and also will be updated with new snapshots of the DBpedia ontology (~every 30 minutes if changes occured).

## Checking unresolved `dbo:` class references

`scripts/check_dbo_class_references.py` checks that `rdfs:domain`,
`rdfs:range`, and `rdfs:subClassOf` targets in the `dbo:` namespace are declared
as `owl:Class`. It exits with status `1` when unresolved references are found.

Run it against the checked-in snapshot:

```sh
python3 scripts/check_dbo_class_references.py
```

Or pass an explicit N-Triples snapshot:

```sh
python3 scripts/check_dbo_class_references.py path/to/dbo-snapshots.nt
```

The scheduled snapshot workflow writes the result to the workflow summary
without blocking snapshot publication while
[#50](https://github.com/dbpedia/ontology-tracker/issues/50) remains open.


