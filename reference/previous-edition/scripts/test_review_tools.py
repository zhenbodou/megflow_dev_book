"""Regression cases for real false-pass bugs found in the book tools."""
import importlib.util
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


audit = module("audit", "examples/model_audit/audit_model.py")
trace = module("trace", "examples/graph_trace/trace_toml.py")
html = module("check_html", "scripts/check_html.py")


class AuditCases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "model.bin").write_bytes(b"teaching payload")
        self.param = {
            "model_type": "TeachingOnly", "model_framework": "MOCK", "device": "CPU",
            "files": [{"name": "model.bin", "md5": hashlib.md5(b"teaching payload").hexdigest()}],
            "inputs": [{"tensor_shape": [1, 3, 2, 2], "batch_size": 1}],
            "outputs": [{"tensor_name": "scores", "output_mapping_table": [{"offset": 0}]}],
        }

    def run_audit(self):
        (self.root / "param.json").write_text(json.dumps(self.param))
        return audit.audit(self.root)

    def test_valid_fixture(self):
        self.assertEqual(self.run_audit()[0], [])

    def test_empty_and_nonobject_rejected(self):
        for param in ({}, [], None):
            self.param = param
            self.assertTrue(self.run_audit()[0])

    def test_corrupt_model_fails(self):
        (self.root / "model.bin").write_bytes(b"changed")
        self.assertTrue(any("MD5 mismatch" in x for x in self.run_audit()[0]))

    def test_wrong_anchor_never_reported_ok(self):
        (self.root / "anchor.txt").write_bytes(b"anchor")
        self.param["anchor_file_infos"] = [{"files": [{"filepath": "anchor.txt", "md5": "0" * 32}]}]
        errors, summary = self.run_audit()
        self.assertTrue(errors)
        self.assertIs(summary["anchors"][0]["md5_ok"], False)

    def test_absent_checksum_is_unverified(self):
        self.param["files"][0].pop("md5")
        errors, summary = self.run_audit()
        self.assertFalse(errors)
        self.assertIsNone(summary["files"][0]["md5_ok"])

    def test_missing_payload_and_shape_mismatch(self):
        self.param["files"][0]["name"] = "absent.bin"
        self.param["inputs"][0]["batch_size"] = 8
        self.assertGreaterEqual(len(self.run_audit()[0]), 2)

    def test_sparse_mapping_is_not_rejected(self):
        self.param["outputs"][0]["output_mapping_table"] = [{"offset": 2}, {"offset": 7}]
        self.assertFalse(self.run_audit()[0])

    def test_path_escape_rejected(self):
        self.param["files"][0]["name"] = "../model.bin"
        self.assertTrue(any("escapes" in x for x in self.run_audit()[0]))


class TraceCases(unittest.TestCase):
    def test_unknown_variable_and_complex_template_fail(self):
        for text in ("port={{UNKNOWN}}", "{% if enabled %}x{% endif %}"):
            with self.assertRaises(ValueError):
                trace.render(text, {})

    def test_boolean_rendered_as_toml_literal(self):
        self.assertEqual(trace.render("x={{FLAG}}", {"FLAG": True}), "x=true")

    def test_nested_missing_config_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "graph.toml"
            path.write_text('''main="main"
[[graphs]]
name="main"
[[graphs.nodes]]
name="alarm"
ty="AlarmV2"
[graphs.nodes.params]
event_config_path="absent.json"
''')
            proc = subprocess.run([sys.executable, str(ROOT / "examples/graph_trace/trace_toml.py"), str(path), "--workspace", tmp, "--json"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertIn("absent.json", proc.stdout)


class HtmlCases(unittest.TestCase):
    def test_missing_fragment_and_file_are_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text('<h1 id="valid">Hi</h1><a href="#valid">ok</a><a href="#missing">bad</a><img src="absent.svg">')
            errors = html.check(root)
            self.assertEqual(len(errors), 2)


if __name__ == "__main__":
    unittest.main()
