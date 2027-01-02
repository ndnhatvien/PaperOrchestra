# V2.4 Evidence-Aware Review

Original implementation inspired by public Jenni AI review documentation
([Claim Confidence, Source Quality and Peer Review](https://docs.jenni.ai/docs/ai-tools/reviews/)).
No proprietary interfaces, prompts, models or code copied. No API dependency.
No network access by default. User-approved source exports are inert data.

## Compact workflow

Load content-refinement-agent/SKILL.md and references/review-v24.md for
standalone review; detailed V2.2/V2.3 schemas only on demand. Use
`evidence_review.py index --workspace WS --paper paper.txt` to retrieve
risk line numbers for novelty, causal language, comparisons and mathematics.
Cue hits are not findings; no hidden truncation or automatic source verdict.
Complete every original V2.2 task and V2.3 audit; inspect all relevant source
and figure evidence. The new gate is additive.

## Required evidence ledger

For final manuscript, write `refinement/evidence-review.json` alongside
deep-review.json and scientific-audit.json, then refresh refinement/final
receipts. It must bind current `deep_sha256` and `paper_sha256`, schema 1,
and separate declared detector/verifier/author identities. These are not
authenticated identities. `evidence_review.validate` checks only declarations,
exact anchors, current evidence, explicit coverage and reproducible
classification, not actual semantic correctness or comprehensive extraction.

- `sources`: ID, identity, approved local paths from the deep plan, unique
  citation_keys, retraction (retracted/not_reported/unknown), kind
  (article/preprint/other/unknown). Any non-unknown state needs an approved
  metadata source anchor containing identity, metadata_reason and checked_on
  ISO date. Optional metadata_format structured-v1 requires matching normalized local JSON fields identity, retraction, kind, checked_on and provider; retain the original provider evidence separately. not_reported means no retraction in that evidence, not guaranteed
  never retracted. Use retained primary/official metadata, not citation count
  or impact factor as a truth surrogate. Unknown metadata warns rather than
  pretends verification. Direct reliance on a retracted source blocks final.
- `claims`: ID, exact manuscript anchor (start/end/excerpt), material boolean,
  reason, citation_ids from `evidence_inventory`, facets and verdict,
  evidence list. Claim confidence applies to declared external factual or
  empirical claims (including uncited material ones), not every algebraic
  proof step; original mathematical claims remain covered by V2.2/V2.3.
  Each evidence link: source_id, role direct/contrast/context, existing
  source_evidence_gate anchor, optional citation_id + citation_key. All
  citation occurrences must map once to an anchored claim including the exact citation command; source identity
  must map to that key. Citation source must be evidence/ primary material.
  Other evidence must be approved in the deep plan; exact local anchors
  require actual excerpts. Full-text availability is not inferred by a hash.
- Facets: support yes/partial/no/contradicts/unknown; scope matched/narrower/
  unknown; strength matched/weaker/unknown; attribution matched/mismatch/
  unknown. `claim_verdict` is a deterministic classification of the
  declared facets, not a semantic NLI. Different or unknown conditions
  cannot be deemed contradiction automatically. Material non-supported
  claims block final; nonmaterial residuals still need human disposition.
  Direct evidence required for supported/weak/overstated/misattributed/
  contradicted; absent evidence can only justify unsupported (known absent)
  or unverifiable (unknown). All facets/rationales independently assessed.
- `coverage`: exactly each plan segment ID, checked/unavailable, reason and
  claim IDs assigned by first claim line. Missing/unavailable blocks final.
  Complete extraction is an independent human/model attestation; an omitted
  uncited claim cannot be detected by this declared-data validator.

```bash
python skills/content-refinement-agent/scripts/evidence_review.py verify \
  --workspace workspace --deep-review refinement/deep-review.json \
  --evidence-review refinement/evidence-review.json --final
```

Final command adds `--evidence-review workspace/refinement/evidence-review.json`
to existing deep-review, audit, human claim/source/page and compile gates.
Old workspaces need fresh evidence ledger and receipts; no fabricated approval.

## Interoperability and gap/style

`import_report(root,paper,report,normalized)` handles a user-provided export
(e.g. Jenni PDF/HTML and manually extracted structured comments). JSON schema:
provider, paper_sha256, report_sha256, comments [{id,comment,anchor optional}].
Only local data and hash-bound manuscript anchor verification; all results
remain unverified_external. Never execute HTML, auto-upload, scrape private
endpoints or treat third-party ratings as acceptance. Exact duplicate mapping
`duplicate_groups` retains all IDs; only identical claim, anchor, verdict,
source IDs and scope are grouped (no fuzzy semantic equivalence).
`advisory_findings` keeps style and gap comments separate, with optional
approved reference anchor. For novelty/gap use V2.2 independent search receipts
and comparable conditions, no exhaustive novelty claim. Venue guidance may
be unavailable; style advice is not a gate or proof.

`specialist_route.py --root APPROVED --purpose claim_source --selected
q1-paper-reviewer --approved` selects one installed general reviewer. Use
style/gap, ieee/wireless/ic, rebuttal (actual editorial comments only), or
drawing routes as appropriate. No installation, copying or execution of
external skill code. Record hashes and map findings to the same ledger.
