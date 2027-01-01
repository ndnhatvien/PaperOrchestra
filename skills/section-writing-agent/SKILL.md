---
name: section-writing-agent
description: Step 4 of the PaperOrchestra pipeline (arXiv:2604.05018). ONE single multimodal LLM call that drafts the remaining paper sections (Abstract, Methodology, Experiments, Conclusion), extracts numeric values from experimental_log.md into LaTeX booktabs tables, splices the generated figures from Step 2, and merges everything into the template that already contains Intro + Related Work from Step 3. TRIGGER when the orchestrator delegates Step 4 or when the user asks to "write the methodology and experiments sections" or "fill in the rest of the paper".
---

# Section Writer V2

Inputs: validated reconciled outline or outline, idea/log, original template, venue guidelines, verified citation pool/refs, frozen intro_relwork.tex, figures/captions, tex profile. Extract structured numeric tables with `scripts/extract_metrics.py --log ... --out workspace/metrics.json`. Use source row IDs and exact units; summaries are navigation, not evidence. Apply anti-leakage prompt and selected `references/prompt.md` / shared/section_rhetoric rules. Load domain rhetoric for IEEE 6G or IC only.

Write complete drafts/paper.tex (one multimodal call when context fits; for long manuscripts use bounded section-specific drafting plus integration, preserve frozen verified intro). Respect actual figures and caption; if no vision, note limitation, never invent visual observations. Distinguish simulations from measurement and results from hypotheses. No fake experiments, claims, proof, citations or baselines. Use `figures/ID` for staged compile. Keep template formatting, page limits, mandatory sections.

Run orphan_cite_gate.py with refs.bib; latex_sanity.py, math_sanity.py, table_lint.py on draft; paper-orchestra/scripts/anti_leakage_check.py; claim_evidence_gate.py --paper ... --log ... --out workspace/claim_evidence_report.json. Correct errors and flag remaining unsupported/attributed claims in evidence ledger. Numeric matches are only candidate evidence, not semantic validation. Missing evidence becomes author question or limited language, never manufactured. Review equations for dimensions, conditions and assumptions (math lint is syntactic).

Read selected sections of references/workflow.md for preflight, template/caption conventions, examples and exact original prompt. Use domain-review.md for domain checklist. Final integrity approval belongs to the researcher.
