#!/usr/bin/env python3
"""Resolve selected installed scientific-skills, never install, import or execute them."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROUTES = {
    "general": ["q1-paper-reviewer"],
    "claim_source": ["q1-paper-reviewer"],
    "style": ["q1-paper-reviewer", "senior-ieee-reviewer"],
    "gap": ["q1-paper-reviewer"],
    "ieee": ["q1-paper-reviewer", "senior-ieee-reviewer"],
    "wireless": ["senior-ieee-reviewer"],
    "ic": ["senior-ieee-reviewer", "senior-ic-design-reviewer", "ic-experiment-auditor"],
    "rebuttal": ["q1-rebuttal"],
    "drawing": ["scientific-schematics", "scientific-visualization", "drawio-skill",
                "tikzjax-diagramming", "circuitikz-diagramming"],
}
DRAWINGS = set(ROUTES["drawing"])


def route(root, purpose, approved, drawing=None, selected=None):
    if approved is not True:
        return {"status": "not_authorized", "available": [], "missing": []}
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("installed skill root must be a directory")
    if purpose == "drawing":
        if drawing not in DRAWINGS:
            raise ValueError("choose one applicable drawing skill")
        names = [drawing]
    else:
        names = ROUTES[purpose]
    if selected is not None:
        if selected not in names:raise ValueError("selected specialist not eligible for task")
        names = [selected]
    available, missing = [], []
    for name in names:
        path = root / name / "SKILL.md"
        if path.resolve() != path or not path.resolve().is_relative_to(root):
            raise ValueError("symlink or escaped skill path")
        if not path.is_file():
            missing.append(name)
            continue
        available.append({"name": name, "path": str(path),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return {"status": "available" if not missing else "partial_or_missing",
            "available": available, "missing": missing,
            "contract": "Host reads selected skill only; no auto execution or upload. Map output to review findings."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--purpose", required=True, choices=ROUTES)
    p.add_argument("--drawing", choices=sorted(DRAWINGS))
    p.add_argument("--selected", help="Load one eligible specialist only")
    p.add_argument("--approved", action="store_true")
    a=p.parse_args()
    try:
        print(json.dumps(route(a.root,a.purpose,a.approved,a.drawing,a.selected),indent=2))
    except (OSError, ValueError, KeyError) as e:
        print(f"BLOCK: {e}",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
