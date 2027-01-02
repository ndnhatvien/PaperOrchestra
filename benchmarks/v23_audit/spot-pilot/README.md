# Paired, blind SPOT paper-review pilot

## Predeclared protocol

- Source: public [amphora/SPOT](https://huggingface.co/datasets/amphora/SPOT)
  snapshot revision `0641b6aea2495b7262a349856d24ebeea93a8e58`.
  Parquet SHA-256:
  `d6963c555d61f528b65f79e72d03477885fd4175ef4489dcc37c1d232e2c2c3e`.
- Population: 62 papers / 68 annotations. Before opening gold, filter on
  at most 45,000 text characters and at most 12 images; 34 papers eligible.
  Sort by adapter paper ID; draw 8 without replacement via
  Python `random.Random(20270102).sample`. This is a restricted convenience
  population, not a representative random sample of all 62. No negative
  clean-paper controls in this subset.
- Inputs: full SPOT text blocks with physical line labels and original
  image blocks extracted without image rescaling or external fetching.
  Text blocks retain their original content; insert explicit block markers.
  Same eight papers, 236,867 original text characters and 31 images per arm.
- Both reviewers: independent GPT-6.3 Astra, high reasoning setting,
  same prompt, at most five substantive predictions per paper, no web,
  no answer/errata access, local Python/SymPy/numpy and frozen skill tools.
  V2.2 source head `dc3ea4a52aa7054dcd803678aa0d4d8dc4b7d497`;
  V2.3 source head `11d91f22d387d6e75c30c03a36d24b8e8086874d`.
  Each reviewer can see their own method, not the opposing predictions.
  The first two papers per arm completed before a workspace-credit interruption.
  Identical model/effort and frozen methods resumed in fresh contexts for the
  remaining six, without reading or modifying C01–C02 predictions. This is
  a checkpointed single pilot, not six independent repeated runs.
  Both share exactly the same underlying corpus. This is a tool-assisted
  review, not an autonomous end-to-end release workflow, not a proof of
  any manuscript's correctness. No new API provider or external paid endpoint.
- Freeze and hash predictions before loading gold. Exact anchor match
  checks use source line ranges and whitespace-normalized excerpt
  containment. Every additional anchor must also validate. Invalid anchor
  predictions remain in the denominator and cannot match gold.
- Judge is blinded to arm assignment and sees randomly shuffled prediction
  IDs, source evidence and gold. Method-specific tool receipts are preserved
  privately but not provided to the judge; rationale may still signal
  method style. Judge labels each prediction for semantic gold matches
  and independent support; unmatched predictions may be valid new issues.
  Scorer performs maximum-cardinality one-to-one matching per paper/arm.
- Primary metrics: strict annotated-error precision, recall, F1; independent
  supported/unsupported/inconclusive predictions, invalid anchors and
  unsupported P0/P1. Pair differences bootstrapped over the eight sampled
  papers (10,000 deterministic resamples), descriptive only.
- Do not publish paper content, figures, exact text anchors, gold
  commentary or identifying raw prediction records. Publish aggregate
  results and redacted case-level counts plus checksums.

## Reproduction

Use authorized local dataset snapshot and `spot_adapter.py` as documented
in the parent README. Optional preparation dependencies: Python and
Pillow, plus PyArrow only if reading Parquet.

```bash
# With separate reviewer/label directories already prepared:
D=benchmarks/v23_audit/spot-pilot
python "$D/prepare.py" --reviewer-dir /private/reviewer \
  --baseline-root /path/to/v22-checkout --candidate-root /path/to/v23-checkout \
  --output /private/pilot
# Run two distinct model contexts using reviewer-prompt.md.
# Only after complete prediction output:
python "$D/blind.py" --pilot /private/pilot --gold /private/gold/gold.json
# Run blind adjudication using judge-prompt.md.
python "$D/score.py" --pilot /private/pilot
```

Private reviewer inputs, method snapshots, outputs and mapping must be
access-controlled in a production evaluation. The local pilot uses
separate declared read paths in a shared machine; not a cryptographic
sandbox. The instructions prohibit access, and no gold was loaded into
reviewer prompts on purpose. Agent file-read attestations are not
hardware-enforced. Use separate isolated contexts/filesystems for a formal
external study.

## Completed pilot — 2027-01-02

Two independent GPT-6.3 Astra reviewers (high reasoning) completed all 16
paper-review runs; C01–C02 were preserved across the credit interruption
and C03–C08 were completed in two fresh, independent contexts with the same
model, effort and exact frozen methods. Two additional blinded GPT-6.3
Astra judges (high) each adjudicated four disjoint cases. There is one
judgment per prediction and no inter-rater agreement estimate. All 72
prediction anchors passed exact source-line checks. Reviewer-reported
coverage was 8/8 papers and 31/31 images for each arm.

| Metric | V2.2 | V2.3 |
|---|---:|---:|
| Predictions | 37 | 35 |
| Strict SPOT matches (9 gold) | 6 | 6 |
| Annotated-error precision | 16.22% | 17.14% |
| Recall | 66.67% | 66.67% |
| F1 | 26.09% | 27.27% |
| Judge-supported predictions | 36/37 | 35/35 |
| Supported without assigned gold match | 30 | 29 |
| Unsupported | 1 | 0 |
| Unsupported P0/P1 | 1 | 0 |
| Invalid anchors | 0 | 0 |
| Prediction-attached tool receipts | 13 | 13 |

Both arms matched exactly the same six gold records. The difference in
strict F1 (+1.19 percentage points) comes from fewer predicted issues, not
more gold detections. Paired case bootstrap (10,000 draws): F1 difference
95% percentile interval 0.00 to +3.64 points; precision difference
0.00 to +2.95 points; recall equal in every sampled case. This restricted
pilot does not demonstrate a recall improvement or statistically
established superiority. C02 was missed by both; C07's gold annotation
was redacted/underspecified, and C08 includes overlapping gold annotations.
All nine annotations remain in the predeclared denominator; duplicate
matches are forbidden. The SPOT annotations are not exhaustive negatives,
so strict precision is not the true scientific false-positive rate.

The model judge credited a large number of substantive unannotated
findings. This is model adjudication, not expert/human verification.
V2.2 found one additional supported nonmatch and one unsupported severe
finding compared with V2.3, while V2.3 was more selective overall.
Both reviewers produced 13 prediction-level tool receipts; those are
records, not total actual tool calls.

### Context footprint

Based on reviewer-reported referenced files, counting the full file sizes
once per phase (including files read only in portions), not consumed tokens:

| Markdown reference footprint | V2.2 | V2.3 |
|---|---:|---:|
| Initial context | 6,485 B | 20,135 B |
| Resumed context | 19,203 B | 18,345 B |
| Sum across both contexts | 25,688 B | 38,480 B |

V2.3 therefore referenced 49.8% more Markdown bytes across the two phases
in this run. The two arms consumed identical paper input (236,867 text
characters and 31 images); the actual billed tokens/cost, tool output
tokens, and latency per case are unavailable. No token saving claim.

### Disposition

Keep V2.3's stronger deterministic audit and independent release gate;
the measured review-quality change is modest and not a recall gain.
Prioritize new coverage of missed substantive errors, compact the added
reference docs, and test a preregistered broader sample including long
multimodal papers, clean-paper negative controls, repeated model runs,
and independent expert adjudication before making a superiority claim.

See [results.json](results.json) for pseudonymous per-case counts, bootstrap
intervals, file footprints and prediction/adjudication hashes. Raw source
text, figures, reviewer outputs and human annotations remain local and
are not committed.
