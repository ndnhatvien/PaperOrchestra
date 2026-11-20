# IEEE Conference Manuscript Guidelines

Guidelines for preparing conference submissions for IEEE Conferences (e.g., IEEE GLOBECOM, IEEE ICC, IEEE VTC, IEEE ISSCC, IEEE CICC, ACM/IEEE DAC, DATE).

## Document Structure
- **Document Class**: `\documentclass[conference]{IEEEtran}` (2 columns, 10 pt font).
- **Page Limit**: Typically 5 to 6 pages (maximum 7 pages with extra page fees depending on the venue).
- **Abstract**: Concise, usually 100–150 words. No citations.
- **Keywords**: 3–5 index terms.
- **Organization**:
  1. Introduction (concise motivation, clear bulleted contributions)
  2. System Model / Circuit Architecture & Problem Statement
  3. Proposed Algorithm / Circuit Implementation
  4. Simulation / Measurement Results (plots, comparison table)
  5. Conclusion
  6. References (typically 15–25 concise references)

## Formatting & Layout Conventions
- **Space Management**: Every paragraph must be tight and purposeful.
- **Figures**:
  - Single-column width: `\columnwidth` (~3.5 inches).
  - Use high-contrast vector plots or high-DPI raster images.
- **Tables**:
  - Place captions **above** tables.
  - SOTA comparison table should contrast key FoMs (Process, Voltage, Power, Area, Freq, Energy Efficiency).
- **Mathematical Rigor**:
  - Clearly state channel assumptions, noise variance, signal vectors.
  - Number all referenced equations using `\begin{equation} ... \label{eq:...} \end{equation}`.
