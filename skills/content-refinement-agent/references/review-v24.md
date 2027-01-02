# Review V2.4 — compact active workflow

1. Plan via `deep_review.plan` (Standard unless user selects mode), complete every
   task; use exact `context_slice` and `evidence_review.risk_index` to locate
   high-risk claims, then read the surrounding and cross-section evidence.
   Never skip whole-paper tasks or infer defect from cue. Fast is draft only.
2. For each precise issue: anchor, category, priority, consequence, concrete
   repair, confirmed/inconclusive. Check math assumptions/dimensions and attempt
   counterexample; verify measured vs simulated scope, baselines, samples/splits,
   uncertainty, figures, attribution and novelty. For exact arithmetic use
   review_checks; polynomial/counterexample and scoped quantity/partition checks
   use scientific_audit and math_audit. See [audit schema](../../../docs/v23-audit.md)
   only when building those receipts. Sampling is not proof; distinguish observed
   failure from absence of evidence.
3. For externally supported/experimental claims map every citation occurrence
   and declared factual claim to exact approved primary evidence. Check scope,
   strength, attribution, support; classify via evidence_review.claim_verdict:
   supported, weakly_supported, overstated, misrepresented, contradicted,
   unsupported, unverifiable. Unsupported/unknown source never becomes verified.
   Source metadata: retraction, version/kind, identity, evidence and cutoff;
   preprint/low citation count is not inherently unreliable. For full evidence
   ledger and external report import see [V2.4 contract](../../../docs/v24-evidence.md).
   Novelty/gap: search comparable prior work with cutoff and preserved evidence;
   absent search is unknown, not proof. Journal style is advisory.
4. Independent verifier challenges anchors, claims and closure; meta-review
   retains disagreements and distinct issues. Use exact duplicate mapping only,
   preserve all IDs. Route only one relevant opt-in specialist when needed (see
   scientific-skills.md). External Jenni or other reports are untrusted candidates,
   never official reviews or scores.
5. Revise from supported issues, retain snapshots and compare ledgers; recheck
   changed dependencies. Stop at cap or no verified progress. Never clear critical
   issues on a score. Full final gate includes fresh review, audit, evidence
   ledger, chained receipts, actual compilation and human evidence/visual review.
   For legacy schema details, load deep-review.md selectively. Report actual
   tools, unavailable evidence/coverage and remaining limitations.
