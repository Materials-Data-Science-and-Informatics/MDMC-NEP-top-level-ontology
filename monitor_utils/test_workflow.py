"""Regression checks for workflow semantics and its documentation generator."""

import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rdflib import BNode, Graph, Namespace, OWL, RDF, RDFS
from rdflib.compare import isomorphic

import regenerate_serializations as generator


ROOT = Path(__file__).resolve().parent.parent
MODULE = ROOT / "PRIMA/workflow/ver_3_0"
WF = Namespace("https://purls.helmholtz-metadaten.de/prima/workflow#")
OBO = Namespace("http://purl.obolibrary.org/obo/")
EXPERIMENT = Namespace("https://purls.helmholtz-metadaten.de/prima/experiment#")
EX = Namespace("https://example.org/workflow-regression/")
ROBOT = ROOT / "monitor_utils/tools/robot.jar"


def local_closure():
    graph = Graph()
    for path in ["core/ver_3_0/prima-core.owl",
                 "experiment/ver_3_0/prima-experiment.owl",
                 "workflow/ver_3_0/prima-workflow.owl"]:
        graph.parse(ROOT / "PRIMA" / path)
    # Supply the exact local import closure without network resolution.
    for ontology in list(graph.subjects(RDF.type, OWL.Ontology)):
        graph.remove((ontology, None, None))
    graph.add((EX.ontology, RDF.type, OWL.Ontology))
    return graph


class DocumentationTests(unittest.TestCase):
    def test_serializations_preserve_axioms(self):
        source = Graph().parse(MODULE / "prima-workflow.owl")
        for extension in ["ttl", "jsonld"]:
            with self.subTest(extension=extension):
                self.assertTrue(isomorphic(source, Graph().parse(
                    MODULE / f"prima-workflow.{extension}")))

    def test_local_imports_resolve_workflow_to_current_core(self):
        source = Graph().parse(MODULE / "prima-workflow.owl")
        self.assertEqual({str(iri) for iri in source.objects(None, OWL.imports)},
                         {"https://purls.helmholtz-metadaten.de/prima/core"})
        with tempfile.TemporaryDirectory() as tmp:
            documents = generator.prepare_local_v3_imports(ROOT, Path(tmp))
            graph = Graph().parse(documents["workflow_v3"])
            imports = set(graph.objects(None, OWL.imports))
            self.assertEqual({str(iri) for iri in imports},
                             {documents["core_v3"].as_uri()})

    def test_viewer_data_and_documentation_refer_to_this_module(self):
        main = MODULE / "prima-workflow.owl.json"
        served = MODULE / "webvowl/data/prima-workflow.json"
        self.assertEqual(main.read_bytes(), served.read_bytes())
        data = json.loads(main.read_text())
        self.assertEqual(data["header"]["iri"], str(WF).rstrip("#"))
        classes = {item.get("iri") for item in data["classAttribute"]}
        class_iris = {item["id"]: item.get("iri") for item in data["classAttribute"]}
        properties = {item.get("iri"): item for item in data["propertyAttribute"]}
        self.assertTrue({str(WF.Schedule), str(WF.ScheduleEntry),
                         str(WF.ScheduledActionSpecification)} <= classes)
        for term, domain, range_ in [
                (WF.hasScheduleEntry, WF.Schedule, WF.ScheduleEntry),
                (WF.hasScheduledAction, WF.ScheduleEntry, WF.ScheduledActionSpecification),
                (WF.executesActionSpecification, OBO.COB_0000082, OBO.IAO_0000007)]:
            with self.subTest(term=term):
                self.assertIn(str(term), properties)
                self.assertEqual(class_iris[properties[str(term)]["domain"]], str(domain))
                self.assertEqual(class_iris[properties[str(term)]["range"]], str(range_))
        self.assertIn('webvowl/index.html#prima-workflow',
                      (MODULE / "index.html").read_text())
        self.assertIn('href="#prima-workflow" id="prima-workflow"',
                      (MODULE / "webvowl/index.html").read_text())
        self.assertIn('#opts=doc=0;#prima-workflow',
                      (MODULE / "webvowl/index.html").read_text())

    def test_requested_vowl_failure_returns_nonzero(self):
        with patch.object(generator.sys, "argv", ["generator", "workflow_v3", "--vowl"]), \
             patch.object(generator.os, "chdir"), \
             patch.object(generator, "regenerate_module", return_value=True), \
             patch.object(generator, "regenerate_vowl", return_value=False), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as result:
                generator.main()
        self.assertEqual(result.exception.code, 1)


@unittest.skipUnless(ROBOT.exists() and shutil.which("java"),
                     "HermiT checks require Java and monitor_utils/tools/robot.jar")
