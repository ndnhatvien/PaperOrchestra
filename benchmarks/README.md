# V2 validation and benchmark

## Completed offline integrity benchmark (2027-01-01)

Baseline: main commit `1cfd0d7576d723288c5686c3009fa1c37c6dfb17`. The baseline text snapshot was hash-verified for all retrieved sources; binary examples and IEEEtran classes were not needed for these cases. The paired harness now contains 22 synthetic tasks, including unverified citations, ragged simulation tables, traversal attempts and stale checkpoints.

| Metric | Baseline | V2 |
|---|---:|---:|
| Original unit tests passing | 94 / 95 | 95 / 95 |
| Additional V2 unit tests | N/A | 11 / 11 |
| Paired integrity cases | 2 / 22 | 22 / 22 |
| Skill entry-point bytes | 114,092 | 23,916 |
| Skill entry-point whitespace words | 14,670 | 2,980 |

Cases and observations in baseline-integrity.json and v2-integrity.json. Targeted adversarial cases are not a representative distribution, and results do not measure paper quality. Entry-point text decreases 79.0% by bytes and 79.7% by whitespace words; actual LLM context/tokens, latency and costs depend on loading, tasks and tokenizer, and were not measured. The archived guides and specialized references remain available.

Reproduce:
```bash
python tests/run_tests.py
python benchmarks/integrity_benchmark.py --root /path/to/baseline --allow-failures
python benchmarks/integrity_benchmark.py --root .
python benchmarks/runtime_benchmark.py --root . --out runtime.json
python benchmarks/quality_benchmark.py --root . --out quality-protocol.json
python tests/latex_smoke.py
```

Full PDF smoke was attempted locally but blocked by the runtime's incomplete TeX installation (pdflatex.fmt missing); CI installs TeX and runs a synthetic real compile. Network-backed citation queries and clean dependency installation require an available environment; no paid APIs called. CI results must be verified before merge.

## Strong-model quality benchmark protocol (runner still required)

`quality-cases.json` freezes the repository's three controlled input-only examples and the hard cases for contradictory sources, missing PVT/corner, missing baseline fairness, unverified citation and unverified EDA logs. Freeze raw data and task prompt per case. Do not provide generated manuscript, judge answer or test outcome to the generating model.

1. Within each case run baseline and V2 in independent fresh sessions using the same strong model, maximum output/token budgets, tool availability, citation fixture/pool and environment. Record exact model, observed tokens, wall time and tool failures (at least three repeats per case if affordable). Use the real workflow; do not equate shorter skill entry points with shorter total context.
2. Blind and randomize outputs. Independent expert judge(s) score scientific fidelity and grounded numerical claims (30), citation/related work identity and relevance (20), domain-specific methodology/conditions (20), logical flow and reproducibility (15), IEEE/LaTeX and writing clarity (15); mark invented/unsupported results as critical. Require evidence-linked reasoning, report ties and failures.
3. Compare paired scores, error counts, token usage and uncertainty. Keep deterministic integrity results separate from model judgments; distinguish pilot results from generalizable claims. Report any model/host/tool differences. Use no private research materials without consent.

The machine-checkable result schema is accepted by `quality_benchmark.py`. Each run must include `case_id`, `variant`, `repeat`, exact `model`, `input_tokens`, `output_tokens`, `wall_ms`, `tool_failures`, and the five 0–100 rubric scores. The harness requires all paired runs and at least three repeats per variant before reporting a score delta. Without `--results`, it emits `protocol_only` and deliberately makes no paper-quality claim.

`runtime_benchmark.py` reports SKILL byte/word counts as context-footprint proxies, measures deterministic harness wall time, and records model token/latency fields only when an external runner prints a JSON usage record. It never converts bytes to claimed LLM tokens.

See paper-writing-bench and paper-autoraters for original-paper protocols. Do not attribute the original PaperOrchestra publication's benchmark results to V2.
