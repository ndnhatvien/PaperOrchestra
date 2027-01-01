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
import math
import os
import re
import sys


NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
TIME = {"s": 1e9, "ms": 1e6, "us": 1e3, "ns": 1, "ps": 1e-3, "fs": 1e-6}
POWER = {"w": 1000, "mw": 1, "uw": 1e-3, "nw": 1e-6, "pw": 1e-9}
FREQ = {"hz": 1e-6, "khz": 1e-3, "mhz": 1, "ghz": 1000}
AREA = {"um2": 1, "mm2": 1e6, "nm2": 1e-6}


def parse_eda_report(text: str, time_unit="ns", area_unit="um2") -> dict:
    """Extract only labelled metrics. Missing power units and ambiguous Fmax stay unknown.
    Unqualified time/area values use explicit caller defaults, recorded in output."""
    text = text.replace("µ", "u").replace("μ", "u").replace("²", "2").replace("−", "-")
    def matches(label, units, default=None):
        pattern = rf"(?im)^\s*(?:{label})\s*[:=]?\s*({NUMBER})(?![\w.])(?:[ \t]*({'|'.join(units)})(?![a-zA-Z0-9]))?"
        out = []
        for m in re.finditer(pattern, text):
            unit = (m.group(2) or default or "").lower()
            if unit in units:
                value = float(m.group(1)) * units[unit]
                if math.isfinite(value):
                    out.append(value)
        return out
    def single(label, units, default=None):
        values = matches(label, units, default)
        return values[0] if values and all(v == values[0] for v in values) else None
    period = single(r"clock\s+period|period", TIME, time_unit)
    slack = matches(r"(?:worst\s+(?:setup\s+)?slack|slack\s*\((?:MET|VIOLATED)\))", TIME, time_unit)
    fmax = single(r"(?:reported\s+)?(?:fmax|max(?:imum)?\s+(?:clock\s+)?frequency)", FREQ)
    area = single(r"total\s+cell\s+area", AREA, area_unit)
    if area is None:
        area = single(r"design\s+area|total\s+area", AREA, area_unit)
    dyn = single(r"(?:total\s+)?dynamic\s+power", POWER)
    leak = single(r"(?:cell\s+)?leakage\s+power", POWER)
    total = single(r"total\s+power", POWER)
    def count(label):
        m = re.search(rf"(?im)^\s*(?:{label})\s*[:=]?\s*(\d[\d,]*)(?![\w.])", text)
        return int(m.group(1).replace(",", "")) if m else None
    return {
        "clock_period_ns": period,
        "target_freq_mhz": 1000 / period if period is not None and period > 0 else None,
        "slack_ns": min(slack) if slack else None,
        "max_freq_mhz": fmax,
        "total_area_um2": area,
        "cell_count": count(r"total\s+number\s+of\s+cells|cell\s+count"),
        "gate_count": count(r"(?:equivalent\s+)?gate\s+count"),
        "dynamic_power_mw": dyn,
        "leakage_power_uw": leak * 1000 if leak is not None else None,
        "total_power_mw": total,
        "time_unit_assumption": time_unit,
        "area_unit_assumption": area_unit,
    }


def format_eda_markdown(metrics: dict, filename: str = "EDA Report") -> str:
    md = [f"### EDA Hardware Synthesis & PPA Summary ({filename})\n"]
    md.append("| Metric | Measured / Synthesized Value | Unit | Direction |")
    md.append("|:---|:---|:---|:---:|")

    md.append(f"| Assumed units when unlabelled | {metrics.get('time_unit_assumption', 'unknown')}, {metrics.get('area_unit_assumption', 'unknown')} | — | — |")
    if metrics.get("target_freq_mhz") is not None:
        md.append(f"| Target Clock Frequency (not Fmax) | {metrics['target_freq_mhz']:.2f} | MHz | ↑ |")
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
    if metrics.get("cell_count") is not None:
        md.append(f"| Cell Count (not equivalent gates) | {metrics['cell_count']:,} | cells | — |")
    if metrics.get("gate_count") is not None:
        md.append(f"| Equivalent Gate Count | {metrics['gate_count']:,} | gates | -- |")
    if metrics.get("total_power_mw") is not None:
        md.append(f"| Total Power | {metrics['total_power_mw']:.9g} | mW | ↓ |")
    if metrics.get("dynamic_power_mw") is not None:
        md.append(f"| Dynamic Power | {metrics['dynamic_power_mw']:.9g} | mW | ↓ |")
    if metrics.get("leakage_power_uw") is not None:
        md.append(f"| Leakage Power | {metrics['leakage_power_uw']:.9g} | μW | ↓ |")

    md.append("")
    return "\n".join(md)


def parse_wireless_csv(csv_content: str) -> dict:
    """Parse CSV simulation data for SNR, BER, Sum-Rate, etc."""
    lines = [l.strip() for l in csv_content.splitlines() if l.strip()]
    if not lines:
        return {"rows": [], "columns": []}

    reader = csv.DictReader(lines, delimiter="\t" if "\t" in lines[0] else ",")
    columns = reader.fieldnames or []
    rows = list(reader)
    if not columns or len(set(columns)) != len(columns) or any(None in row or None in row.values() for row in rows):
        raise ValueError("malformed or ragged simulation table")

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

    # Preserve all source rows; downstream context summaries may reference the full artifact.
    display_rows = rows
    for r in display_rows:
        md.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")

    md.append("")
    return "\n".join(md)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="input_file", required=True, help="Input report or CSV file")
    parser.add_argument("--type", choices=["eda", "wireless", "auto"], default="auto", help="Log type")
    parser.add_argument("--out", dest="out_file", help="Output experimental_log.md file path")
    parser.add_argument("--time-unit", choices=sorted(TIME), default="ns")
    parser.add_argument("--area-unit", choices=sorted(AREA), default="um2")
    parser.add_argument("--append", action="store_true", help="Append to output file instead of overwrite")
    args = parser.parse_args()

    if not os.path.isfile(args.input_file):
        print(f"ERROR: Input file not found: {args.input_file}", file=sys.stderr)
        return 2

    with open(args.input_file, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    if not content.strip():
        print("ERROR: empty input", file=sys.stderr)
        return 2
    # Determine type
    log_type = args.type
    if log_type == "auto":
        if args.input_file.lower().endswith((".csv", ".tsv")) or "," in content.splitlines()[0] or "\t" in content.splitlines()[0]:
            log_type = "wireless"
        else:
            log_type = "eda"

    base_name = os.path.basename(args.input_file)
    if log_type == "eda":
        metrics = parse_eda_report(content, args.time_unit, args.area_unit)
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
