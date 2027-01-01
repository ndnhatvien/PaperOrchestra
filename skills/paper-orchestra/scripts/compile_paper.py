#!/usr/bin/env python3
"""
compile_paper.py — End-to-end compilation pipeline for PaperOrchestra LaTeX manuscripts.

Handles resource staging (moving paper.tex, refs.bib, figures, and class/bst files into
workspace/final/), multi-pass compilation (pdflatex -> bibtex -> pdflatex -> pdflatex
or latexmk), and comprehensive log parsing for unresolved citations or fatal TeX errors.

Exit codes:
  0 — Compilation successful, PDF generated
  1 — LaTeX/BibTeX compilation error or fatal unresolved citations under --strict
  2 — Missing input files

Usage:
  python compile_paper.py --workspace workspace/
  python compile_paper.py --draft workspace/final/paper.tex --bib workspace/refs.bib --out-dir workspace/final/
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import hashlib
import json
from pathlib import Path


def parse_tex_log(log_text: str) -> dict:
    """Analyze LaTeX log for errors, warnings, and missing references."""
    errors = []
    undefined_citations = []
    undefined_refs = []

    for line in log_text.splitlines():
        if line.startswith("!"):
            errors.append(line[1:].strip())
        elif ("Citation" in line or "citations" in line) and "undefined" in line:
            m = re.search(r"Citation `?([^']+)'? on page \d+ undefined", line)
            if m:
                undefined_citations.append(m.group(1))
            else:
                undefined_citations.append(line.strip())
        elif ("Reference" in line or "references" in line) and "undefined" in line:
            m = re.search(r"Reference `?([^']+)'? on page \d+ undefined", line)
            if m:
                undefined_refs.append(m.group(1))
            else:
                undefined_refs.append(line.strip())

    return {
        "fatal_errors": errors,
        "undefined_citations": sorted(list(set(undefined_citations))),
        "undefined_refs": sorted(list(set(undefined_refs))),
    }


def stage_resources(draft_tex: str, bib_file: str | None, figures_dir: str | None,
                    templates_dir: str | None, out_dir: str) -> None:
    """Stage all required compilation resources into out_dir."""
    os.makedirs(out_dir, exist_ok=True)

    # 1. Copy draft.tex to out_dir/paper.tex if not already there
    target_tex = os.path.join(out_dir, "paper.tex")
    if os.path.abspath(draft_tex) != os.path.abspath(target_tex):
        shutil.copyfile(draft_tex, target_tex)

    # Legacy drafts reference ../figures; compile entirely inside isolated staging.
    tex = Path(target_tex)
    if os.path.abspath(draft_tex) != os.path.abspath(target_tex):
        text = tex.read_text(encoding="utf-8")
        tex.write_text(text.replace("../figures/", "figures/"), encoding="utf-8")

    # 2. Copy bib file if present
    if bib_file and os.path.isfile(bib_file):
        target_bib = os.path.join(out_dir, "refs.bib")
        if os.path.abspath(bib_file) != os.path.abspath(target_bib):
            shutil.copyfile(bib_file, target_bib)

    # 3. Copy or link figures
    if figures_dir and os.path.isdir(figures_dir):
        target_figs = os.path.join(out_dir, "figures")
        os.makedirs(target_figs, exist_ok=True)
        for fname in os.listdir(figures_dir):
            src_f = os.path.join(figures_dir, fname)
            dst_f = os.path.join(target_figs, fname)
            if os.path.isfile(src_f) and not os.path.islink(src_f) and Path(src_f).suffix.lower() in (".png", ".pdf", ".jpg", ".jpeg", ".eps") and os.path.abspath(src_f) != os.path.abspath(dst_f):
                shutil.copyfile(src_f, dst_f)

    # 4. Copy any .cls or .bst style files from templates_dir if provided
    if templates_dir and os.path.isdir(templates_dir):
        for root, _, files in os.walk(templates_dir):
            for f in files:
                if f.endswith(".cls") or f.endswith(".bst") or f.endswith(".sty"):
                    src = os.path.join(root, f)
                    dst = os.path.join(out_dir, f)
                    if not os.path.exists(dst):
                        shutil.copyfile(src, dst)


def compile_with_latexmk(out_dir: str) -> tuple[int, str]:
    """Run latexmk in out_dir."""
    cmd = ["latexmk", "-norc", "-pdf", "-pdflatex=pdflatex -no-shell-escape %O %S", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"]
    try:
        res = subprocess.run(cmd, cwd=out_dir, capture_output=True, text=True, timeout=120, env=tex_env(out_dir))
        return res.returncode, res.stdout + "\n" + res.stderr
    except Exception as e:
        return 1, f"latexmk execution failed: {e}"


def tex_env(out_dir):
    # Defense in depth, not an OS sandbox. Do not inherit API keys.
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "WINDIR")}
    env.update({"HOME": str(Path(out_dir).resolve()), "openin_any": "p", "openout_any": "p"})
    return env


def compile_with_pdflatex(out_dir: str, has_bib: bool) -> tuple[int, str]:
    """Run pdflatex + bibtex multi-pass sequence."""
    log_output = []

    def run_cmd(args):
        try:
            r = subprocess.run(args, cwd=out_dir, capture_output=True, text=True, timeout=60, env=tex_env(out_dir))
            log_output.append(r.stdout + "\n" + r.stderr)
            return r.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            log_output.append(str(exc))
            return 1

    # Pass 1: pdflatex
    rc = run_cmd(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"])
    if rc != 0:
        return rc, "\n".join(log_output)

    # Pass 2: bibtex
    if has_bib and shutil.which("bibtex"):
        rc = run_cmd(["bibtex", "paper"])
        if rc:
            return rc, "\n".join(log_output)
    elif has_bib:
        return 1, "bibtex is unavailable"

    # Pass 3 & 4: pdflatex for cross-references
    rc = run_cmd(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"])
    if rc:
        return rc, "\n".join(log_output)
    rc = run_cmd(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"])

    return rc, "\n".join(log_output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", help="Path to PaperOrchestra workspace")
    parser.add_argument("--draft", help="Path to LaTeX draft (defaults to workspace/final/paper.tex)")
    parser.add_argument("--bib", help="Path to BibTeX file (defaults to workspace/refs.bib)")
    parser.add_argument("--figures", help="Path to figures directory")
    parser.add_argument("--out-dir", help="Output directory for compilation (defaults to workspace/final/)")
    parser.add_argument("--engine", choices=["auto", "latexmk", "pdflatex"], default="auto")
    parser.add_argument("--strict", action="store_true", help="Strict mode is the default")
    parser.add_argument("--allow-unresolved", action="store_true", help="Draft only: allow unresolved citations/references")
    args = parser.parse_args()

    # Determine paths
    ws = args.workspace
    draft_tex = args.draft or (os.path.join(ws, "final", "paper.tex") if ws else None)
    if not draft_tex or not os.path.isfile(draft_tex):
        alt = os.path.join(ws, "drafts", "paper.tex") if ws else None
        if alt and os.path.isfile(alt):
            draft_tex = alt
        else:
            print(f"ERROR: LaTeX draft not found: {draft_tex}", file=sys.stderr)
            return 2

    out_dir = args.out_dir or (os.path.join(ws, "final") if ws else os.path.dirname(os.path.abspath(draft_tex)))
    bib_file = args.bib or (os.path.join(ws, "refs.bib") if ws else None)
    figures_dir = args.figures or (os.path.join(ws, "figures") if ws else None)

    # Search for local templates/ directory in repo
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    templates_dir = os.path.join(repo_root, "templates")

    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    status_path = Path(out_dir) / "compilation_status.json"
    def status(state, **extra):
        status_path.write_text(json.dumps({"status": state, **extra}, indent=2), encoding="utf-8")
    status("running")
    engine = args.engine
    if engine == "auto":
        engine = "latexmk" if shutil.which("latexmk") else "pdflatex"
    # Isolated staging prevents old .aux, .bbl, log, PDF or figure reuse.
    with tempfile.TemporaryDirectory(prefix=".compile-", dir=os.path.dirname(out_dir)) as temp:
        try:
            stage_resources(draft_tex, bib_file, figures_dir, templates_dir, temp)
            has_bib = bool(bib_file and os.path.isfile(bib_file))
            rc, full_log = (compile_with_latexmk(temp) if engine == "latexmk" else compile_with_pdflatex(temp, has_bib))
            log = Path(temp) / "paper.log"
            log_content = log.read_text(encoding="utf-8", errors="replace") if log.exists() else full_log
            analysis = parse_tex_log(log_content)
            pdf = Path(temp) / "paper.pdf"
            valid_pdf = pdf.is_file() and pdf.stat().st_size > 5 and pdf.open("rb").read(5) == b"%PDF-"
            unresolved = bool(analysis["undefined_citations"] or analysis["undefined_refs"])
            strict = args.strict or not args.allow_unresolved
            if rc or not valid_pdf or analysis["fatal_errors"] or (strict and unresolved):
                (Path(out_dir) / "compilation_error.log").write_text(full_log + "\n" + log_content, encoding="utf-8")
                status("failed", engine=engine, exit_code=rc, **analysis)
                print(f"FAIL: compilation/verification failed: {analysis}", file=sys.stderr)
                return 1
            # Only publish newly compiled files after verification. Existing successful
            # outputs remain untouched on failure, with status=failed to invalidate them.
            published_figures = []
            published_styles = []
            for path in Path(temp).iterdir():
                if path.is_file() and path.suffix in (".tex", ".bib", ".cls", ".bst", ".sty", ".pdf", ".log"):
                    dst = Path(out_dir) / path.name
                    os.replace(path, dst)
                    if dst.suffix in (".cls", ".bst", ".sty"):
                        published_styles.append(dst)
                elif path.is_dir() and path.name == "figures":
                    target = Path(out_dir) / "figures"
                    target.mkdir(exist_ok=True)
                    for figure in path.iterdir():
                        if figure.is_file():
                            os.replace(figure, target / figure.name)
                            published_figures.append(target / figure.name)
            hashes = {}
            for artifact in [Path(out_dir)/"paper.tex", Path(out_dir)/"paper.pdf", Path(out_dir)/"refs.bib"]:
                if artifact.is_file():
                    hashes[artifact.name] = hashlib.sha256(artifact.read_bytes()).hexdigest()
            # Bind all published TeX styles, including custom class and bibliography styles.
            for artifact in published_styles:
                hashes[artifact.name] = hashlib.sha256(artifact.read_bytes()).hexdigest()
            hashes.update({str(f.relative_to(out_dir)): hashlib.sha256(f.read_bytes()).hexdigest() for f in published_figures})
            status("draft" if unresolved or not strict else "compiled", engine=engine, hashes=hashes, **analysis)
            print(f"PASS: newly compiled PDF at {out_dir}/paper.pdf")
            return 0
        except (OSError, ValueError) as exc:
            status("failed", error=str(exc))
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1


if __name__ == "__main__":
    sys.exit(main())
