# V2.3 audit validation — 2027-01-02

| Check | V2.2 | V2.3 |
|---|---:|---:|
| Paired synthetic gate controls | 12/15 | 15/15 |
| Existing regression tests | 150/150 | 150/150 |
| New audit tests | — | 13/13 |
| New controlled helper cases | — | 12/12 |

The paired gate trial used the exact local V2.2 snapshot corresponding to
dc3ea4a, a **synthetic ReportLab PDF plus actual Poppler rendering** and
synthetic compile receipt, not actual TeX in this local run. CI runs real
TeX. Both versions passed the clean control and blocked the eleven existing
invalid controls. V2.3 additionally blocked incomplete audit coverage,
self-verification and stale review binding. These are contract checks,
not measured LLM review accuracy. Existing integrity benchmark remains 18/18.

The public SPOT subset was actually downloaded at the pinned revision and
processed with the adapter: 62 unique papers, 68 annotations, 666 image
blocks. Only aggregate manifest and SHA-256 are committed; no external paper
or gold content. No model predictions or independent SPOT adjudications have
been produced yet. Do not compare these counts to an F1 score or the full SPOT
metadata cohort.

## Context

The two active SKILL.md files total 6,910 UTF-8 bytes (V2.2) vs 7,336 (V2.3),
+426 bytes (+6.2%). Detailed schemas and benchmark data are loaded on demand.
No tokenizer/billed-token measurement in this run. V2.3 does not demonstrate
a token reduction over V2.2.

## Reproduce

```bash
python tests/run_tests.py
python benchmarks/integrity_benchmark.py --root .
python benchmarks/v23_audit/benchmark.py
python tests/v21_release_smoke.py --fixture-pdf --baseline-root /path/to/v22
# Real TeX/Poppler with installed dependencies:
python tests/v21_release_smoke.py
```

See [V2.3 protocol](../../docs/v23-audit.md) for a paired model evaluation
on a frozen SPOT revision. Model comparison is pending; no claim of superiority
or automated scientific certification.

## Real-paper model pilot (checkpointed)

See [SPOT blind pilot protocol](spot-pilot/README.md). The eight-paper sample,
frozen prompt and scorer are prepared; independent Astra predictions and
blind adjudication must be complete before reporting model-quality metrics.
