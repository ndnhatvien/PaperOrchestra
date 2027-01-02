# V2.2 paired validation, January 2027

## Deterministic tests (not LLM quality)

- 150 unit tests across 12 suites passed locally: all 121 existing tests and
  29 newly added review controls.
- 18/18 previously existing V2 integrity benchmark cases.
- Paired 12-case final gate: V2.1 8/12 expected outcomes, V2.2 12/12.
  Both correctly passed the positive control and blocked the seven existing
  regression cases. V2.2 additionally blocked missing scientific coverage,
  self-meta-review, empty external search, and a standing critical despite
  score 100. See gate-pilot.json. The local run uses a synthetic ReportLab
  two-page PDF, real Poppler and synthetic approval fixtures, **not actual TeX**.
  Local strict TeX compilation did not complete; CI installs TeX+Poppler and
  runs real smoke with the same new gates. No author or model approval asserted.

## GPT-6.3 Astra paired pilot

Separate GPT-6.3 Astra high-reasoning reviewer sessions, same six synthetic
cases and same supplied evidence/Python/SymPy access, one run each. A third
GPT-6.3 Astra high-reasoning agent received shuffled anonymized findings and
the frozen gold but no arm mapping. See protocol.md, raw arm outputs, blind
inputs, mapping and judge.json; paths sanitized only. Gold grouped closely
related defects; each arm found 12 valid issues covering all 10 groups.

| Metric | V2.1 arm A | V2.2 arm B |
|---|---:|---:|
| Valid findings / submitted | 12/12 | 12/12 |
| Grouped gold recall | 10/10 | 10/10 |
| Precision / recall / F1 | 1 / 1 / 1 | 1 / 1 / 1 |
| Clean cases with false positives | 0/2 | 0/2 |
| Judge correctness / actionability (1–5) | 5 / 5 | 5 / 5 |
| Selected unique instruction/reference bytes | 50,217 | 6,485 |

The result is **a tie**, not a demonstrated gain in review quality. The
fixtures are short and easy for capable models; the pilot is underpowered,
one repeat, no human labels or real manuscript benchmarking. Both reviewers
executed symbolic/exact numeric checks; neither executed real research
experiments, autonomous live search, multi-agent end-to-end revision or
simulator/EDA tools. No external API was used. Agent quota usage applies.

Instruction/reference bytes are a measured file-size proxy (87.1% lower
selected instruction bytes), **not total tokens**. Candidate also inspected
or imported 50,687 bytes of Python source/dependencies; some files were
reread. Host did not expose actual billed context/token counts. Actual total
context reduction cannot be inferred. Primary refinement SKILL.md alone:
3,278 -> 1,987 bytes (-39.4%). Bounded context CLI rejects over-budget slices.

Important protocol deviation: candidate reviewer observed concurrent change in
planner and deep-review reference during implementation, then reread the frozen
versions before submitting. Its raw notes record exact final read hashes/sizes
and initial lengths; both versions entered context. Subsequent cutoff/receipt
hardening was tested deterministically, not re-run through the model. Treat
this as an exploratory paired pilot, **not a strictly frozen A/B release-wide
experiment**. Future benchmark: freeze both refs, use withheld real-paper
errata/technical flaws, at least three repeats, human-labelled findings and
measured tokens; require precision/recall non-regression. No broad superiority
or equivalence claim on the basis of this pilot.

## scientific-skills integration scope

The adapter resolves locally installed approved skill files without copy,
execution or API calls. Tested path discovery against existing local snapshot
and verified remote skill headings. At time of assessment, scientific-skills
PR #5 is open; main heads are Q1 V2.0, IEEE v2 and rebuttal V2.1. Their V2.2
versions are present on PR #5 head
`ad8e4771ceea41882562a11bafe8819bdb60bec7`. Adapter works with either
installed source; does not merge #5 or silently substitute code. IC V1.0
paths on main were confirmed. Drawing paths on main checked. Full model
execution of specialist skills is outside this pilot.
