## V2.4.0 — Evidence-Aware Review

- Explicit claim facets, exact anchored source graph and material evidence gate.
- Source quality warnings and retracted direct reliance block; optional inert report import and advisory gap/style findings.
- Compact on-demand reviewer reference; selected installed-scientific-skills routing.
- All V2.3 and human gates retained; refresh receipts for final workspaces.

## V2.3.0 — Independent Scientific Audit

- Add receipt-bound cross-section audit; independent criticality must account for every reproducible candidate. No score overrides.
- Exact bounded polynomial checks; counterexamples are domain-checked and no finite sample certifies an identity.
- Optional physical-page PDF notes and cross-model disagreement reporting.
- Offline SPOT corpus preparation and one-to-one external adjudication scoring; no dataset or API calls in CI.
- Keep installed scientific-skills routing and previous strict human evidence gates.

## V2.2.0 — Deep Scientific Review

- Active refinement uses independent issue verification and stable, evidence-linked closure, not score-based acceptance or arbitrary concession delays. Legacy scripts retained for historical replay.
- Segment risk routing, bounded context slices and global review checks; precise source/search logs, cutoff and scope disclosure, independently audited coverage.
- Required receipt-bound scientific review ledger on final gate; standalone review, exact arithmetic/paired-observation check receipts, opt-in local scientific-skills routing.
- Existing human evidence, page QA, strict compile and workflow receipts retained.
- Synthetic adversarial regression, paired gate and strong-model review pilot. See docs/v22-review.md and benchmarks/v22-review/.

# Changelog

All notable changes to PaperOrchestra are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [2.1.0] — dependency-aware recovery, primary evidence and PDF QA

- Added chained, local stage receipts with explicit optional plotting and stale-descendant detection; preserved legacy checkpoint helpers.
- Added exact occurrence-level citation and numeric-claim source anchors, PDF page/text line verification, and independent human source attestation.
- Added real Poppler page render manifests, rerender verification, and a human checklist over every page. Final gate requires both new reviews plus V2 claim ledger and current stage receipts.
- Strict compilation receipts now distinguish draft mode and bind staged TeX styles. Extended offline negative controls and CI smoke with TeX and Poppler; no new Python dependencies or model API.
- Original implementation motivated by documented architecture of Polaris, PaperKit and Academic Paper Workflow. See docs/v21-design.md.

## [2.0.0] — scientific integrity, reliability and lean skills

- Added human-attested claim ledger, final integrity gate, strict citation handling, stage SHA-256 checkpoints, isolated compiler staging and stale-output detection.
- Fixed unit/metric coincidence, self-claim attribution, coverage rounding/comments, invalid partially fixed citation pools, malformed reviewer scores/critical booleans, timing target/Fmax and cell/gate-count confusion, power parsing, CDF and Pareto behavior.
- Privacy-first explicit roots and approved, locally redacted batches; setup is noninteractive and does not store credentials.
- Added Expert IC/6G checklist and optional scientific-skills handoff; retained detailed workflow and original prompt references with compact skill entry points.
- Added Python 3.12 dependency snapshot, CI workflows, deterministic benchmark and regression tests. Benchmark scope/limitations are documented in benchmarks/README.md.

## [Unreleased] — Wireless 6G & IC Design Adaptation

Domain specialization package adapting PaperOrchestra for Wireless Communications, 6G Networks, and Integrated Circuit (IC) Design / VLSI.

### Added

- **`templates/ieee_transactions/` & `templates/ieee_conference/`** — Bundled official `IEEEtran.cls` and `IEEEtran.bst` with pre-configured `template.tex` and `guidelines.md` for journal (JSAC, TWC, JSSC, TCAS) and conference (GLOBECOM, ICC, ISSCC, DAC, DATE) submissions. Tested against `pdflatex` compilation.
- **`skills/shared/domain_rhetoric_wireless_6g.md`** — Rhetorical blueprints and mathematical notation standards for 6G wireless papers: vector/matrix conventions ($\mathbf{h}, \mathbf{H}^H, \mathcal{CN}$), System & Channel Model templates, optimization problem formulation ($\mathcal{P}_1$ max sum-rate subject to QoS and power), and simulation presentation standards.
- **`skills/shared/domain_rhetoric_ic_design.md`** — Rhetorical blueprints for chip design: Power-Performance-Area (PPA) standards, Walden/Schreier Figure of Merit (FoM), transistor-level circuit narratives, EDA sign-off guidelines, and mandatory State-of-the-Art comparison tables.
- **`math_sanity.py` (section-writing-agent)** — Deterministic quality gate checking display/inline math delimiter balance, equation cross-reference integrity (`\eqref{...}` vs `\label{...}`), unreferenced equations, and Big-O notation (`\mathcal{O}(\cdot)`).
- **`test_math_sanity.py`** — 9 stdlib-only unit tests covering math balance, equation cross-references, and notation standards.
- **`extract_eda_wireless_logs.py` (agent-research-aggregator)** — Deterministic extractor for Synopsys/Cadence/OpenROAD EDA reports (timing slack, frequency, cell area, dynamic/leakage power) and simulation CSV logs (SNR, BER, Sum-Rate) directly into markdown tables for `experimental_log.md`.
- **`test_extract_eda_wireless_logs.py`** — 2 stdlib-only unit tests for EDA and wireless simulation log parsing.
- **Transposed SOTA comparison table support in `table_lint.py`** — Added support for hardware comparison tables where metrics are rows and prior works are columns, validating row-wise metric arrows and constant precision per metric.
- **2 complete domain examples**:
  - `examples/wireless-6g-ris-beamforming/`: RIS-assisted sub-THz 6G beamforming with FP-ADMM optimization.
  - `examples/ic-design-ai-accelerator/`: 28nm near-threshold edge AI accelerator with EDA PPA sign-off metrics.
