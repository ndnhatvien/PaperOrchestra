"""Compile a clean synthetic paper and reject unresolved references with a real TeX engine."""
from pathlib import Path
import tempfile
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
script = ROOT/"skills/paper-orchestra/scripts/compile_paper.py"
with tempfile.TemporaryDirectory() as d:
    ws = Path(d)
    draft = ws/"draft.tex"
    draft.write_text(r"\documentclass{article}\begin{document}Synthetic smoke test.\end{document}")
    cmd = [sys.executable, str(script), "--draft", str(draft), "--out-dir", str(ws/"final")]
    subprocess.run(cmd, check=True)
    assert (ws/"final/paper.pdf").read_bytes().startswith(b"%PDF-")
    draft.write_text(r"\documentclass{article}\begin{document}Missing \cite{unknown}.\end{document}")
    assert subprocess.run(cmd).returncode != 0
