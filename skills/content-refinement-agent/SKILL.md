---
name: content-refinement-agent
description: Step 5 of the PaperOrchestra pipeline (arXiv:2604.05018). Iteratively refine drafts/paper.tex by simulating peer review and applying targeted revisions, with strict accept/revert halt rules, deterministic 0-100 decision bands (Accept/Minor/Major/Reject) that drive a target-met early stop, and a Devil's Advocate concession-threshold guard that blocks acceptance on unresolved critical findings. Maintains a worklog and snapshots each iteration so revert is real, not symbolic. TRIGGER when the orchestrator delegates Step 5 or when the user asks to "refine the draft", "iterate on the paper", or "run peer review on this paper".
data_access_level: verified_only
---

# Content Refinement V2

Objective: improve the paper without inventing experiments or optimizing merely for simulated reviewer scores. Input draft, original log, venue guidelines, verified pool, evidence report and immutable prior snapshots. Read reviewer-rubric.md, safe-revision-rules.md, halt-rules.md and original prompt.md only for current step; IEEE DA uses da-reviewer-ieee.md + shared/domain-review.md, others da-reviewer.md. Independent technical reviewer/author roles where supported.

1. Before baseline, run structural gates, claim-evidence candidate check, reverse-outline.py and failure-mode review. Preserve initial snapshot. Review scientific depth, technical execution, logical flow, writing clarity, evidence presentation, academic style; provide concrete source-linked findings with severity. Keep critical claims unresolved until genuine evidence supplied.
2. Score all six axes 0–100 with justifications; calculate overall per weighted rubric. Maintain review.json and score.json. Use DA findings IDs, strictly typed booleans for resolved/conceded, rebuttal_score 1–5, increasing rounds. Run concession_guard.py; exit 1 or malformed schema blocks accepting; exit 2 restate. Never mark unknown as resolved.
3. Apply scoped revision based on real evidence, preserving claims, citation pool and numerical facts. Store paper.tex and worklog at iter<N>. Compile using paper-orchestra/scripts/compile_paper.py --draft ... --bib ... --figures ... --out-dir iter<N>; rerun claim/structural gates and compare prior facts. If evidence missing, ask user rather than changing numbers. Re-review current version.
4. Run score_delta.py --prev ... --curr ... --consecutive-small N. Exit 0 accept; 1/2 revert; 3 invalid scores block; 4 plateau halt; 5 target halt only if DA and integrity checks pass. Respect iteration cap (default 3), no-actionable-findings halt and rollback. No acceptance with standing critical findings, even if previous snapshot highest score. Record all decisions. A simulated score is not journal review or human approval.
5. Promote best acceptable snapshot to workspace/final/paper.tex. Do not declare submission-ready. Run strict compile and final gate with independently human-authored review ledger. Preserve unresolved warnings if draft-only. Report revisions, scores, pending evidence and domain reviewer findings.

Read references/workflow.md selectively for original instructions, critique memory, score trajectory, worklog format and snapshot commands. V2 fail-closed and human approval requirements take precedence.
