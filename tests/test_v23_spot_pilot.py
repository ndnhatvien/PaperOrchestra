"""Synthetic controls for the offline, blinded SPOT pilot protocol (no real labels)."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "benchmarks" / "v23_audit" / "spot-pilot"


class SpotPilotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.gold = self.root / "gold.json"
        self.write("gold.json", [{"paper_id": "source", "gold_id": "G1", "error_annotation": "synthetic error"}])
        self.write("private-mapping.json", {
            "case_to_source": {"C01": "source"},
            "method_to_version": {"method-X": "V2.2", "method-Y": "V2.3"},
        })
        self.write("input/manifest.json", {"sample": [{"case": "C01", "images": []}]})
        p = self.root / "input/C01/paper.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("A synthetic numerical statement.\n", encoding="utf-8")
        for arm in ("method-X", "method-Y"):
            findings = []
            for j in range(3):
                findings.append({
                    "id": f"F{j}", "priority": "P1", "category": "math",
                    "anchor": {"start": 1, "end": 1, "excerpt": "synthetic numerical" if j < 2 else "invented text"},
                    "other_anchors": [], "images": [], "issue": "specific synthetic",
                    "consequence": "synthetic", "repair": "synthetic",
                    "verification": "confirmed", "reason": "specific synthetic",
                    "tool_receipts": [],
                })
            self.write(f"out-{arm}/C01.json", {
                "case": "C01", "findings": findings,
                "coverage": {"text_read": True, "images_inspected": [], "limitations": [],
                             "skill_tools": [], "method_files_read": []},
            })

    def write(self, name, value):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(value), encoding="utf-8")

    def call(self, name, *args, success=True):
        cmd = [sys.executable, str(SCRIPT / name), "--pilot", str(self.root), *map(str, args)]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def blind(self):
        self.call("blind.py", "--gold", self.gold)
        return json.loads((self.root / "judge-input/C01.json").read_text())

    def judge(self, blind):
        self.write("judge-output/C01.json", {
            "case": "C01", "judgments": [
                {"blind_id": p["blind_id"], "validity": "supported" if p["anchor_valid"] else "unsupported",
                 "gold_matches": ["G1"] if p["anchor_valid"] else [], "reason": "synthetic"}
                for p in blind["predictions"]
            ],
        })

    def test_blind_redacts_arm_identifiers_and_receipts(self):
        d = self.blind()
        self.assertEqual(len(d["predictions"]), 6)
        self.assertEqual(sum(p["anchor_valid"] for p in d["predictions"]), 4)
        self.assertTrue(all("arm" not in p and "tool_receipts" not in p and "original_id" not in p
                            for p in d["predictions"]))

    def test_one_to_one_matches(self):
        d = self.blind()
        self.judge(d)
        self.call("score.py")
        r = json.loads((self.root / "results-private.json").read_text())
        for arm in ("V2.2", "V2.3"):
            self.assertEqual(r["results"][arm]["matches"], 1)
            self.assertEqual(r["results"][arm]["predictions"], 3)
            self.assertEqual(r["results"][arm]["invalid_anchor"], 1)
            self.assertAlmostEqual(r["results"][arm]["precision"], 1 / 3)

    def test_modified_frozen_prediction_rejected(self):
        d = self.blind()
        self.judge(d)
        self.write("out-method-X/C01.json", {"modified": True})
        self.call("score.py", success=False)

    def test_missing_judgment_rejected(self):
        d = self.blind()
        self.judge({"predictions": d["predictions"][:-1]})
        self.call("score.py", success=False)


if __name__ == "__main__":
    unittest.main()
