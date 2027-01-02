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
