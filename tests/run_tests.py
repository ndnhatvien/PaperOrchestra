"""Discover each standalone unittest suite without requiring pytest."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
paths = sorted(ROOT.glob("skills/*/scripts/test_*.py")) + sorted(ROOT.glob("tests/test_*.py"))
failed = []
for path in paths:
    print(f"=== {path.relative_to(ROOT)}", flush=True)
    rc = subprocess.run([sys.executable, str(path)], cwd=ROOT, env={**os.environ, "MPLBACKEND":"Agg", "PYTHONDONTWRITEBYTECODE":"1"}).returncode
    if rc:
        failed.append(str(path.relative_to(ROOT)))
print(f"Suites: {len(paths)-len(failed)}/{len(paths)} passed; failures: {failed}")
sys.exit(bool(failed))
