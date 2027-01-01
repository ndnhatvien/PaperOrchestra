# V2 validation and benchmark

## Completed offline integrity benchmark (2027-01-01)

Baseline: main commit `1cfd0d7576d723288c5686c3009fa1c37c6dfb17`. The baseline text snapshot was hash-verified for all retrieved sources; binary examples and IEEEtran classes were not needed for these cases. Same 18 synthetic tasks, expected outcomes, environment, CLI harness and data for both variants.

| Metric | Baseline | V2 |
|---|---:|---:|
| Original unit tests passing | 94 / 95 | 95 / 95 |
| Additional V2 unit tests | N/A | 11 / 11 |
| Paired integrity cases | 2 / 18 | 18 / 18 |
| Skill entry-point bytes | 114,092 | 23,916 |
| Skill entry-point whitespace words | 14,670 | 2,980 |

Cases and observations in baseline-integrity.json and v2-integrity.json. Targeted adversarial cases are not a representative distribution, and results do not measure paper quality. Entry-point text decreases 79.0% by bytes and 79.7% by whitespace words; actual LLM context/tokens, latency and costs depend on loading, tasks and tokenizer, and were not measured. The archived guides and specialized references remain available.

Reproduce:
```bash
python tests/run_tests.py
python benchmarks/integrity_benchmark.py --root /path/to/baseline --allow-failures
python benchmarks/integrity_benchmark.py --root .
python tests/latex_smoke.py
```

Full PDF smoke was attempted locally but blocked by the runtime's incomplete TeX installation (pdflatex.fmt missing); CI installs TeX and runs a synthetic real compile. Network-backed citation queries and clean dependency installation require an available environment; no paid APIs called. CI results must be verified before merge.

## Strong-model quality benchmark protocol (not completed by this deterministic harness)

Use the repository's three controlled input-only examples: examples/minimal (AI/ML), examples/wireless-6g-ris-beamforming (wireless), examples/ic-design-ai-accelerator (IC). Add hard cases for contradictory sources, missing PVT/corner, missing baseline fairness, and unverified citation. Freeze raw data and task prompt per case. Do not provide generated manuscript, judge answer or test outcome to the generating model.

1. Within each case run baseline and V2 in independent fresh sessions using the same strong model, maximum output/token budgets, tool availability, citation fixture/pool and environment. Record exact model, observed tokens, wall time and tool failures (at least three repeats per case if affordable). Use the real workflow; do not equate shorter skill entry points with shorter total context.
2. Blind and randomize outputs. Independent expert judge(s) score scientific fidelity and grounded numerical claims (30), citation/related work identity and relevance (20), domain-specific methodology/conditions (20), logical flow and reproducibility (15), IEEE/LaTeX and writing clarity (15); mark invented/unsupported results as critical. Require evidence-linked reasoning, report ties and failures.
3. Compare paired scores, error counts, token usage and uncertainty. Keep deterministic integrity results separate from model judgments; distinguish pilot results from generalizable claims. Report any model/host/tool differences. Use no private research materials without consent.

See paper-writing-bench and paper-autoraters for original-paper protocols. Do not attribute the original PaperOrchestra publication's benchmark results to V2.
