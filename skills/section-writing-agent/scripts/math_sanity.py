#!/usr/bin/env python3
"""
math_sanity.py — Check mathematical formulas, environments, and notation
against IEEE Transactions and academic engineering standards.

Engineering papers in Wireless Communications, 6G, and IC Design rely heavily
on mathematical derivations and formal optimization statements. Common LLM
failure modes include:
  - Unmatched math delimiters (broken $...$ or \\begin{equation})
  - Undefined equation labels referenced via \\ref{} or \\eqref{}
  - Unnumbered or unreferenced equations in derivations
  - Non-standard Big-O complexity notation (e.g., O(N) instead of \\mathcal{O}(N))
  - Malformed math accents or brackets

Exit codes:
  0 — No ERRORs (and no WARNs if --strict)
  1 — At least one ERROR (or WARN under --strict)
  2 — Input file missing or unreadable

Usage:
  python math_sanity.py workspace/drafts/paper.tex [--json report.json] [--strict]
"""
import argparse
import json
import os
import re
import sys

MATH_ENVS = ("equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*")


def strip_comments(tex: str) -> str:
    """Remove LaTeX comments while preserving escaped percent signs (\\%)."""
    lines = []
    for line in tex.splitlines():
        # Match % preceded by an even number of backslashes (not escaped)
        m = re.search(r"(?<!\\)(?:\\\\)*%", line)
        if m:
            lines.append(line[:m.start()])
        else:
            lines.append(line)
    return "\n".join(lines)


def check_delimiter_balance(tex_clean: str) -> list[dict]:
    findings = []

    # Check display math environments
    for env in ("equation", "align", "gather", "multline"):
        opens = len(re.findall(r"\\begin\{" + env + r"\*?\}", tex_clean))
        closes = len(re.findall(r"\\end\{" + env + r"\*?\}", tex_clean))
        if opens != closes:
            findings.append({
                "severity": "ERROR",
                "code": "unbalanced-env",
                "message": f"Mismatched \\begin{{{env}}} ({opens}) and \\end{{{env}}} ({closes})"
            })

    # Check bracket display math \[ ... \]
    open_brackets = len(re.findall(r"\\\[", tex_clean))
    close_brackets = len(re.findall(r"\\\]", tex_clean))
    if open_brackets != close_brackets:
        findings.append({
            "severity": "ERROR",
            "code": "unbalanced-display-brackets",
            "message": f"Mismatched \\[ ({open_brackets}) and \\] ({close_brackets})"
        })

    # Check inline dollar signs (excluding escaped \$)
    # Count unescaped dollar signs
    dollars = len(re.findall(r"(?<!\\)\$", tex_clean))
    # Exclude $$ which might be used as display math
    double_dollars = len(re.findall(r"(?<!\\)\$\$", tex_clean))
    single_dollars = dollars - 2 * double_dollars
    if single_dollars % 2 != 0:
        findings.append({
            "severity": "ERROR",
            "code": "unbalanced-inline-dollar",
            "message": f"Odd number of inline dollar signs (${single_dollars}$) indicates unclosed math mode"
        })

    return findings


def check_equation_cross_references(tex_clean: str) -> list[dict]:
    findings = []

    # Find all defined equation labels
    # Matching \label{eq:...} or labels inside equation environments
    eq_labels = set(re.findall(r"\\label\{([^}]+)\}", tex_clean))

    # Find all references: \eqref{...} and \ref{...}
    eqrefs = re.findall(r"\\eqref\{([^}]+)\}", tex_clean)
    all_refs = re.findall(r"\\ref\{([^}]+)\}", tex_clean)

    # Any reference starting with eq: or eq_ should be defined
    for ref in set(eqrefs):
        if ref not in eq_labels:
            findings.append({
                "severity": "ERROR",
                "code": "missing-equation-label",
                "message": f"Equation reference \\eqref{{{ref}}} has no matching \\label{{{ref}}}"
            })

    for ref in set(all_refs):
        if (ref.startswith("eq:") or ref.startswith("eq_")) and ref not in eq_labels:
            findings.append({
                "severity": "ERROR",
                "code": "missing-equation-label",
                "message": f"Equation reference \\ref{{{ref}}} has no matching \\label{{{ref}}}"
            })

    # WARN if equation labels are defined but never referenced
    for lbl in eq_labels:
        if lbl.startswith("eq:") or lbl.startswith("eq_"):
            if lbl not in eqrefs and lbl not in all_refs:
                findings.append({
                    "severity": "WARN",
                    "code": "unreferenced-equation",
                    "message": f"Equation label \\label{{{lbl}}} is defined but never referenced via \\eqref or \\ref"
                })

    return findings


def check_notation_conventions(tex_clean: str) -> list[dict]:
    findings = []

    # Check for raw O(N) or O(M^3) complexity notation instead of \mathcal{O}(...)
    raw_big_o = re.findall(r"(?<!\\mathcal\{)\bO\([A-Za-z0-9_^\+\*\s]+\)", tex_clean)
    if raw_big_o:
        findings.append({
            "severity": "WARN",
            "code": "raw-big-o-notation",
            "message": f"Found raw Big-O notation {raw_big_o[:3]}; use \\mathcal{{O}}(...) for IEEE standard"
        })

    # Check for \mathbf used on Greek letters which produces nothing in standard LaTeX without bm/boldsymbol
    bad_greek_bold = re.findall(r"\\mathbf\{(\\(?:alpha|beta|gamma|theta|Theta|omega|Omega|sigma|Sigma|mu|nu|lambda|Lambda|phi|Phi|psi|Psi|pi|Pi))\}", tex_clean)
    if bad_greek_bold:
        findings.append({
            "severity": "WARN",
            "code": "mathbf-greek",
            "message": f"\\mathbf on Greek letters ({', '.join(set(bad_greek_bold))}) produces blank output; use \\bm{{{bad_greek_bold[0]}}} instead"
        })

    return findings


def lint_math(tex: str) -> list[dict]:
    tex_clean = strip_comments(tex)
    findings = []
    findings.extend(check_delimiter_balance(tex_clean))
    findings.extend(check_equation_cross_references(tex_clean))
    findings.extend(check_notation_conventions(tex_clean))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex_file", help="Path to LaTeX source file")
    parser.add_argument("--json", dest="json_out", help="Write JSON report to path")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on WARN as well as ERROR")
    args = parser.parse_args()

    if not os.path.isfile(args.tex_file):
        print(f"ERROR: File not found: {args.tex_file}", file=sys.stderr)
        return 2

    try:
        with open(args.tex_file, "r", encoding="utf-8", errors="replace") as f:
            tex = f.read()
    except Exception as e:
        print(f"ERROR reading file: {e}", file=sys.stderr)
        return 2

    findings = lint_math(tex)

    errors = [f for f in findings if f["severity"] == "ERROR"]
    warns = [f for f in findings if f["severity"] == "WARN"]

    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump({
                "file": args.tex_file,
                "error_count": len(errors),
                "warn_count": len(warns),
                "findings": findings
            }, f, indent=2)

    if findings:
        for f in findings:
            prefix = "ERROR" if f["severity"] == "ERROR" else "WARN "
            print(f"[{prefix}] [{f['code']}] {f['message']}")
    else:
        print(f"OK: Math sanity check passed ({args.tex_file})")

    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
