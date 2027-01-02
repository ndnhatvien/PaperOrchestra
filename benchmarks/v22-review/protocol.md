# Paired pilot: independent strong-model reviewers
Same six synthetic short cases, evidence, output format and time/tool access in
two isolated sessions. Each reads its assigned repository's refinement SKILL.md
and relevant review references only, no other arm or gold. Treat line numbers as
source anchors. Use Python/SymPy for math/arithmetic where useful (actual tool
receipts), no internet required because external candidate studies are supplied
fictional fixtures. Report one finding per distinct issue with line, severity,
specific reason and proposed remediation; point out unknowns separately. Do not
invent defects or evidence. Output JSON {"cases":[{"id":...,"findings":[
{"line":...,"priority":...,"issue":...,"reason":...,"repair":...}],
"limitations":[...]}],"tools":[...],"review_notes":...}. Evaluate using frozen
gold issue IDs + independent blinded judge; precision/recall/F1 and clean-case
false positives. Clearly separate genuine executed tool checks from methodology.
Small synthetic single-repeat pilot; not proof of paper-wide real-world quality,
not an end-to-end autonomous external-search benchmark. No API fees expected;
ChatGPT agent usage applies. Token count unavailable unless host exposes actual
usage; measure exact selected skill bytes as a separate proxy (not token counts).
