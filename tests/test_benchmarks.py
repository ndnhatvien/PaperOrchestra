"""Regression tests for benchmark reporting and protocol validation."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BenchmarkReports(unittest.TestCase):
    def test_integrity_suite_has_expanded_cases(self):
        sys.path.insert(0, str(ROOT / "benchmarks"))
        from integrity_benchmark import evaluate
        report = evaluate(ROOT)
        self.assertGreaterEqual(report["total"], 22)
        self.assertEqual(report["passed"], report["total"])

    def test_runtime_report_marks_tokens_unmeasured_without_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "runtime.json"
            r = subprocess.run([sys.executable, str(ROOT / "benchmarks/runtime_benchmark.py"),
                                "--root", ROOT, "--out", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            report = json.loads(out.read_text())
            self.assertEqual(report["model_runner"]["status"], "not_configured")
            self.assertEqual(report["deterministic_integrity"]["passed"], 22)

    def test_quality_protocol_validates_frozen_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "quality.json"
            r = subprocess.run([sys.executable, str(ROOT / "benchmarks/quality_benchmark.py"),
                                "--root", ROOT, "--out", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            report = json.loads(out.read_text())
            self.assertEqual(report["status"], "protocol_only")
            self.assertEqual(report["case_count"], 3)

    def test_quality_results_require_complete_pairs(self):
        sys.path.insert(0, str(ROOT / "benchmarks"))
        from quality_benchmark import load_cases, validate_results
        manifest, errors = load_cases(ROOT, ROOT / "benchmarks/quality-cases.json")
        self.assertEqual(errors, [])
        report, result_errors = validate_results(manifest, {"runs": []})
        self.assertEqual(report, {})
        self.assertTrue(result_errors)


if __name__ == "__main__":
    unittest.main()
