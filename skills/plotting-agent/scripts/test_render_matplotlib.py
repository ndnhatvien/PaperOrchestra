#!/usr/bin/env python3
"""
test_render_matplotlib.py — Unit tests for render_matplotlib.py.
Verifies standard and engineering chart types (semilogy, cdf, pareto, shmoo).
"""
import os
import sys
import tempfile
import unittest

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from render_matplotlib import make_axes, RENDERERS
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


@unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib is not installed in the local environment")
class TestRenderMatplotlib(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmpdir.cleanup()
        plt.close("all")

    def _render_spec(self, spec, filename):
        fig, ax = make_axes(spec)
        renderer = RENDERERS[spec["type"]]
        renderer(ax, spec)
        out_path = os.path.join(self.tmpdir.name, filename)
        fig.savefig(out_path)
        plt.close(fig)
        self.assertTrue(os.path.exists(out_path))
        self.assertGreater(os.path.getsize(out_path), 1000)

    def test_render_semilogy_ber(self):
        spec = {
            "type": "semilogy",
            "aspect_ratio": "4:3",
            "xlabel": "SNR [dB]",
            "ylabel": "BER",
            "series": [
                {"name": "Proposed 6G RIS", "x": [0, 5, 10, 15, 20], "y": [0.1, 0.01, 1e-3, 1e-4, 1e-5]},
                {"name": "Baseline SISO", "x": [0, 5, 10, 15, 20], "y": [0.2, 0.08, 0.02, 0.005, 0.001]}
            ]
        }
        self._render_spec(spec, "ber_curve.png")

    def test_render_cdf(self):
        spec = {
            "type": "cdf",
            "aspect_ratio": "16:9",
            "xlabel": "User Rate [bps/Hz]",
            "series": [
                {"name": "Cell-Free MIMO", "x": [1.0, 2.5, 4.0, 5.5, 7.0], "y": [0.05, 0.2, 0.6, 0.9, 1.0]}
            ]
        }
        self._render_spec(spec, "cdf_curve.png")

    def test_render_pareto_tradeoff(self):
        spec = {
            "type": "pareto",
            "x_goal": "max", "y_goal": "max",
            "aspect_ratio": "3:2",
            "xlabel": "Throughput [TOPS]",
            "ylabel": "Energy Efficiency [TOPS/W]",
            "series": [
                {"name": "Prior Arts", "x": [1.0, 1.5, 2.0], "y": [15.0, 20.0, 25.0]},
                {"name": "This Work (Pareto)", "x": [1.2, 2.4, 3.6], "y": [55.0, 48.0, 38.0], "is_pareto": True}
            ]
        }
        self._render_spec(spec, "pareto_plot.png")

    def test_render_shmoo(self):
        spec = {
            "type": "shmoo",
            "aspect_ratio": "1:1",
            "xlabel": "Supply Voltage [V]",
            "ylabel": "Clock Frequency [MHz]",
            "x_labels": ["0.6", "0.7", "0.8", "0.9"],
            "y_labels": ["400", "800", "1200"],
            "matrix": [
                [1, 1, 1, 1],
                [0, 1, 1, 1],
                [0, 0, 1, 1]
            ]
        }
        self._render_spec(spec, "shmoo_plot.png")


if __name__ == "__main__":
    unittest.main()
