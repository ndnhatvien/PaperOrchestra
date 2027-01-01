#!/usr/bin/env python3
"""Validate and summarize the strong-model quality benchmark protocol.

This harness deliberately does not call a model. With no ``--results`` it
verifies the frozen input cases and emits a protocol-only report. An external
runner can write the documented JSON schema and pass it with ``--results``;
the harness then checks paired baseline/V2 runs and computes weighted scores,
tokens, latency and tool-failure summaries.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
import sys


REQUIRED_SCORE_AXES = (
    "scientific_fidelity",
    "citation_identity_relevance",
    "domain_methodology_conditions",
    "logical_flow_reproducibility",
    "ieee_latex_clarity",
)
VARIANTS = ("baseline", "v2")


def load_cases(root: Path, path: Path) -> tuple[dict, list[str]]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if not isinstance(manifest.get("cases"), list) or not manifest["cases"]:
        errors.append("cases must be a non-empty list")
    weights = manifest.get("rubric", {})
    if set(weights) != set(REQUIRED_SCORE_AXES) or sum(weights.values()) != 100:
        errors.append("rubric must contain the five axes and sum to 100")
    for case in manifest.get("cases", []):
        if not isinstance(case, dict) or not case.get("id") or not case.get("input_dir"):
            errors.append("every case requires id and input_dir")
            continue
        input_dir = (root / case["input_dir"]).resolve()
        if not input_dir.is_relative_to(root) or not input_dir.is_dir():
            errors.append(f"missing or out-of-scope input_dir: {case['input_dir']}")
        else:
            for required in ("idea.md", "experimental_log.md", "template.tex", "conference_guidelines.md"):
                if not (input_dir / required).is_file():
                    errors.append(f"{case['id']}: missing {required}")
    return manifest, errors


def weighted_score(score: dict, weights: dict) -> float:
    return round(sum(float(score[axis]) * float(weights[axis]) / 100 for axis in REQUIRED_SCORE_AXES), 3)


def summarize(runs: list[dict], variant: str, weights: dict) -> dict:
    selected = [r for r in runs if r["variant"] == variant]
    return {
        "runs": len(selected),
        "mean_score": round(mean([weighted_score(r["score"], weights) for r in selected]), 3) if selected else None,
        "mean_input_tokens": round(mean([r["input_tokens"] for r in selected]), 3) if selected else None,
        "mean_output_tokens": round(mean([r["output_tokens"] for r in selected]), 3) if selected else None,
        "mean_wall_ms": round(mean([r["wall_ms"] for r in selected]), 3) if selected else None,
        "tool_failures": sum(r["tool_failures"] for r in selected),
    }


def validate_results(manifest: dict, data: dict) -> tuple[dict, list[str]]:
    errors: list[str] = []
    runs = data.get("runs") if isinstance(data, dict) else None
    if not isinstance(runs, list) or not runs:
        return {}, ["results.runs must be a non-empty list"]
    case_ids = {c["id"] for c in manifest["cases"]}
    weights = manifest["rubric"]
    seen = set()
    for i, run in enumerate(runs):
        prefix = f"runs[{i}]"
        if not isinstance(run, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for field in ("case_id", "variant", "repeat", "model", "input_tokens", "output_tokens", "wall_ms", "tool_failures", "score"):
            if field not in run:
                errors.append(f"{prefix} missing {field}")
        if run.get("case_id") not in case_ids:
            errors.append(f"{prefix} unknown case_id")
        if run.get("variant") not in VARIANTS:
            errors.append(f"{prefix} variant must be baseline or v2")
        key = (run.get("case_id"), run.get("variant"), run.get("repeat"))
        if key in seen:
            errors.append(f"{prefix} duplicate case/variant/repeat")
        seen.add(key)
        if not isinstance(run.get("repeat"), int) or run.get("repeat", 0) < 1:
            errors.append(f"{prefix} repeat must be a positive integer")
        for field in ("input_tokens", "output_tokens", "wall_ms", "tool_failures"):
            if not isinstance(run.get(field), (int, float)) or run[field] < 0:
                errors.append(f"{prefix} {field} must be a non-negative number")
        score = run.get("score")
        if not isinstance(score, dict) or set(score) != set(REQUIRED_SCORE_AXES):
            errors.append(f"{prefix} score must contain exactly the five rubric axes")
        elif any(not isinstance(score[a], (int, float)) or not 0 <= score[a] <= 100 for a in REQUIRED_SCORE_AXES):
            errors.append(f"{prefix} scores must be numbers in [0, 100]")
    if errors:
        return {}, errors
    expected = {(c["id"], variant, repeat)
                for c in manifest["cases"]
                for variant in VARIANTS
                for repeat in range(1, manifest["protocol"]["minimum_repeats_per_variant"] + 1)}
    missing = sorted(expected - seen)
    if missing:
        errors.append(f"missing paired runs: {missing[:8]}" + (" ..." if len(missing) > 8 else ""))
        return {}, errors
    paired = {}
    for run in runs:
        key = (run["case_id"], run["repeat"])
        paired.setdefault(key, {})[run["variant"]] = run
    deltas = []
    for key, pair in sorted(paired.items()):
        if pair["baseline"]["model"] != pair["v2"]["model"]:
            errors.append(f"model mismatch for paired run {key}")
            continue
        deltas.append({
            "case_id": key[0], "repeat": key[1],
            "score_delta_v2_minus_baseline": round(weighted_score(pair["v2"]["score"], weights) - weighted_score(pair["baseline"]["score"], weights), 3),
            "input_token_delta_v2_minus_baseline": pair["v2"]["input_tokens"] - pair["baseline"]["input_tokens"],
            "output_token_delta_v2_minus_baseline": pair["v2"]["output_tokens"] - pair["baseline"]["output_tokens"],
            "wall_ms_delta_v2_minus_baseline": round(pair["v2"]["wall_ms"] - pair["baseline"]["wall_ms"], 3),
        })
    if errors:
        return {}, errors
    return {
        "status": "scored",
        "model": sorted({r["model"] for r in runs}),
        "summaries": {v: summarize(runs, v, weights) for v in VARIANTS},
        "paired_deltas": deltas,
    }, []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    cases_path = (args.cases or root / "benchmarks" / "quality-cases.json").resolve()
    try:
        manifest, errors = load_cases(root, cases_path)
    except (OSError, ValueError, TypeError) as exc:
        errors = [f"cannot load case manifest: {exc}"]
        manifest = {}
    report = {"schema_version": 1, "status": "invalid", "cases_file": str(cases_path), "errors": errors}
    if not errors:
        if args.results:
            try:
                data = json.loads(args.results.read_text(encoding="utf-8"))
                scored, result_errors = validate_results(manifest, data)
            except (OSError, ValueError, TypeError) as exc:
                scored, result_errors = {}, [f"cannot load results: {exc}"]
            report.update(scored)
            report["errors"] = result_errors
            if not result_errors:
                report["status"] = "scored"
        else:
            report.update({
                "status": "protocol_only",
                "reason": "No independent model-runner results supplied; no quality claim is made.",
                "case_count": len(manifest["cases"]),
                "minimum_repeats_per_variant": manifest["protocol"]["minimum_repeats_per_variant"],
                "variants": VARIANTS,
                "rubric": manifest["rubric"],
            })
    text = json.dumps(report, indent=2) + "\n"
    print(text, end="")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    return 1 if report["status"] == "invalid" or report.get("errors") else 0


if __name__ == "__main__":
    raise SystemExit(main())
