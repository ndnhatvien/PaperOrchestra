## V2.2 review validation

See [paired gate and GPT-6.3 Astra pilot](v22-review/README.md). Deterministic and model results are reported separately.

# V2.1 validation and benchmark

## V2.1 paired release-gate pilot (2027-01-02)

Base V2 main commit `d7f337ee70c8707cf001bbdde07b0286ce0c7bf9`.
All 202 non-binary snapshot files verified against Git blob hashes; the nine
unchanged PDF/PNG example assets were not downloaded for this test. Same
synthetic two-page ReportLab PDF, local two-page evidence PDF, citations,
review fixtures and eight adversarial case expectations for both versions.
Real Poppler renders and extracts text; the compile receipt is deliberately a
synthetic test fixture (NOT an actual LaTeX compilation or human approval).

| Metric | V2 | V2.1 |
|---|---:|---:|
| Correct final-gate responses to 8 targeted cases | 2/8 | 8/8 |
| Existing integrity benchmark | 18/18 (previous V2 record) | 18/18 |
| Additional V2.1 unit cases | — | 15/15 |
| Orchestrator SKILL.md bytes | 4,670 | 4,576 |

The cases target **new controls** (wrong evidence PDF page, omitted citation
occurrence, missing/failed page review, modified page render and stale upstream
receipt); both accept a valid fixture and reject a stale manuscript. This is not
a representative quality benchmark or an evaluation of model writing, and the
new gate deliberately changes the final approval contract. See
`v21-gates.json` for exact paired exit codes.

```bash
python tests/run_tests.py
python benchmarks/integrity_benchmark.py --root .
python tests/v21_release_smoke.py --fixture-pdf --baseline-root /path/to/v2 --out /tmp/v21-gates.json
python tests/v21_release_smoke.py  # actual TeX + Poppler; requires installed TeX formats
```

The real TeX smoke was attempted on both V2 and V2.1; local pdflatex could not
find pdflatex.fmt. The local fixture-based PDF/Poppler run passed; actual LaTeX
compilation is blocked in this runtime, not claimed as verified. CI installs
TeX and Poppler and runs both real smoke tests. The 2% entry-point byte reduction
is a file-size measurement, not a measured token reduction; new reference
material is loaded only on recovery/finalization. No paid API or LLM calls.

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
