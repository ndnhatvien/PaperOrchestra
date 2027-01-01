#!/usr/bin/env python3
"""Measure local benchmark latency and optionally collect model-runner usage.

The default mode never pretends that byte/word counts are LLM token counts. It
reports them as context-footprint proxies and records token measurement as
``not_configured``. A real runner can be supplied as an argv vector after
``--runner``. The runner must print one JSON object containing at least
``input_tokens`` and ``output_tokens``; it receives the root and output paths
through environment variables.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def _inventory(root: Path) -> dict:
    files = sorted((root / "skills").glob("*/SKILL.md"))
    return {
        "file_count": len(files),
        "bytes": sum(p.stat().st_size for p in files),
        "whitespace_words": sum(len(p.read_text(encoding="utf-8", errors="replace").split()) for p in files),
        "files": [str(p.relative_to(root)) for p in files],
    }


def _last_json(stdout: str) -> dict | None:
    for line in reversed(stdout.splitlines()):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


def _run_integrity(root: Path) -> dict:
    output = root / "benchmarks" / ".runtime-integrity.json"
    command = [sys.executable, str(Path(__file__).with_name("integrity_benchmark.py")),
               "--root", str(root), "--out", str(output)]
    started = time.perf_counter()
    proc = subprocess.run(command, cwd=root, capture_output=True, text=True,
                          env={**os.environ, "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1"})
    elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
    try:
        result = json.loads(output.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        result = {}
    try:
        output.unlink()
    except OSError:
        pass
    return {
        "returncode": proc.returncode,
        "elapsed_ms": elapsed_ms,
        "passed": result.get("passed"),
        "total": result.get("total"),
    }


def _run_model_runner(root: Path, command: list[str] | None) -> dict:
    if not command:
        return {
            "status": "not_configured",
            "reason": "No model-runner command was supplied; tokens and generation latency remain unmeasured.",
            "input_tokens": None,
            "output_tokens": None,
            "total_tokens": None,
            "wall_ms": None,
            "tool_failures": None,
        }
    output_dir = root / "benchmarks" / ".runtime-runner"
    output_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    proc = subprocess.run(command, cwd=root, capture_output=True, text=True,
                          env={**os.environ, "PAPERORCHESTRA_ROOT": str(root),
                               "PAPERORCHESTRA_OUTPUT_DIR": str(output_dir),
                               "PYTHONDONTWRITEBYTECODE": "1"})
    wall_ms = round((time.perf_counter() - started) * 1000, 3)
    usage = _last_json(proc.stdout)
    if proc.returncode != 0:
        status = "failed"
        reason = (proc.stderr or proc.stdout or "runner returned non-zero")[-1000:]
    elif not usage or not all(isinstance(usage.get(k), (int, float)) for k in ("input_tokens", "output_tokens")):
        status = "invalid_output"
        reason = "Runner must print JSON with numeric input_tokens and output_tokens."
    else:
        status = "measured"
        reason = None
    result = {
        "status": status,
        "reason": reason,
        "input_tokens": usage.get("input_tokens") if usage else None,
        "output_tokens": usage.get("output_tokens") if usage else None,
        "total_tokens": usage.get("total_tokens") if usage else None,
        "wall_ms": wall_ms,
        "tool_failures": usage.get("tool_failures") if usage else None,
    }
    # Keep only a small protocol artifact; model output itself stays with the
    # runner and is not copied into the benchmark report.
    for path in output_dir.iterdir():
        if path.is_file():
            try:
                path.unlink()
            except OSError:
                pass
    try:
        output_dir.rmdir()
    except OSError:
        pass
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--runner", nargs=argparse.REMAINDER,
                        help="optional external model-runner argv; its last JSON line reports token usage")
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "skills").is_dir():
        parser.error(f"root has no skills directory: {root}")
    report = {
        "schema_version": 1,
        "root": str(root),
        "context_footprint_proxy": _inventory(root),
        "deterministic_integrity": _run_integrity(root),
        "model_runner": _run_model_runner(root, args.runner),
    }
    text = json.dumps(report, indent=2) + "\n"
    print(text, end="")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    return 1 if report["model_runner"]["status"] in {"failed", "invalid_output"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
