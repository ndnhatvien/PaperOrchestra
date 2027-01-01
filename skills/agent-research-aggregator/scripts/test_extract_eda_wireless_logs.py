#!/usr/bin/env python3
"""
test_extract_eda_wireless_logs.py — Regression tests for extract_eda_wireless_logs.py.
Runs stdlib-only via unittest.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_eda_wireless_logs import parse_eda_report, format_eda_markdown, parse_wireless_csv, format_wireless_markdown


class TestExtractEDAWirelessLogs(unittest.TestCase):

    def test_parse_synopsys_timing_area_power(self):
        sample_rpt = """
        Information: Updating design information...
        -----------------------------------------------------------------------------
        Design area: 421500.5
        Total cell area: 421500.5
        Total number of cells: 154200
        -----------------------------------------------------------------------------
        Clock period: 1.000 ns
        clock clk (rise edge)                    1.000      1.000
        data arrival time                                  -0.850
        -----------------------------------------------------------------------------
        slack (MET)                                         0.150
        -----------------------------------------------------------------------------
        Total Dynamic Power    =  42.5000 mW    (85%)
        Cell Leakage Power     =  850.2500 uW   (15%)
        Total Power            =  43.3503 mW
        """
        metrics = parse_eda_report(sample_rpt)
        self.assertEqual(metrics["clock_period_ns"], 1.0)
        self.assertIsNone(metrics["max_freq_mhz"])
        self.assertEqual(metrics["target_freq_mhz"], 1000.0)
        self.assertEqual(metrics["slack_ns"], 0.15)
        self.assertEqual(metrics["total_area_um2"], 421500.5)
        self.assertIsNone(metrics["gate_count"])
        self.assertEqual(metrics["cell_count"], 154200)
        self.assertEqual(metrics["dynamic_power_mw"], 42.5)
        self.assertAlmostEqual(metrics["leakage_power_uw"], 850.25)
        self.assertEqual(metrics["total_power_mw"], 43.3503)

        md = format_eda_markdown(metrics)
        self.assertIn("Target Clock Frequency (not Fmax)", md)
        self.assertIn("1000.00", md)
        self.assertIn("43.350", md)

    def test_parse_wireless_csv(self):
        sample_csv = """SNR_dB,BER_Baseline,BER_Proposed,SumRate_bps_Hz
0,0.125,0.082,1.85
5,0.045,0.012,3.42
10,0.008,0.0005,5.15
15,0.0006,0.00001,7.02
20,0.00003,0.00000,8.85
"""
        parsed = parse_wireless_csv(sample_csv)
        self.assertEqual(parsed["row_count"], 5)
        self.assertIn("BER_Proposed", parsed["columns"])
        self.assertEqual(parsed["rows"][2]["SNR_dB"], "10")
        self.assertEqual(parsed["rows"][2]["SumRate_bps_Hz"], "5.15")

        md = format_wireless_markdown(parsed)
        self.assertIn("SumRate_bps_Hz", md)
        self.assertIn("5.15", md)


if __name__ == "__main__":
    unittest.main()
