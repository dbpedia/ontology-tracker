import io
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_dbo_class_references as checker


def run_checker(content):
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "snapshot.nt"
        snapshot.write_text(content, encoding="utf-8")
        output = io.StringIO()
        with patch.object(sys, "argv", ["check_dbo_class_references.py", str(snapshot)]):
            with redirect_stdout(output):
                status = checker.main()
        return status, output.getvalue()


class CheckDboClassReferencesTests(unittest.TestCase):
    def test_reports_unresolved_references_and_ignores_other_triples(self):
        content = """\
<http://dbpedia.org/ontology/used> <http://www.w3.org/2000/01/rdf-schema#domain> <http://dbpedia.org/ontology/Declared> .
<http://dbpedia.org/ontology/used> <http://www.w3.org/2000/01/rdf-schema#range> <http://dbpedia.org/ontology/MissingRange> .
<http://dbpedia.org/ontology/Child> <http://www.w3.org/2000/01/rdf-schema#subClassOf> <http://dbpedia.org/ontology/MissingParent> .
<http://dbpedia.org/ontology/used> <http://www.w3.org/2000/01/rdf-schema#domain> <http://example.org/External> .
<http://dbpedia.org/ontology/Declared> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/2002/07/owl#Class> .
<http://dbpedia.org/ontology/Child> <http://www.w3.org/2000/01/rdf-schema#label> "Literal <http://dbpedia.org/ontology/Fake>"@en .
# <http://dbpedia.org/ontology/Commented> <http://www.w3.org/2000/01/rdf-schema#subClassOf> <http://dbpedia.org/ontology/Missing> .
"""
        status, output = run_checker(content)

        self.assertEqual(status, 1)
        self.assertIn("2 unresolved dbo: class reference(s) to 2 undeclared class(es)", output)
        self.assertIn("line 2: <http://dbpedia.org/ontology/used> rdfs:range", output)
        self.assertIn("line 3: <http://dbpedia.org/ontology/Child> rdfs:subClassOf", output)
        self.assertNotIn("Declared", output)
        self.assertNotIn("External", output)
        self.assertNotIn("Fake", output)
        self.assertNotIn("Commented", output)

    def test_returns_success_when_all_references_are_declared(self):
        content = """\
<http://dbpedia.org/ontology/used> <http://www.w3.org/2000/01/rdf-schema#range> <http://dbpedia.org/ontology/Declared> .
<http://dbpedia.org/ontology/Declared> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/2002/07/owl#Class> .
"""
        status, output = run_checker(content)
        self.assertEqual(status, 0)
        self.assertIn("No unresolved dbo: class references", output)

    def test_decodes_iri_escapes_before_comparing_terms(self):
        content = """\
<http://dbpedia.org/ontology/used> <http://www.w3.org/2000/01/rdf-schema#range> <http://dbpedia.org/ontology/Declared> .
<http://dbpedia.org/ontology/\\u0044eclared> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/2002/07/owl#Class> .
"""
        status, output = run_checker(content)

        self.assertEqual(status, 0)
        self.assertIn("No unresolved dbo: class references", output)

    def test_decodes_escaped_predicate_in_report_output(self):
        content = (
            "<http://dbpedia.org/ontology/used> "
            "<\\u0068ttp://www.w3.org/2000/01/rdf-schema#domain> "
            "<http://dbpedia.org/ontology/Missing> .\n"
        )
        status, output = run_checker(content)

        self.assertEqual(status, 1)
        self.assertIn(
            "line 1: <http://dbpedia.org/ontology/used> rdfs:domain", output
        )

    def test_accepts_tabs_trailing_comments_and_blank_node_subjects(self):
        content = (
            "<http://dbpedia.org/ontology/used>\t"
            "<http://www.w3.org/2000/01/rdf-schema#range>\t"
            "<http://dbpedia.org/ontology/MissingRange> . # trailing comment\n"
            "_:property <http://www.w3.org/2000/01/rdf-schema#domain> "
            "<http://dbpedia.org/ontology/MissingDomain> .\n"
        )
        status, output = run_checker(content)

        self.assertEqual(status, 1)
        self.assertIn("2 unresolved dbo: class reference(s)", output)
        self.assertIn("MissingRange", output)
        self.assertIn("line 2: _:property rdfs:domain", output)
        self.assertIn("MissingDomain", output)

    def test_accepts_compact_ntriples_whitespace_layouts(self):
        content = (
            "<http://dbpedia.org/ontology/used>"
            "<http://www.w3.org/2000/01/rdf-schema#range>"
            "<http://dbpedia.org/ontology/MissingCompact>.\n"
            "<http://dbpedia.org/ontology/used> "
            "<http://www.w3.org/2000/01/rdf-schema#domain> "
            "<http://dbpedia.org/ontology/MissingComment>.#comment\n"
        )
        status, output = run_checker(content)

        self.assertEqual(status, 1)
        self.assertIn("2 unresolved dbo: class reference(s)", output)
        self.assertIn("MissingCompact", output)
        self.assertIn("MissingComment", output)

    def test_groups_escaped_and_unescaped_targets_together(self):
        content = (
            "<http://dbpedia.org/ontology/used> "
            "<http://www.w3.org/2000/01/rdf-schema#range> "
            "<http://dbpedia.org/ontology/Missing> .\n"
            "<http://dbpedia.org/ontology/other> "
            "<http://www.w3.org/2000/01/rdf-schema#domain> "
            "<http://dbpedia.org/ontology/\\u004dissing> .\n"
        )
        status, output = run_checker(content)

        self.assertEqual(status, 1)
        self.assertIn("2 unresolved dbo: class reference(s) to 1 undeclared class(es)", output)
        self.assertIn("line 1: <http://dbpedia.org/ontology/used> rdfs:range", output)
        self.assertIn("line 2: <http://dbpedia.org/ontology/other> rdfs:domain", output)

    def test_accepts_valid_blank_node_label_characters(self):
        content = (
            "_:property- <http://www.w3.org/2000/01/rdf-schema#domain> "
            "<http://dbpedia.org/ontology/MissingHyphen> .\n"
            "_:property\u0301 <http://www.w3.org/2000/01/rdf-schema#range> "
            "<http://dbpedia.org/ontology/MissingMark> .\n"
        )
        status, output = run_checker(content)

        self.assertEqual(status, 1)
        self.assertIn("2 unresolved dbo: class reference(s)", output)
        self.assertIn("line 1: _:property- rdfs:domain", output)
        self.assertIn("line 2: _:property\u0301 rdfs:range", output)

    def test_blank_node_label_does_not_consume_literal_terms(self):
        content = (
            '_:s<urn:p>"<http://www.w3.org/2000/01/rdf-schema#range>'
            '<http://dbpedia.org/ontology/Fake"^^<urn:t>.\n'
        )
        status, output = run_checker(content)

        self.assertEqual(status, 0)
        self.assertIn("No unresolved dbo: class references", output)


if __name__ == "__main__":
    unittest.main()