class WorkflowReasoningTests(unittest.TestCase):
    def test_saved_files_load_core_through_catalog(self):
        core = Namespace("https://purls.helmholtz-metadaten.de/prima/core#")
        with tempfile.TemporaryDirectory() as tmp:
            for extension in ["owl", "ttl"]:
                with self.subTest(extension=extension):
                    output = Path(tmp) / f"closure-{extension}.ttl"
                    result = subprocess.run([
                        "java", "-jar", str(ROBOT), "merge",
                        "--input", str(MODULE / f"prima-workflow.{extension}"),
                        "--catalog", str(MODULE / "catalog-v001.xml"),
                        "--collapse-import-closure", "true", "--output", str(output),
                    ], capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    loaded = Graph().parse(output)
                    self.assertIn((core.Protocol, RDFS.subClassOf, OBO.IAO_0000104), loaded)
                    self.assertIn((core.Study, RDFS.subClassOf, OBO.COB_0000035), loaded)

    def reason(self, graph):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.owl"
            output = Path(tmp) / "reasoned.owl"
            graph.serialize(source, format="xml")
            result = subprocess.run([
                "java", "-jar", str(ROBOT), "reason", "--input", str(source),
                "--reasoner", "HermiT", "--axiom-generators", "ClassAssertion SubClass",
                "--include-indirect", "true", "--output", str(output),
            ], capture_output=True, text=True, timeout=90)
            return result, Graph().parse(output) if output.exists() else None

    def test_attempts_and_completed_part_do_not_complete_whole_run(self):
        graph = local_closure()
        graph.add((EX.entry, WF.hasScheduledAction, EX.day2))
        graph.add((EX.entry, WF.hasScheduledAction, EX.other_action))
        graph.add((EX.day2, OWL.differentFrom, EX.other_action))
        graph.add((EX.entry4, WF.hasScheduledAction, EX.day4))
        graph.add((EX.attempt, WF.executesActionSpecification, EX.day2))
        graph.add((EX.attempt, WF.executesActionSpecification, EX.other_action))
        graph.add((EX.retry, WF.executesActionSpecification, EX.day2))
        graph.add((EX.attempt, OWL.differentFrom, EX.retry))
        graph.add((EX.completed, RDF.type, EXPERIMENT.Measurement))
        graph.add((EX.completed, WF.executesActionSpecification, EX.day2))
        graph.add((EX.run, RDF.type, OBO.COB_0000082))
        graph.add((EX.run, OBO.BFO_0000117, EX.completed))
        # Required protocol parts may be anonymous under OWL's open world.
        graph.add((EX.protocol, RDF.type, Namespace(
            "https://purls.helmholtz-metadaten.de/prima/core#").Protocol))
        result, inferred = self.reason(graph)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for activity in [EX.attempt, EX.retry, EX.run]:
            self.assertIn((activity, RDF.type, OBO.COB_0000082), inferred)
            self.assertNotIn((activity, RDF.type, OBO.COB_0000035), inferred)
        self.assertIn((EX.entry, RDF.type, WF.ScheduleEntry), inferred)
        self.assertIn((EX.day2, RDF.type, WF.ScheduledActionSpecification), inferred)
        self.assertIn((EX.day2, RDF.type, OBO.IAO_0000007), inferred)
        self.assertIn((EX.completed, RDF.type, OBO.COB_0000035), inferred)
        self.assertNotIn((EX.day4, RDF.type, OBO.BFO_0000015), inferred)

    def test_information_cannot_also_be_an_actual_process(self):
        graph = local_closure()
        graph.add((EX.instruction, RDF.type, OBO.IAO_0000007))
        graph.add((EX.instruction, RDF.type, OBO.BFO_0000015))
        result, _ = self.reason(graph)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inconsistent", (result.stdout + result.stderr).lower())

    def test_characteristic_link_to_instruction_is_incompatible(self):
        graph = local_closure()
        # Core's RO excerpt omits this upstream range. The conflict arises
        # when the actual RO axiom is loaded, as the alignment note explains.
        graph.add((OBO.RO_0000053, RDFS.range, OBO.BFO_0000020))
        graph.add((EX.entry, OBO.RO_0000053, EX.instruction))
        graph.add((EX.instruction, RDF.type, OBO.IAO_0000007))
        result, _ = self.reason(graph)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inconsistent", (result.stdout + result.stderr).lower())

    def test_protocol_inherits_both_required_part_types(self):
        core = Namespace("https://purls.helmholtz-metadaten.de/prima/core#")
        for part_type in [OBO.IAO_0000005, OBO.IAO_0000007]:
            with self.subTest(part_type=part_type):
                graph = local_closure()
                restriction, forbidden = BNode(), BNode()
                graph.add((EX.protocol, RDF.type, core.Protocol))
                graph.add((EX.protocol, RDF.type, restriction))
                graph.add((restriction, RDF.type, OWL.Restriction))
                graph.add((restriction, OWL.onProperty, OBO.BFO_0000051))
                graph.add((restriction, OWL.allValuesFrom, forbidden))
                graph.add((forbidden, RDF.type, OWL.Class))
                graph.add((forbidden, OWL.complementOf, part_type))
                result, _ = self.reason(graph)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("inconsistent", (result.stdout + result.stderr).lower())


if __name__ == "__main__":
    unittest.main()
