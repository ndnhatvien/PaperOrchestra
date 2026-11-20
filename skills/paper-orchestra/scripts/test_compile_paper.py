#!/usr/bin/env python3
"""
test_compile_paper.py — Unit tests for compile_paper.py.
Verifies log parsing and resource staging.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compile_paper import parse_tex_log, stage_resources


SAMPLE_LOG_WITH_WARNINGS = r"""
This is pdfTeX, Version 3.141592653
(./paper.tex
LaTeX2e <2026-06-01>
No file paper.bbl.
LaTeX Warning: Citation `smith2023ris' on page 1 undefined on input line 42.
LaTeX Warning: Citation `johnson2024thz' on page 1 undefined on input line 43.
LaTeX Warning: Reference `eq:beamforming' on page 2 undefined on input line 85.
! Undefined control sequence.
l.102 \invalidsymbol
"""


class TestCompilePaper(unittest.TestCase):

    def test_parse_tex_log_extracts_findings(self):
        analysis = parse_tex_log(SAMPLE_LOG_WITH_WARNINGS)
        self.assertIn("Undefined control sequence.", analysis["fatal_errors"])
        self.assertIn("smith2023ris", analysis["undefined_citations"])
        self.assertIn("johnson2024thz", analysis["undefined_citations"])
        self.assertIn("eq:beamforming", analysis["undefined_refs"])

    def test_stage_resources(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            draft = os.path.join(tmpdir, "input_draft.tex")
            with open(draft, "w") as f:
                f.write(r"\documentclass{article}\begin{document}Hello\end{document}")

            bib = os.path.join(tmpdir, "input_refs.bib")
            with open(bib, "w") as f:
                f.write("@article{test, title={Test}}")

            out_dir = os.path.join(tmpdir, "final")
            stage_resources(draft, bib, None, None, out_dir)

            self.assertTrue(os.path.isfile(os.path.join(out_dir, "paper.tex")))
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "refs.bib")))


if __name__ == "__main__":
    unittest.main()
