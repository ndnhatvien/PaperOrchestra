#!/usr/bin/env python3
"""Dependency-aware stage receipts for resumable local paper writing.

Records hashes only; does not execute agents, rerun stages, or approve content.
"""
import argparse
import json
from pathlib import Path
import sys

from integrity_io import atomic_json, digest, load_json, scoped

DEPENDENCIES = {
    "inputs": (), "outline": ("inputs",), "plotting": ("outline",),
    "literature": ("outline",), "draft": ("plotting", "literature"),
    "refinement": ("draft",), "final": ("refinement",),
}
REQUIRED_INPUTS = {
    "inputs": {"inputs/idea.md", "inputs/experimental_log.md",
               "inputs/template.tex", "inputs/conference_guidelines.md"},
}
REQUIRED_OUTPUTS = {
    "inputs": {"tex_profile.json"},
    "outline": {"outline.json"},
    "plotting": {"figures/captions.json"},
    "literature": {"citation_pool.json", "refs.bib", "drafts/intro_relwork.tex"},
    "draft": {"drafts/paper.tex"},
    "refinement": {"final/paper.tex", "refinement/deep-review.json", "refinement/scientific-audit.json", "refinement/evidence-review.json"},
    "final": {"final/paper.pdf", "final/refs.bib", "final/compilation_status.json"},
}
MEDIA = {".png", ".pdf", ".jpeg", ".jpg", ".eps"}
VERSION = 1


def receipt_path(root, stage, exists=True):
    return scoped(root, f"run-state/{stage}.json", exists=exists)


def hashes(root, names):
    if not isinstance(names, (list, dict)) or len(names) != len(set(names)):
        raise ValueError("duplicate or malformed artifact list")
    result = {}
    for name in names:
        if name.startswith("run-state/"):
            raise ValueError("receipts cannot be declared as normal artifacts")
        result[name] = digest(scoped(root, name))
    return result


def plots(root):
    folder = root / "figures"
    if not folder.exists():
        return set()
    if folder.resolve() != folder:
        raise ValueError("symlink figures directory")
    return {p.relative_to(root).as_posix() for p in folder.iterdir()
            if p.suffix.lower() in MEDIA}


def shape(root, stage, record):
    if (record.get("version") != VERSION or record.get("stage") != stage
            or not isinstance(record.get("inputs"), dict)
            or not isinstance(record.get("outputs"), dict)
            or not isinstance(record.get("parents"), dict)):
        raise ValueError("invalid stage receipt")
    ins, outs = record["inputs"], record["outputs"]
    if not REQUIRED_INPUTS.get(stage, set()) <= set(ins):
        raise ValueError("missing required stage inputs")
    if set(ins) & set(outs):
        raise ValueError("input/output overlap; preserve immutable stage artifacts")
    if record.get("skipped") is True:
        if (stage != "plotting" or outs or plots(root) or not
                isinstance(record.get("reason"), str) or not record["reason"].strip()):
            raise ValueError("only plotting without media may be explicitly skipped")
    elif (record.get("skipped") is not False
          or not REQUIRED_OUTPUTS[stage] <= set(outs)
          or (stage == "plotting" and not plots(root) <= set(outs))):
        raise ValueError("missing required stage outputs (include all figure files)")
    if stage == "draft" and (root / "outline_reconciled.json").exists():
        if "outline_reconciled.json" not in ins:
            raise ValueError("reconciled outline present but not declared")


def verify(root, stage, cache=None):
    root = Path(root).resolve()
    cache = {} if cache is None else cache
    if stage in cache:
        return cache[stage]
    path = receipt_path(root, stage)
    record = load_json(path)
    shape(root, stage, record)
    expected = {parent: verify(root, parent, cache) for parent in DEPENDENCIES[stage]}
    if record["parents"] != expected:
        raise ValueError(f"{stage}: dependency receipt changed; rerun stage")
    for kind in ("inputs", "outputs"):
        if hashes(root, record[kind]) != record[kind]:
            raise ValueError(f"{stage}: stale {kind}; rerun stage and dependents")
    cache[stage] = digest(path)
    return cache[stage]


def record(root, stage, inputs, outputs, reason=None):
    root = Path(root).resolve()
    parents = {parent: verify(root, parent) for parent in DEPENDENCIES[stage]}
    row = {"version": VERSION, "stage": stage, "parents": parents,
           "inputs": hashes(root, inputs), "outputs": hashes(root, outputs),
           "skipped": reason is not None}
    if reason is not None:
        row["reason"] = reason
    shape(root, stage, row)
    atomic_json(receipt_path(root, stage, exists=False), row)


def status(root):
    root = Path(root).resolve()
    result = {}
    for stage, parents in DEPENDENCIES.items():
        if any(result[p]["status"] not in ("CURRENT", "SKIPPED") for p in parents):
            result[stage] = {"status": "BLOCKED", "reason": "dependency not current"}
        else:
            try:
                verify(root, stage)
                row = load_json(receipt_path(root, stage))
                result[stage] = {"status": "SKIPPED" if row["skipped"] else "CURRENT"}
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                result[stage] = {"status": "STALE" if (root / "run-state" / (stage+".json")).exists()
                                 else "READY", "reason": str(exc)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("record", "verify", "status"))
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--stage", choices=DEPENDENCIES)
    parser.add_argument("--inputs", nargs="*", default=[])
    parser.add_argument("--outputs", nargs="*", default=[])
    parser.add_argument("--skip-plotting", metavar="REASON")
    args = parser.parse_args()
    try:
        if args.action == "status":
            print(json.dumps(status(args.workspace), indent=2))
        else:
            if not args.stage:
                raise ValueError("record/verify requires --stage")
            if args.action == "record":
                record(args.workspace, args.stage, args.inputs, args.outputs,
                       args.skip_plotting)
            else:
                verify(args.workspace, args.stage)
            print(f"OK: {args.action} {args.stage} (freshness only)")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
