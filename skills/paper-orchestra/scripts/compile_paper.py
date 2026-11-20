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


def parse_tex_log(log_text: str) -> dict:
    """Analyze LaTeX log for errors, warnings, and missing references."""
    errors = []
    undefined_citations = []
    undefined_refs = []

    for line in log_text.splitlines():
        if line.startswith("!"):
            errors.append(line[1:].strip())
        elif "Citation" in line and "undefined" in line:
            m = re.search(r"Citation `?([^']+)'? on page \d+ undefined", line)
            if m:
                undefined_citations.append(m.group(1))
            else:
                undefined_citations.append(line.strip())
        elif "Reference" in line and "undefined" in line:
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
            if os.path.isfile(src_f) and not os.path.exists(dst_f):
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
    cmd = ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"]
    try:
        res = subprocess.run(cmd, cwd=out_dir, capture_output=True, text=True, timeout=120)
        return res.returncode, res.stdout + "\n" + res.stderr
    except Exception as e:
        return 1, f"latexmk execution failed: {e}"


def compile_with_pdflatex(out_dir: str, has_bib: bool) -> tuple[int, str]:
    """Run pdflatex + bibtex multi-pass sequence."""
    log_output = []

    def run_cmd(args):
        r = subprocess.run(args, cwd=out_dir, capture_output=True, text=True, timeout=60)
        log_output.append(r.stdout + "\n" + r.stderr)
        return r.returncode

    # Pass 1: pdflatex
    rc = run_cmd(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"])
    if rc != 0:
        return rc, "\n".join(log_output)

    # Pass 2: bibtex
    if has_bib and shutil.which("bibtex"):
        run_cmd(["bibtex", "paper"])

    # Pass 3 & 4: pdflatex for cross-references
    run_cmd(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"])
    rc = run_cmd(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"])

    return rc, "\n".join(log_output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", help="Path to PaperOrchestra workspace")
    parser.add_argument("--draft", help="Path to LaTeX draft (defaults to workspace/final/paper.tex)")
    parser.add_argument("--bib", help="Path to BibTeX file (defaults to workspace/refs.bib)")
    parser.add_argument("--figures", help="Path to figures directory")
    parser.add_argument("--out-dir", help="Output directory for compilation (defaults to workspace/final/)")
    parser.add_argument("--engine", choices=["auto", "latexmk", "pdflatex"], default="auto")
    parser.add_argument("--strict", action="store_true", help="Fail if any undefined citations remain")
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

    print(f"Staging compilation resources in: {out_dir}")
    stage_resources(draft_tex, bib_file, figures_dir, templates_dir, out_dir)

    has_bib = bool(bib_file and os.path.isfile(bib_file))
    engine = args.engine
    if engine == "auto":
        engine = "latexmk" if shutil.which("latexmk") else "pdflatex"

    print(f"Compiling with engine: {engine} ...")
    if engine == "latexmk":
        rc, full_log = compile_with_latexmk(out_dir)
    else:
        rc, full_log = compile_with_pdflatex(out_dir, has_bib)

    # Inspect log file directly if present
    log_path = os.path.join(out_dir, "paper.log")
    if os.path.isfile(log_path):
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            log_content = f.read()
    else:
        log_content = full_log

    analysis = parse_tex_log(log_content)

    pdf_path = os.path.join(out_dir, "paper.pdf")
    pdf_generated = os.path.isfile(pdf_path) and os.path.getsize(pdf_path) > 0

    if rc != 0 or not pdf_generated:
        print(f"\n[FAIL] Compilation failed with exit code {rc}", file=sys.stderr)
        if analysis["fatal_errors"]:
            print("Fatal TeX Errors:", file=sys.stderr)
            for err in analysis["fatal_errors"][:5]:
                print(f"  ! {err}", file=sys.stderr)
        return 1

    print(f"\n[PASS] PDF generated successfully: {pdf_path} ({os.path.getsize(pdf_path):,} bytes)")

    if analysis["undefined_citations"]:
        print(f"WARN: {len(analysis['undefined_citations'])} undefined citation(s): {analysis['undefined_citations'][:5]}")
    if analysis["undefined_refs"]:
        print(f"WARN: {len(analysis['undefined_refs'])} undefined cross-reference(s): {analysis['undefined_refs'][:5]}")

    if args.strict and (analysis["undefined_citations"] or analysis["undefined_refs"]):
        print("[FAIL] Strict mode: failing due to undefined citations or references", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
