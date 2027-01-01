---
name: paper-writing-bench
description: Reverse-engineer raw materials (Sparse idea, Dense idea, experimental log) from an existing AI research paper to build a benchmark case for evaluating paper-writing pipelines. Replicates the PaperWritingBench dataset construction procedure from arXiv:2604.05018 §3 / App. C. TRIGGER when the user asks to "build a benchmark case from this paper", "reverse-engineer raw materials", or "evaluate my pipeline against PaperWritingBench".
---

# PaperWritingBench

Build benchmark inputs from a permitted source paper with sparse/dense idea, experimental log, template/guidelines, chronological cutoff and withheld answer reference. Use references/bench-overview.md and original extraction prompts; read only needed source sections. Keep benchmark truth and generated inputs separate, do not leak target prose or citations to the generation model, retain source hashes and disclose prior model familiarity. Use identical task materials, tool availability, model, token budget, seeds where available, and independent blinded judges for paired comparisons. Distinguish synthetic test fixtures from real paper benchmarks; report sample size, uncertainty and failures. Do not claim quality or token savings from prompt length alone.

Read references/workflow.md for full benchmark construction and source prompts. Use paper-autoraters to score results. See benchmarks/README.md for V2 protocol.
