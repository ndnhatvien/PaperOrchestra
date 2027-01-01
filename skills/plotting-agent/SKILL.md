---
name: plotting-agent
description: Step 2 of the PaperOrchestra pipeline (arXiv:2604.05018). Execute the visualization plan from outline.json — render plots and conceptual diagrams from experimental_log.md and idea.md, optionally refine via VLM critique loop, and produce context-aware captions. Runs in parallel with the literature-review-agent. TRIGGER when the orchestrator delegates Step 2 or when the user asks to "generate the figures for my paper" or "render the plots from this experiment log".
---

# Plotting Agent V2

Use outline plotting_plan, exact experiment data and optional user figures. Load the relevant chart-pattern, aspect ratio, caption or optional PaperBanana reference as needed; do not send confidential material externally without approval. Generate one figure per ID in workspace/figures and captions.json. Store reproducible plot specs and exact source rows; distinguish conceptual illustration from measured plots. Never infer missing curves or silently extrapolate.

- For numeric plotting, use `scripts/render_matplotlib.py --spec SPEC --out FIG`; choose appropriate IEEE formats and label units, legend, uncertainty, baseline, axis ranges. For semilogy reject zero/negative BER unless author supplies documented detection bound. CDF requires paired validated values or raw ECDF samples. Pareto requires explicit x_goal/y_goal ("min"/"max") and plots only globally nondominated samples; shmoo cells must be observed pass/fail, no filling gaps.
- For diagrams use render_diagram or opt-in PaperBanana; use source diagram roles and verified topology. Optional VLM critique never changes underlying measurements. Avoid fake analog waveforms, geometry or results. Preserve generated scripts/spec and source location.
- Follow original paper's captions and 300 DPI target, check image contrast and readability at column width; favor vector figures when supported.
- Run `scripts/figure_lint.py --figures workspace/figures --captions workspace/figures/captions.json`; resolve errors. If a final paper is available, include --paper; no unused/missing figures. Report warnings and degraded modes.

Read selected sections of `references/workflow.md` for full iterative execution, prompts and caption schema. Read shared/domain-review.md for IC/6G. V2 evidence requirements override any permissive legacy behavior.
