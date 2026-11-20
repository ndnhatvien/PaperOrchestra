#!/usr/bin/env python3
"""
test_math_sanity.py — Regression tests for math_sanity.py.
Runs stdlib-only via unittest.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from math_sanity import lint_math, strip_comments


class TestMathSanity(unittest.TestCase):

    def test_clean_document_has_no_findings(self):
        tex = r"""
        \begin{equation}
        \label{eq:channel}
        \mathbf{y} = \mathbf{H}\mathbf{x} + \mathbf{n}
        \end{equation}
        As derived in \eqref{eq:channel}, the received signal with complexity $\mathcal{O}(M^3)$ satisfies the bound.
        """
        findings = lint_math(tex)
        self.assertEqual(findings, [])

    def test_escaped_percent_is_not_comment(self):
        tex = r"""
        The block error rate decreases by 15\% when using beamformer \eqref{eq:bf}.
        \begin{equation}
        \label{eq:bf}
        \mathbf{w} = \mathbf{h} / \|\mathbf{h}\|
        \end{equation}
        """
        findings = lint_math(tex)
        self.assertEqual(findings, [])

    def test_mismatched_environment_is_error(self):
        tex = r"""
        \begin{equation}
        \mathbf{y} = \mathbf{H}\mathbf{x}
        \end{align}
        """
        findings = lint_math(tex)
        err_codes = [f["code"] for f in findings if f["severity"] == "ERROR"]
        self.assertIn("unbalanced-env", err_codes)

    def test_unbalanced_display_brackets(self):
        tex = r"""
        \[
        x = y + z
        """
        findings = lint_math(tex)
        err_codes = [f["code"] for f in findings if f["severity"] == "ERROR"]
        self.assertIn("unbalanced-display-brackets", err_codes)

    def test_odd_dollar_signs_is_error(self):
        tex = r"""
        In this system, $x \in \mathbb{C} is the scalar transmit symbol.
        """
        findings = lint_math(tex)
        err_codes = [f["code"] for f in findings if f["severity"] == "ERROR"]
        self.assertIn("unbalanced-inline-dollar", err_codes)

    def test_missing_equation_label_is_error(self):
        tex = r"""
        Substituting into \eqref{eq:nonexistent_beamforming}, we obtain optimal power.
        """
        findings = lint_math(tex)
        err_codes = [f["code"] for f in findings if f["severity"] == "ERROR"]
        self.assertIn("missing-equation-label", err_codes)

    def test_unreferenced_equation_is_warn(self):
        tex = r"""
        \begin{equation}
        \label{eq:orphan_energy}
        E = mc^2
        \end{equation}
        """
        findings = lint_math(tex)
        warn_codes = [f["code"] for f in findings if f["severity"] == "WARN"]
        self.assertIn("unreferenced-equation", warn_codes)

    def test_raw_big_o_is_warn(self):
        tex = r"""
        The complexity of the proposed algorithm is O(K M^3) per iteration.
        """
        findings = lint_math(tex)
        warn_codes = [f["code"] for f in findings if f["severity"] == "WARN"]
        self.assertIn("raw-big-o-notation", warn_codes)

    def test_mathbf_greek_is_warn(self):
        tex = r"""
        \begin{equation}
        \label{eq:phase}
        \mathbf{\theta} = [\theta_1, \dots, \theta_M]^T
        \end{equation}
        In \eqref{eq:phase}, the vector is defined.
        """
        findings = lint_math(tex)
        warn_codes = [f["code"] for f in findings if f["severity"] == "WARN"]
        self.assertIn("mathbf-greek", warn_codes)


if __name__ == "__main__":
    unittest.main()
