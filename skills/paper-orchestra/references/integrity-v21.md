> V2.2 adds a mandatory scientific review ledger and refinement receipt output; see docs/v22-review.md. Original V2.1 provenance and page checks below remain required.

# V2.1 integrity and resumable workflow

Load only for stage recovery or finalization. All commands are local from the
repository root; prefix script names with `skills/paper-orchestra/scripts/`.
Never upload confidential sources, fetch them without consent, or manufacture
human attestations. Artifacts and receipts are not cryptographic proof of authorship.

## 1. Chained receipts (Polaris-inspired)

Keep the authoritative LaTeX source and prior stage outputs separate. Explicitly
approve the four inputs; run each existing stage's own quality checks before
recording a receipt. Record additional material dependencies by path (for example
input figures, research notes, reconciled outline, tool/prompt-version manifest).
Receipts prove declared file freshness, not whether an agent really ran.

```bash
python skills/paper-orchestra/scripts/workflow_state.py status --workspace workspace
python skills/paper-orchestra/scripts/workflow_state.py record --workspace workspace --stage inputs --inputs inputs/idea.md inputs/experimental_log.md inputs/template.tex inputs/conference_guidelines.md --outputs tex_profile.json
python skills/paper-orchestra/scripts/workflow_state.py record --workspace workspace --stage outline --outputs outline.json
```

| Stage | Parent(s) | Minimum outputs |
|---|---|---|
| inputs | none | tex_profile.json |
| outline | inputs | outline.json |
| plotting | outline | figures/captions.json and all figure files |
| literature | outline | citation_pool.json, refs.bib, drafts/intro_relwork.tex |
| draft | plotting + literature | drafts/paper.tex |
| refinement | draft | final/paper.tex, refinement/deep-review.json, refinement/scientific-audit.json, refinement/evidence-review.json (V2.4) |
| final | refinement | final/paper.pdf, final/refs.bib, final/compilation_status.json |

Plotting without figures may use `record --stage plotting --skip-plotting
"reason"`; no other stage is skippable for final readiness. Explicitly declare
outline_reconciled.json as a draft input if present; retain the original outline.
Include any optional cross-verification report, figure spec, review log, and
iteration snapshots when used. Finish literature identity review before recording
that stage; changing its pool or bibliography invalidates downstream work.
The compiler must not mutate the accepted final/paper.tex; when necessary,
normalize resource paths before recording refinement. Each receipt captures
parent receipt hashes; status shows CURRENT, SKIPPED, READY, STALE or BLOCKED.
Verify before resuming, rerun stale ancestors and affected descendants only;
do not mark unexecuted checks complete. If repeated repair fails twice, escalate
to the author rather than loop. Older V2 checkpoints remain read-only evidence;
migrate by rerunning/checking actual stages, not inventing prior receipts.

## 2. Source-anchored evidence (PaperKit-inspired)

Continue to use the V2 quantitative claim ledger. After strict compilation,
generate a separate inventory for the final manuscript:

```bash
python skills/paper-orchestra/scripts/source_evidence_gate.py inventory --workspace workspace
```

Each recognized citation occurrence gets its own stable ID (not just a BibTeX
key); every extracted numerical claim gets its existing claim ID. Inventory
includes hashes of the paper, bibliography, pool and experiment log. Researchers
place explicitly approved primary material in workspace/evidence/ (PDF or text)
or approved experimental material in inputs/. An anchor must match an actual
excerpt at a local PDF page (1-indexed physical page; requires pdftotext) or a
specific inclusive line range in text. For derived claims, include each source
anchor and the reproducible calculation in the human reason; the V2 ledger still
records metric, unit and conditions. Do not confuse bibliographic identity,
excerpt presence and scientific support. Primary-source identity and reason are
human assertions; the machine checks hashes, location, key, excerpt and coverage
only. No OCR or semantic entailment is implemented. Scanned/nonlocal sources
remain blocked until checked local text is supplied. Heuristic extraction cannot
find every claim or custom TeX citation; human full-manuscript review is required.

