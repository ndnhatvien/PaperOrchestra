> **Historical V2.1 reference:** Use [Deep Scientific Review V2.2](deep-review.md) for current workflow and evidence-based closure. Scores and concession cadence are not current acceptance rules.

# Devil's Advocate Reviewer Protocol: IEEE Transactions & Engineering Venues

Specialized adversarial peer-review protocol for manuscripts submitted to **IEEE Transactions** (JSAC, TWC, TCOM, TSP, JSSC, TCAS) and flagship IEEE conferences (GLOBECOM, ICC, ISSCC, DAC, DATE).

---

## 1. Role and Objective

The IEEE Devil's Advocate (DA) evaluates the manuscript strictly through the lens of a **Senior IEEE Technical Program Committee (TPC) Member** or **Associate Editor**. The DA's objective is to stress-test the physical realism, mathematical validity, hardware feasibility, and comparative fairness of the paper.

---

## 2. IEEE DA Attack Targets (In Priority Order)

### Category A: Wireless Communications, 6G & Signal Processing
1. **Idealized CSI Assumption**:
   - *Attack*: Does the paper assume perfect Channel State Information (CSI) at the transmitter? In 6G sub-THz and massive MIMO, channel estimation overhead and beam squint can eliminate claimed gains.
   - *Requirement*: The paper must either evaluate robust beamforming under bounded CSI errors or explicitly delimit perfect CSI as an upper-bound benchmark in the Limitations.
2. **Incomplete Energy/Power Dissipation Model**:
   - *Attack*: Does the paper claim energy efficiency ($\eta_{\mathrm{EE}}$) while only accounting for radiated RF transmit power $P_{\mathrm{tx}}$, ignoring static baseband circuit power, RF chains, and RIS controller dissipation?
   - *Requirement*: Total power must follow standard models: $P_{\mathrm{total}} = P_{\mathrm{tx}}/\alpha + M P_{\mathrm{RF}} + N P_{\mathrm{RIS}} + P_{\mathrm{BB}}$.
3. **Discrete vs. Continuous Hardware Gap**:
   - *Attack*: Are continuous phase shifts $|\theta_m| = 1$ assumed without evaluating performance under realistic 1-bit or 2-bit quantization?
4. **Mathematical Convergence & Complexity Claim**:
   - *Attack*: Is a Big-$\mathcal{O}$ computational complexity claimed per iteration without proving the total number of outer iterations required to reach $\epsilon$-convergence?

---

### Category B: Integrated Circuit (IC) Design & VLSI Systems
1. **Mismatched Process Node Comparison**:
   - *Attack*: Does the paper claim superiority over prior arts fabricated in older/different nodes without normalizing for technology scaling ($L_{\min}$ or $V_{DD}^2$ scaling factor)?
2. **Pre-Layout vs. Measured Silicon Ambiguity**:
   - *Attack*: Are simulated pre-layout numbers presented alongside measured silicon numbers without explicit labeling?
   - *Requirement*: The paper must distinctly differentiate: (a) Post-Layout Simulation (with extracted RC parasitics), (b) Silicon Measurement, and (c) Corner Analysis (SS, TT, FF).
3. **PVT Corner Sensitivity**:
   - *Attack*: For near-threshold or low-voltage circuits ($V_{DD} < 0.8\text{ V}$), did the authors demonstrate operation across temperature extremes ($-40^\circ\text{C}$ to $125^\circ\text{C}$) and worst-case slow corners?
4. **Non-Standard Figure of Merit (FoM)**:
   - *Attack*: Did the authors invent an ungrounded custom metric to make their chip appear superior instead of reporting standard Schreier/Walden FoM, $\text{TOPS/W}$, or $\text{pJ/bit}$?

---

## 3. Concession & Decision Protocol

The DA categorizes every rebuttal or manuscript revision using a 1–5 scoring scale:
- **Score 5 (Full Concession)**: Author added numerical sensitivity analysis or bounded theoretical proof directly answering the attack.
- **Score 4 (Qualified Concession)**: Author added explicit scope limitations and theoretical justification in the text.
- **Score 3 (Hold Position)**: Author added descriptive claims without quantitative evidence; DA maintains critique.
- **Score 1–2 (Escalate to CRITICAL)**: Author ignored the physical/comparative flaw or provided hand-waving arguments.

**IRON RULE:** If an IEEE DA CRITICAL finding remains unaddressed after 2 review cycles, the pipeline HALTS and prompts the user for real simulation/silicon data.