- **`arxiv_search.py` (literature-review-agent)** — Free, keyless arXiv API client for Phase 1 candidate discovery in `cs.IT`, `eess.SP`, `cs.AR`, and machine learning, with 4 unit tests.
- **Engineering plot support in `render_matplotlib.py`** — Added `semilogy` (log-scale BER/SER curves), `cdf` (cumulative distribution function), `pareto` (PPA trade-offs), and `shmoo` (voltage vs frequency Pass/Fail matrices).
- **`compile_paper.py` (paper-orchestra)** — Robust automated compiler that stages `paper.tex`, `refs.bib`, figures, and `.cls`/`.bst` files into `workspace/final/`, runs multi-pass `latexmk` or `pdflatex` + `bibtex`, parses logs, and verifies that no undefined citations remain.
- **`da-reviewer-ieee.md` (content-refinement-agent)** — Specialized Devil's Advocate adversarial protocol targeting physical realism (imperfect CSI, realistic power dissipation models, near-field effects) and silicon validity (mismatched process nodes, PVT corner sensitivity, standard FoM).

---

## [v0.3.0] — 2026-09-21

Four new deterministic gates and a rhetorical reference layer for the drafting
agents. Every gate ships with stdlib-only regression tests (72 in total) and
adds no dependencies.

### Added

- **`skills/shared/section_rhetoric.md`** — per-section structural templates (three Abstract variants, the Introduction logic chain, the Related Work paragraph template, the Method module triad, the three Experiments questions, Conclusion scope-vs-defect limitations) plus per-section checklists. The App. F.1 prompts specify what each section must contain but not how its paragraphs should be shaped; this supplies that layer. Wired into Step 3 (Intro + Related Work), Step 4 (Abstract/Method/Experiments/Conclusion), and the Step 5 reviewer's Logical Flow axis. Templates adapted from [Master-cai/Research-Paper-Writing-Skills](https://github.com/Master-cai/Research-Paper-Writing-Skills) (MIT).
- **`--out-md` claim-evidence map** — `Value | Section | Claim | Evidence | Status` table ordered needs-evidence first, for direct use as a revision agenda. Claims are now tagged with the section they appear in (including `Abstract`).
- **`skills/paper-orchestra/scripts/test_claim_evidence_gate.py`** — 18 stdlib-only regression tests, one per bug above. Run: `python3 skills/paper-orchestra/scripts/test_claim_evidence_gate.py`.
- **`skills/content-refinement-agent/references/claim-evidence-map.md`** — the three claim statuses, what the gate does not check, and how Step 0 feeds findings into the revision agenda.
- **`reverse_outline.py`** (content-refinement-agent) — strips a draft to one topic sentence per paragraph and flags `no-topic-sentence` (opens on a connective, or too short to carry a message), `overlong`, `multi-pivot`, `orphan`, and `citation-dump`. Run-in bold headings are merged forward so the convention does not register as a missing topic sentence. Advisory by default; `--strict` exits 1 on any flag.
- **`references/reverse-outline.md`** — flag semantics and the four questions to ask of a topic-sentence sequence.
- **`test_reverse_outline.py`** — 16 stdlib-only tests covering preamble/float stripping, run-in heading merges, and each flag.
- **`table_lint.py`** (section-writing-agent) — checks generated tables against the booktabs conventions. ERRORs: vertical rules, `\hline`/`\cline`, missing `\toprule`/`\bottomrule`, caption below the tabular, missing caption, `table` environment with no tabular. WARNs: no `\label`, six-word captions, numeric columns with no `↑`/`↓` direction marker, mixed decimal precision within a numeric column, tables placed after the Conclusion. Runs as a Step 4 gate alongside `orphan_cite_gate.py` and `latex_sanity.py`.
- **`test_table_lint.py`** — 19 stdlib-only tests, one per rule.
- **Readability rules section in `references/latex-table-patterns.md`** — metric direction in headers, units in headers rather than cells, constant decimal precision per column, one-table-one-message, `\multicolumn` + `\cmidrule` grouping instead of vertical separators, restrained highlighting, and what a caption is for.
- **`figure_lint.py`** (plotting-agent) — makes the Step 2 hard rules checkable. ERRORs: rendered figure with no caption, caption with no file, empty caption, raster too small to print. WARNs: under ~300 DPI at single-column width, aspect ratio past 4:1, self-numbering captions (`Figure 3: ...`), captions under eight words, and a figure set containing no architecture/pipeline figure. `--paper` cross-checks that the draft uses every rendered figure and references no missing file. PNG geometry is read from the IHDR/pHYs chunks directly, so no imaging dependency is added.
- **`test_figure_lint.py`** — 19 stdlib-only tests; PNG fixtures are synthesized in a temp directory rather than committed as binaries.

