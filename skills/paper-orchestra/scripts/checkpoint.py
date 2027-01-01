#!/usr/bin/env python3
"""Record/verify stage artifacts using exact SHA-256 digests. Never skips a step itself."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import os


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def artifact_hashes(workspace, paths):
    out = {}
    for rel in paths:
        path = workspace / rel
        if Path(rel).is_absolute() or not path.resolve().is_relative_to(workspace) or path.resolve() != path.absolute():
            raise ValueError(f"invalid artifact path: {rel}")
        if not path.is_file():
            raise ValueError(f"missing artifact: {rel}")
        out[str(Path(rel))] = hash_file(path)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["record", "verify"])
    p.add_argument("--workspace", type=Path, required=True)
    p.add_argument("--stage", choices=["inputs","outline","plotting","literature","draft","refinement","final"], required=True)
    p.add_argument("--inputs", nargs="+")
    p.add_argument("--outputs", nargs="+")
    a = p.parse_args()
    root = a.workspace.resolve()
    path = root / "checkpoints" / (a.stage + ".json")
    try:
        if a.action == "record":
            if not a.inputs or not a.outputs:
                raise ValueError("record requires explicit input and output artifacts")
            record = {"stage": a.stage, "inputs": artifact_hashes(root, a.inputs), "outputs": artifact_hashes(root, a.outputs)}
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as f:
                json.dump(record, f, indent=2)
                name = f.name
            os.replace(name, path)
        else:
            record = json.loads(path.read_text(encoding="utf-8"))
            if record["stage"] != a.stage or not record["inputs"] or not record["outputs"]:
                raise ValueError("invalid record")
            for k in ("inputs", "outputs"):
                if artifact_hashes(root, record[k]) != record[k]:
                    raise ValueError(f"stale {k}; rerun {a.stage} and dependents")
        print(f"OK: {a.action} {a.stage}")
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
