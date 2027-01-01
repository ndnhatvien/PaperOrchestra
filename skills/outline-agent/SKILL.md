---
name: outline-agent
description: Step 1 of the PaperOrchestra pipeline (arXiv:2604.05018). Convert (idea.md, experimental_log.md, template.tex, conference_guidelines.md) into a strict JSON outline containing a plotting plan, literature search plan (Intro + Related Work), and section-level writing plan with citation hints. TRIGGER when the orchestrator delegates Step 1 or when the user asks to "outline a paper from raw materials" or "generate the paper structure".
---

# Outline Agent V2

Use approved idea.md, experimental_log.md, target template and guidelines. Load `references/prompt.md` (original paper outline prompt) plus anti-leakage prompt. Produce workspace/outline.json obeying the schema, not manuscript text. No numerical claims outside the supplied source; flag missing information. Preserve audience, venue, figure IDs, literature clusters, research questions and section logic.

For IEEE/IC/6G load shared/domain-review.md and the applicable domain rhetoric reference only. Include falsifiable claims, scenario/corner conditions, baselines, figures/tables and evidence location for each planned claim. Missing critical comparisons become author questions rather than invented experiments. Read `references/allowed-values.md` before constructing the JSON. Run `scripts/validate_outline.py workspace/outline.json`; stop and correct errors. Feed only plotting_plan or intro_related_work_plan to the relevant next agent. Reconciliation must preserve figure identity and source truth.

Detailed prompt and output format: `references/workflow.md`, `references/prompt.md`, schema and allowed-values references. Keep the full schema and original methodology; V2 guards take precedence.