### Fixed

- **`claim_evidence_gate.py` extracted almost nothing from real LaTeX.** Three compounding bugs: `\%` was treated as a comment start (deleting the rest of every line containing a percentage), percentages/multipliers/bounds were matched against plain-text forms that never occur in LaTeX (`3.2\%`, `2.13$\times$`, `${>}85\%$`), and `\cite{...}` was deleted before attribution detection ran, so the citation cues in `PRIOR_WORK_CONTEXT` could never fire. On the bundled `agentic-security-report` example the gate found **1 claim**; it now finds **52**, and a fabricated uncited result injected into that paper is now caught (exit 1) where it previously passed.
- **Global value dedup let match order decide classification.** A number first seen in Related Work suppressed the identical number claimed in Experiments. Claims are now deduped on `(value, sentence)`.
- **`baseline` / `compared to` were attribution cues**, which reclassified our own comparative results ("improves over the strongest baseline by 3.2%") as someone else's numbers. Cues narrowed to citation markers and explicit ascriptions.
- **Removed the unreachable weak-support branch** and the `build_number_index()` helper that only fed it.
- **`examples/agentic-security-report`: `fig_attack_success_rates` had no entry in `captions.json`** while being referenced by the paper — found by the new linter on its first run. Caption added from the figure's own `\caption` text.

### Changed

- **The reverse-outline gate is wired in as Gate C** of the pre-refinement sequence (the research-brief gate becomes Gate D) and into every reviewer call, where the topic-sentence sequence is the input for the rubric's Logical Flow axis.
- **`claim_evidence_gate.py` now reports findings on drafts that previously passed vacuously.** It remains a WARN gate — nothing halts — but Step 0 worklog entries will start carrying `claim_evidence: WARN` where they never did.

---

## [v0.2.0] — 2026-04-25

### Added

- **`agent-research-aggregator` skill** — new multi-agent skill that orchestrates parallel sub-agents to aggregate and synthesise research findings across multiple papers (#3).
- **Auto-detection for `agent-research-aggregator`** — the skill is now opt-in and activates only when the host environment supports multi-agent spawning, so single-agent setups are unaffected.
- **`setup.sh`** — one-shot setup script that wires the multi-agent skills integration into the host environment (#2).
- **`build_pdf.py`** — reportlab-based fallback PDF builder for environments where LaTeX is unavailable; the plotting-agent can now produce a PDF without a full TeX installation.
- **PaperBanana backbone for plotting-agent** — optional integration that routes figure-generation through PaperBanana's hosted rendering service.
- **OpenRouter / Google key support for PaperBanana** — the PaperBanana integration now accepts an OpenRouter key or a Google (Gemini) key in addition to the original Gemini-only path.
- **Semantic Scholar API key integration** — optional `SEMANTIC_SCHOLAR_API_KEY` support raises the literature-review-agent's rate limit from the anonymous tier.
- **Exa search backend for `literature-review-agent`** — alternative search path using the Exa semantic-search API; activated by setting `EXA_API_KEY`.

### Fixed

- **Pipeline bottlenecks in CitationRL end-to-end run** — resolved several performance issues identified during a full CitationRL benchmark pass: redundant re-fetch loops, blocking I/O in the citation-gate helper, and a slow-path in the refinement halt logic.

### Changed

- Simplified PaperBanana integration surface; added upstream citation in `CITATION.cff`.
- Project renamed to **PaperOrchestra** in all README headings (was previously referred to by its earlier working name).

### Documentation

- Added paper preview thumbnail, performance metrics table, skills explanation section, and OOS-metrics achievement badge to `README.md`.
- General README refactoring for clarity and formatting.

---

## [v0.1.0] — 2026-04-09

Initial public release.

Seven composable skills mirroring the PaperOrchestra five-agent pipeline
(Song et al. 2026, arXiv:2604.05018) plus a benchmark harness and four
autoraters. Verbatim reproductions of all 13 prompts from the paper's
appendices with per-page citations. Deterministic Python helpers only —
no embedded LLM clients, no API keys required at the skill layer.

[v0.2.0]: https://github.com/Ar9av/PaperOrchestra/compare/v0.1.0...v0.2.0
[v0.1.0]: https://github.com/Ar9av/PaperOrchestra/releases/tag/v0.1.0
