# IEEE Transactions Manuscript Guidelines

Guidelines for preparing journal submissions for IEEE Transactions (e.g., IEEE Transactions on Wireless Communications, IEEE Journal on Selected Areas in Communications, IEEE Journal of Solid-State Circuits, IEEE Transactions on Circuits and Systems).

## Document Structure
- **Document Class**: `\documentclass[journal]{IEEEtran}` (2 columns, 10 pt font).
- **Abstract**: 150–250 words. Must be self-contained with no citations or mathematical symbols that cannot be rendered in text.
- **Index Terms (Keywords)**: 4–6 technical terms representing key concepts (e.g., 6G, reconfigurable intelligent surfaces, beamforming, energy efficiency, CMOS).
- **Organization**:
  1. Introduction (Motivation, Literature Review & Prior Art, Contributions, Organization)
  2. Related Work / Prior Art (if separate, or integrated into Introduction)
  3. System Model / Architecture Formulation
  4. Proposed Method / Algorithm / Circuit Design
  5. Simulation / Measurement / Silicon Verification Results
  6. Conclusion & Future Outlook
  7. References (IEEE format: numerical order of appearance)

## Page Limits & Formatting Rules
- Regular Transactions papers typically range from 10 to 15 pages in IEEEtran double-column format.
- **Figures**:
  - Single-column width: ~3.5 inches (`width=3.5in` or `width=\columnwidth`).
  - Double-column spanning: `\begin{figure*} ... \end{figure*}` (~7.16 inches).
  - Minimum resolution: 300 DPI for rasters; prefer vector formats (PDF/EPS).
- **Tables**:
  - Table captions MUST be placed **above** the tabular.
  - Follow `booktabs` style: `\toprule`, `\midrule`, `\bottomrule`. No vertical lines (`|`).
- **Math & Notation**:
  - Scalar variables in italics: $x, y, \gamma$.
  - Vectors in bold lowercase: $\mathbf{h}, \mathbf{x}, \bm{v}$.
  - Matrices in bold uppercase: $\mathbf{H}, \mathbf{W}, \bm{\Theta}$.
  - Transpose $(\cdot)^T$, Conjugate transpose / Hermitian $(\cdot)^H$.
  - Units must be upright: $\text{GHz}, \text{dB}, \text{mW}, \mu\text{m}^2$.
