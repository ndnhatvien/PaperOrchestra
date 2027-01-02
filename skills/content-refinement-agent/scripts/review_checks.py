#!/usr/bin/env python3
"""Reproducible bounded numeric checks on explicit JSON fixtures; no eval or code execution."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "paper-orchestra/scripts"))
from integrity_io import load_json


def number(x):
    if type(x) not in (int, str) or len(str(x)) > 64 or not re.fullmatch(r"-?\d+(?:\.\d+|/[1-9]\d*)?", str(x)):
        raise ValueError("number must be bounded exact integer/decimal/fraction string")
    return Fraction(x)


def evaluate(spec):
    op = spec["op"]
    if op in ("ratio", "difference", "relative_change", "product"):
        a, b = number(spec["a"]), number(spec["b"])
        value = {"ratio": lambda: a/b, "difference": lambda: a-b,
                 "relative_change": lambda: (a-b)/b, "product": lambda: a*b}[op]()
    elif op == "paired_mean_difference":
        a, b = spec["a"], spec["b"]
        if not isinstance(a, list) or not isinstance(b, list) or not 1 <= len(a) == len(b) <= 10000:
            raise ValueError("paired bounded observations required")
        value = sum((number(x)-number(y) for x,y in zip(a,b)), Fraction(0))/len(a)
    else:
        raise ValueError("unsupported operation")
    expected, tol = number(spec["expected"]), number(spec.get("tolerance", 0))
    if tol < 0:
        raise ValueError("negative tolerance")
    return {"op": op, "actual": str(value), "expected": str(expected),
            "tolerance": str(tol), "matches": abs(value-expected)<=tol,
            "scope": "arithmetic only; does not verify inputs, units, proof or experiment validity"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec", type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(evaluate(load_json(a.spec)), indent=2))
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError) as e:
        print(f"BLOCK: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