Human SOURCE_REVIEW.json (schematic values; never submit these placeholders):

```json
{
  "schema": 1,
  "hashes": {"final/paper.tex": "inventory digest", "final/refs.bib": "inventory digest", "citation_pool.json": "inventory digest", "inputs/experimental_log.md": "inventory digest"},
  "reviewer": "actual human reviewer",
  "reviewed_all_claims_and_citations": true,
  "citations": [{
    "id": "inventory occurrence ID", "key": "actual BibTeX key",
    "status": "supported", "source_identity": "human-checked DOI/title/version",
    "reason": "how the cited result supports this specific sentence",
    "anchors": [{"path": "evidence/paper.pdf", "sha256": "actual SHA-256",
                 "page": 4, "locator": "PDF page 4, table 2",
                 "excerpt": "verbatim evidence from this PDF page"}]
  }],
  "claims": [{
    "id": "inventory claim ID", "status": "supported",
    "reason": "derivation or direct result checked by human",
    "anchors": [{"path": "inputs/experimental_log.md", "sha256": "actual SHA-256",
                 "start_line": 8, "end_line": 10, "locator": "experiment block A",
                 "excerpt": "actual raw observation"}]
  }]
}
```

Only supported, complete entries pass. For partial or unsupported claims, fix
the authoritative source, then regenerate inventory and request new review.

## 3. Render and inspect every page (Academic Paper Workflow-inspired)

Install Poppler (pdfinfo, pdftoppm, pdftotext) and working LaTeX separately.
Prepare a rendering manifest bound to the exact paper.pdf:

```bash
python skills/paper-orchestra/scripts/compile_paper.py --workspace workspace
python skills/paper-orchestra/scripts/workflow_state.py record --workspace workspace --stage final --outputs final/paper.pdf final/refs.bib final/compilation_status.json
python skills/paper-orchestra/scripts/pdf_qa.py prepare --workspace workspace
```

Inspect every image under visual-qa/<pdf SHA-256>/; open the PDF at full zoom
as needed. Renderer scales to 1600 px and supports at most 200 pages; text,
figures, equations, tables, cross-references and actual venue layout must be
checked by the researcher. A different renderer/version may require a fresh
render/review. The verifier independently rerenders the current PDF, checks page
count, every image hash, and requires each page's explicit human checklist.
JPEG/PNG comparison alone cannot detect layout defects or certify appearance.

Human VISUAL_REVIEW.json (one row per actual page, not sample pages):

```json
{
  "schema": 1, "pdf_sha256": "manifest PDF digest",
  "manifest_sha256": "actual manifest file digest",
  "reviewer": "actual reviewer", "reviewed_all_pages": true,
  "pages": [{"page": 1, "sha256": "manifest page digest",
    "text_readable": true, "figures_tables_readable": true,
    "no_clipping_overlap": true, "equations_references_intact": true,
    "layout_acceptable": true}]
}
```

True is a human attestation, including when a check has no object on that page
and the author has verified that fact. If any check fails, repair the accepted
LaTeX source, rerun affected receipts and compile; re-render and re-review.
Do not edit the PDF to bypass the source. PDF prep is not visual review.

## 4. Final gate

```bash
python skills/paper-orchestra/scripts/final_gate.py --workspace workspace --review HUMAN_CLAIM_REVIEW.json --source-review HUMAN_SOURCE_REVIEW.json --visual-review HUMAN_VISUAL_REVIEW.json --deep-review workspace/refinement/deep-review.json --audit workspace/refinement/scientific-audit.json --evidence-review workspace/refinement/evidence-review.json
```

All inputs are required for V2.1 final readiness. No draft-only waiver marks a
paper final. The gate repeats V2 checks plus current chained receipts, exact
local source anchors, and page review; missing tools/data or stale records
block. Keep source copies, review files and renders local unless author
explicitly approves sharing them. Venue compliance, research validity, ethical
approval and final submission decision remain human responsibilities.
