# V2.1 design decisions and source references

Research date: 2027-01-02. Original implementation in this repository; the
external projects were studied for architectural ideas, not copied or bundled.
No upstream prompt or source code imported. Repository API license metadata
reported Apache-2.0, MIT and MIT respectively; this is not an independent legal
license audit.

| Reference (pinned revision) | Documented idea | PaperOrchestra adaptation |
|---|---|---|
| [Polaris](https://github.com/ZJU-REAL/Polaris/tree/01fbe2013909b4280ba0038d5d84e813920b6aa8) | Persisted Voyage, dependency-aware resumable execution, deterministic checks and human gates; source-versioned evidence described in the literature RFC | Fixed DAG and local stage receipts; stale ancestors invalidate downstream stages; bounded repair advice; no autonomous runtime or database |
| [PaperKit](https://github.com/peternicholls/PaperKit/tree/70d9a39a50f04975a7a1d9e8df6872278c74b4ca) | Document-first citations, source excerpts/page locators, verification and reproducibility | Exact hash- and locator-checked local evidence for each citation occurrence and numeric claim, reviewed by humans |
| [Academic Paper Workflow](https://github.com/Confidence-huang/academic-paper-workflow/tree/cceb6b7b7e1fff1a3f7142c32573375955885dfc) | Single authoritative source, content/format/PDF/visual gates and source repair | Strict TeX receipts, actual every-page render, artifact-bound human visual checklist and rerender verification |

Reviewed README files and relevant Polaris library-evidence RFC, PaperKit
citation-validation and workflow-agent-contract specs, and Academic Paper
Workflow SKILL/citation contract. Specifications may describe proposed rather
than implemented features. This is not a full comparative code audit.

The base V2 already had local SHA-256 checkpoints, candidate numerical
matching, citation identity/coverage checks and a human-reviewed numeric ledger.
V2.1 extends these rather than replacing the five-agent architecture or adding
another LLM. No API usage or new Python dependencies. Human and file-based
attestations are not access control, signatures, proof of source authenticity,
semantic validation or a guarantee of research validity.

See [integrity-v21](../skills/paper-orchestra/references/integrity-v21.md) and
[benchmark](../benchmarks/README.md). Migration: final_gate.py now requires
two additional review arguments and chained receipts; rebuild and review
actual artifacts instead of fabricating legacy receipts.
