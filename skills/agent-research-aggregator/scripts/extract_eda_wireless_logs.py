#!/usr/bin/env python3
"""
extract_eda_wireless_logs.py — Ingest EDA hardware synthesis/timing reports
(Synopsys, Cadence, OpenROAD) and wireless simulation logs (CSV / tabular text)
and format them into structured entries for experimental_log.md.

Supported Formats:
  1. EDA Reports:
     - Timing: parses slack, critical path delay, clock period, max frequency.
     - Area: parses cell area, combinational/sequential area, gate count.
     - Power: parses dynamic power, leakage power, total power.
  2. Wireless / Numerical Simulation Logs:
     - CSV/TSV: parses SNR, BER, SER, Sum-Rate, Spectral Efficiency, Iterations.
     - Extracts baseline comparisons and milestone metrics (e.g., SNR at BER 10^-3).

Usage:
  python extract_eda_wireless_logs.py --in report.rpt [--type eda|wireless] [--out experimental_log.md] [--append]
"""
import argparse
import csv
import json
import os
import re
import sys


def parse_eda_report(text: str) -> dict:
    """Parse EDA synthesis, timing, power, and area text reports."""
    metrics = {
        "clock_period_ns": None,
        "slack_ns": None,
        "max_freq_mhz": None,
        "total_area_um2": None,
        "gate_count": None,
        "dynamic_power_mw": None,
        "leakage_power_uw": None,
        "total_power_mw": None,
    }

    # 1. Timing: clock period & slack
    # Look for clock period: "clock clk (rise edge) ... 1.00" or "clock period: 1.25"
    clk_m = re.search(r"(?:clock\s+(?:period|clk(?:\s*\([^)]*\))?)|Period\s*:?)\s*[:=]?\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if clk_m:
        metrics["clock_period_ns"] = float(clk_m.group(1))
        if metrics["clock_period_ns"] > 0:
            metrics["max_freq_mhz"] = round(1000.0 / metrics["clock_period_ns"], 2)

    slack_m = re.search(r"slack\s*\((?:MET|VIOLATED)\)\s*[:=]?\s*([+-]?\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if slack_m:
        metrics["slack_ns"] = float(slack_m.group(1))

    # 2. Area: Total cell area / Design area
    area_m = re.search(r"(?:Total\s+cell\s+area|Design\s+area|Total\s+Area)\s*[:=]?\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if area_m:
        metrics["total_area_um2"] = float(area_m.group(1))

    gates_m = re.search(r"(?:Total\s+number\s+of\s+cells|Gate\s+count|Cell\s+Count)\s*[:=]?\s*(\d+)", text, re.IGNORECASE)
    if gates_m:
        metrics["gate_count"] = int(gates_m.group(1))

    # 3. Power: Dynamic, Leakage, Total
    dyn_m = re.search(r"(?:Total\s+Dynamic\s+Power|Dynamic\s+Power)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(mW|uW|nW)?", text, re.IGNORECASE)
    if dyn_m:
        val = float(dyn_m.group(1))
        unit = (dyn_m.group(2) or "mW").lower()
        if unit == "uw":
            val /= 1000.0
        elif unit == "nw":
            val /= 1000000.0
        metrics["dynamic_power_mw"] = round(val, 4)

    leak_m = re.search(r"(?:Cell\s+Leakage\s+Power|Leakage\s+Power)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(mW|uW|nW)?", text, re.IGNORECASE)
    if leak_m:
        val = float(leak_m.group(1))
        unit = (leak_m.group(2) or "uW").lower()
        if unit == "mw":
            val *= 1000.0
        elif unit == "nw":
            val /= 1000.0
        metrics["leakage_power_uw"] = round(val, 4)

    tot_pwr_m = re.search(r"(?:Total\s+Power)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(mW|uW|nW)?", text, re.IGNORECASE)
    if tot_pwr_m:
        val = float(tot_pwr_m.group(1))
        unit = (tot_pwr_m.group(2) or "mW").lower()
        if unit == "uw":
            val /= 1000.0
        elif unit == "nw":
            val /= 1000000.0
        metrics["total_power_mw"] = round(val, 4)
    elif metrics["dynamic_power_mw"] is not None and metrics["leakage_power_uw"] is not None:
        metrics["total_power_mw"] = round(metrics["dynamic_power_mw"] + metrics["leakage_power_uw"] / 1000.0, 4)

    return metrics


def format_eda_markdown(metrics: dict, filename: str = "EDA Report") -> str:
    md = [f"### EDA Hardware Synthesis & PPA Summary ({filename})\n"]
    md.append("| Metric | Measured / Synthesized Value | Unit | Direction |")
    md.append("|:---|:---|:---|:---:|")

    if metrics.get("max_freq_mhz") is not None:
        md.append(f"| Max Clock Frequency | {metrics['max_freq_mhz']:.2f} | MHz | ↑ |")
    if metrics.get("clock_period_ns") is not None:
        md.append(f"| Clock Period | {metrics['clock_period_ns']:.3f} | ns | ↓ |")
    if metrics.get("slack_ns") is not None:
        status = "MET" if metrics['slack_ns'] >= 0 else "VIOLATED"
        md.append(f"| Worst Setup Slack | {metrics['slack_ns']:+.3f} ({status}) | ns | ↑ |")
    if metrics.get("total_area_um2") is not None:
        area_mm2 = metrics["total_area_um2"] / 1e6
        md.append(f"| Total Cell Area | {metrics['total_area_um2']:.1f} ({area_mm2:.4f} mm²) | μm² | ↓ |")
    if metrics.get("gate_count") is not None:
        md.append(f"| Equivalent Gate Count | {metrics['gate_count']:,} | gates | -- |")
    if metrics.get("total_power_mw") is not None:
        md.append(f"| Total Power | {metrics['total_power_mw']:.3f} | mW | ↓ |")
    if metrics.get("dynamic_power_mw") is not None:
        md.append(f"| Dynamic Power | {metrics['dynamic_power_mw']:.3f} | mW | ↓ |")
    if metrics.get("leakage_power_uw") is not None:
        md.append(f"| Leakage Power | {metrics['leakage_power_uw']:.3f} | μW | ↓ |")

    md.append("")
    return "\n".join(md)


def parse_wireless_csv(csv_content: str) -> dict:
    """Parse CSV simulation data for SNR, BER, Sum-Rate, etc."""
    lines = [l.strip() for l in csv_content.splitlines() if l.strip()]
    if not lines:
        return {"rows": [], "columns": []}

    reader = csv.DictReader(lines)
    columns = reader.fieldnames or []
    rows = list(reader)

    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
    }


def format_wireless_markdown(data: dict, filename: str = "Wireless Simulation") -> str:
    md = [f"### Wireless Simulation Results ({filename})\n"]
    cols = data.get("columns", [])
    rows = data.get("rows", [])
    if not cols or not rows:
        return ""

    md.append("| " + " | ".join(cols) + " |")
    md.append("| " + " | ".join([":---:"] * len(cols)) + " |")

    # Sample rows if too large (e.g. up to 15 rows)
    display_rows = rows if len(rows) <= 15 else rows[:7] + rows[-7:]
    for r in display_rows:
        md.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")

    md.append("")
    return "\n".join(md)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="input_file", required=True, help="Input report or CSV file")
    parser.add_argument("--type", choices=["eda", "wireless", "auto"], default="auto", help="Log type")
    parser.add_argument("--out", dest="out_file", help="Output experimental_log.md file path")
    parser.add_argument("--append", action="store_true", help="Append to output file instead of overwrite")
    args = parser.parse_args()

    if not os.path.isfile(args.input_file):
        print(f"ERROR: Input file not found: {args.input_file}", file=sys.stderr)
        return 2

    with open(args.input_file, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    # Determine type
    log_type = args.type
    if log_type == "auto":
        if args.input_file.endswith(".csv") or "," in content.splitlines()[0]:
            log_type = "wireless"
        else:
            log_type = "eda"

    base_name = os.path.basename(args.input_file)
    if log_type == "eda":
        metrics = parse_eda_report(content)
        formatted_md = format_eda_markdown(metrics, base_name)
    else:
        parsed = parse_wireless_csv(content)
        formatted_md = format_wireless_markdown(parsed, base_name)

    if args.out_file:
        mode = "a" if args.append else "w"
        os.makedirs(os.path.dirname(os.path.abspath(args.out_file)), exist_ok=True)
        with open(args.out_file, mode, encoding="utf-8") as f:
            f.write(formatted_md)
        print(f"Wrote output to {args.out_file}")
    else:
        print(formatted_md)

    return 0


if __name__ == "__main__":
    sys.exit(main())
