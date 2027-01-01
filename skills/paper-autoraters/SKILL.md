---
name: paper-autoraters
description: Run the four paper-quality autoraters from PaperOrchestra (arXiv:2604.05018, App. F.3) — Citation F1 (P0/P1 partition + Precision/Recall/F1), Literature Review Quality (6-axis 0-100 with anti-inflation rules), SxS Overall Paper Quality (side-by-side), and SxS Literature Review Quality (side-by-side). TRIGGER when the user asks to "score this paper draft", "evaluate against the benchmark", "compare two papers", or "run the autoraters".
---

# Autoraters

Evaluate outputs using the paper's citation F1, literature review rubric and side-by-side paper and related-work quality prompts (references/workflow.md and original references). Load only the required rubric. Use scripts/compute_f1.py with known truth; do not treat an LLM judge as evidence verifier. For a paired quality benchmark, blind and randomize variant labels, hold input/model/tools constant, require evidence-grounded rationales and track ties. Report judge/model identity, sample size, scoring rubric, uncertainty, actual token counts where available and protocol limitations. A single self-assessment or deterministic gate pass does not prove research quality. Never claim original-paper benchmark results for this repository.

Detailed legacy prompt execution: references/workflow.md. V2 paired benchmark protocol: benchmarks/README.md.
